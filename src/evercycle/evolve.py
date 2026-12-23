"""A loop in which GPT-6.3 Astra is writer, editor and listener: it writes a Strudel program,
writes four edits of it, hears all four rendered by the engine next to the version that plays,
and the best one becomes the version the next four edits start from.

    python -m evercycle.evolve run --style techno --iterations 4
    python -m evercycle.evolve run --style trance --live            # steer it from the player page
    python -m evercycle.evolve batch --n 10 --iterations 3 --dry-run
    python -m evercycle.evolve batch --n 10 --iterations 3 --name first
    python -m evercycle.evolve report runs/evolve/first

What it is for (Alex, 20 Dec 2026): a test of whether a language model that can listen is enough
to write and improve this music by itself. If its examples sound valid, the loop is a generator
of programs and of ranked edits (each step logs four edits of one program with a listener's
verdict on each), which is the data the diffusion editor has not had (docs/kickoff.md, step 3).

One step:
1. The writer gets the program with numbered layers, measurements of its render, what the
   listener said about it and about the edits of the step before, how far each kept edit moved
   the sound, and the direction. It returns `candidates` edits, each a note and the layers it
   replaces, adds or removes.
2. Every edit goes through the engine: guard, events, an offline render, the gates of the reward.
   Edits that fail are not heard, and neither is one that moves the sound by less than the
   reward's floor (`audio.distance` to the playing version): the writer is told why.
3. The listener hears the playing version and the surviving candidates in shuffled order, at one
   loudness, without their code or notes. It scores each on several measures and says how each
   compares with the playing version.
4. The measures are weighted into one number (`--weights`) and the best candidate is kept: the
   best of those the listener called better than the playing version, when there are any, else of
   those it called the same. One it called worse is kept only when a change is owed: `--updates`
   (the Updates control of the player) is the least share of steps that end in a change, 1 when
   left out.

The direction is the style, an energy target, how large an edit may be, and a free instruction.
It can change at every step: from a script (`--script`, a brief's "script") or live from the
controls of the player page, which the engine keeps in /live/state.

Astra judges its own writing here, so nothing this loop says about its own quality counts as
evaluation (docs/kickoff.md, decision 6): that is for a person's ears and for held-out judges.
The listener does not see code, and validity is decided by the engine, not by a model.

Every API call goes through `judge.Judge.ask`, so the ledger holds, and a budget when one is set.
"""

from __future__ import annotations

import argparse
import html
import json
import random
import re
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any

import numpy as np

from . import audio as A
from . import blocks as B
from . import judge as J
from . import reward as R
from .critics import beatless, canonical_style
from .engine import PROJECT_DIR, EngineClient, EngineProcess
from .features import symbolic

RUNS = PROJECT_DIR / "runs" / "evolve"
RENDER_SR = 44100  # the clips are also what a person listens to
GAP_S = 0.4  # silence between the states of evolution.wav

# The styles Alex named (docs/kickoff.md, answers) and what each needs, as told to writer and listener.
STYLES = {
    "techno": "126-140 bpm; four-on-the-floor kick, off-beat hats, a hypnotic bass or synth loop that evolves through filter and rhythm, little harmony",
    "trance": "136-140 bpm; four-on-the-floor kick, off-beat or rolling bass, a gated or arpeggiated supersaw or pluck over minor chords, wide reverb and delay",
    "house": "120-126 bpm; four-on-the-floor kick, clap on 2 and 4, shuffled hats, a warm bassline, organ, piano or chord stabs",
    "edm": "124-130 bpm; punchy kick, clap or snare on 2 and 4, a sidechained supersaw chord progression and a simple lead hook",
    "electro": "110-130 bpm; a syncopated 808 beat, not four-on-the-floor, a robotic synth bass, short stabs or bleeps",
    "drum and bass": "170-175 bpm; kick on 1 and on the and of 3 with the snare on 2 and 4, or a chopped break; a deep sub or reese bass, sparse pads or stabs",
    # added on 20 Dec 2026; all three are slower than the dance styles and ambient has no beat
    "ambient": "60-90 bpm or no felt tempo; no drum beat, at most a soft pulse; long evolving pads and drones with slow attacks, sparse bells, "
               "plucks or textures in long reverb and delay; movement comes from slow changes of filter and level over 8 to 16 bars",
    "lo-fi": "lo-fi hip hop at 70-90 bpm; a swung, dusty boom-bap beat with a soft kick, snare on 2 and 4 and quiet hats; jazzy seventh chords on "
             "electric piano or piano, a round mellow bass, a simple melody; lowpassed and warm, with vinyl crackle or tape wobble",
    "synthwave": "84-118 bpm, 1980s; a steady drum-machine beat (LinnDrum, Oberheim DMX, TR-707) with a big reverberant snare on 2 and 4; a "
                 "pulsing eighth- or sixteenth-note saw bass on the root of each chord; lush detuned pads or brass on a minor-key progression; a "
                 "bright arpeggio and a singing lead with vibrato and delay; nostalgic and cinematic",
}
# What a listener must know about a style before scoring it with a rubric written for dance music.
LISTENING = {
    "ambient": "This style has no drum beat by design. Score groove on how the music moves and breathes in time (swells, pulses, the pace of "
               "its changes), and do not count the absence of drums or of a bassline against any criterion.",
}

# Ten openings for a batch: every style, then four of them again in another mood. A "script" sets
# controls from a step on, the way a listener would move them while the set plays.
BRIEFS: list[dict[str, Any]] = [
    {"style": "techno", "mood": "dark and hypnotic"},
    {"style": "trance", "mood": "uplifting", "script": {"2": {"instruction": "lift it: brighter and fuller", "energy": 0.8}}},
    {"style": "house", "mood": "deep and warm"},
    {"style": "drum and bass", "mood": "liquid, rolling", "script": {"2": {"instruction": "add an atmosphere or pad and leave the drums as they are"}}},
    {"style": "electro", "mood": "robotic, 808"},
    {"style": "edm", "mood": "progressive and melodic"},
    {"style": "techno", "mood": "acid: a squelching 303-style line", "script": {"1": {"instruction": "more squelch on the acid line: resonance and filter envelope"}, "3": {"instruction": "thin the drums out for a breakdown", "energy": 0.3}}},
    {"style": "trance", "mood": "driving, with a rolling bass in sixteenths", "script": {"1": {"change": 0.15}}},
    {"style": "drum and bass", "mood": "jungle with a chopped break", "script": {"2": {"instruction": "chop the break differently in every second bar"}}},
    {"style": "house", "mood": "garage swing, playful"},
    {"style": "ambient", "mood": "slow, wide and calm"},
    {"style": "lo-fi", "mood": "late night, warm and dusty"},
    {"style": "synthwave", "mood": "night drive, nostalgic"},
]

# What the listener scores, and how much each counts when the best candidate is chosen.
WEIGHTS = {"overall": 2.0, "follows": 2.0, "style_fit": 1.0, "groove": 0.5, "sound_design": 0.5, "musicality": 0.5, "mix": 0.5}


# ------------------------------------------------------------------------------ what there is to play

BANKS = ["RolandTR909", "RolandTR808", "RolandTR707", "RolandTR606", "RolandTR505", "RolandTR626", "LinnDrum", "LinnLM1", "AkaiLinn",
         "AkaiMPC60", "OberheimDMX", "EmuSP12", "EmuDrumulator", "KorgM1", "KorgMinipops", "RolandMC303", "RolandCompurhythm78",
         "BossDR110", "AlesisSR16", "SimmonsSDS5", "YamahaRM50", "ViscoSpaceDrum"]
HITS = ["bd", "sd", "hh", "oh", "cp", "rim", "lt", "mt", "ht", "cr", "rd", "cb", "sh", "tb", "perc", "misc"]
SYNTHS = ["sawtooth", "square", "triangle", "sine", "supersaw", "pulse", "sbd", "white", "pink", "brown", "crackle"]
TUNED = ["piano", "gm_epiano1", "gm_synth_bass_1", "gm_synth_bass_2", "gm_pad_warm", "gm_pad_poly", "gm_pad_sweep", "gm_lead_1_square",
         "gm_lead_2_sawtooth", "gm_synth_strings_1", "gm_synth_brass_1", "gm_choir_aahs", "gm_drawbar_organ", "gm_percussive_organ",
         "gm_marimba", "gm_vibraphone", "kalimba", "wt_digital", "wt_vgame"]
# Sample names worth knowing for electronic music, by use; only those the engine has are shown.
PICKS = {
    "kicks": ["clubkick", "hardkick", "popkick", "reverbkick", "kicklinn", "gabba", "808bd", "fdarkkick", "fhardkick", "fdistkick",
              "fnoisekick", "crate_bd", "garden_bd"],
    "snares, claps, rims": ["sn", "808sd", "realclaps", "crate_sd", "crate_cp", "crate_rim", "garden_sd", "garden_cp", "garden_rim", "fclap",
                            "fsnare", "fssnare", "frim", "fsnap", "clap"],
    "hats, cymbals, shakers": ["hh27", "linnhats", "808oh", "808hc", "808cy", "crate_hh", "crate_oh", "crate_rd", "crate_cr", "crate_sh",
                               "garden_hh", "garden_oh", "fhh", "foh", "fride", "fcrash", "hihat", "shaker_small", "tambourine"],
    "percussion": ["perc", "crate_perc", "crate_conga", "crate_bongo", "crate_clave", "crate_tb", "fperc", "fwood", "ftabla", "fcowbell",
                   "tabla", "tabla2", "hand", "click", "tink", "tok", "metal", "east", "industrial", "cowbell", "woodblock", "conga", "bongo"],
    "mixed kits (each sample another hit)": ["drum", "drumtraks", "dr", "dr55", "electro1", "house", "tech", "techno", "gretsch", "hardcore", "fkit", "808", "jazz"],
    "breakbeat loops, one or two bars (fit them: .loopAt(2).chop(16), or .slice / .splice)": [
        "breaks125", "breaks152", "breaks157", "breaks165", "breaks", "amen", "funkydrummer", "think", "apache", "impeach", "hotline",
        "sesame", "kool", "action", "swat", "ripple", "loop"],
    "breaks cut into single hits": ["amencutup", "amen1", "amen2", "amen3", "jungle", "fjungle"],
    "bass one-shots (their pitch is not tuned; a synth bass is safer)": ["bass", "bass1", "bass2", "bass3", "jvbass", "jungbass", "bassdm", "wobble", "moog", "fsub", "fdub"],
    "stabs, pads and tonal one-shots (not tuned either)": ["stab", "fstab", "rave", "rave2", "hoover", "arpy", "pluck", "juno", "sid", "pad", "padlong",
                                                           "swpad", "strings", "newnotes", "future", "psr"],
    "fx, noise, voices": ["fx", "glitch", "glitch2", "noise2", "bleep", "blip", "fbleep", "fglitch", "fwoosh", "frevnoise", "flazer", "space",
                          "wind", "feelfx", "sf", "speech", "yeah", "mouth"],
}


def palette(sounds: list[dict[str, Any]]) -> str:
    """The part of the engine's sounds that the writer is told about, as text."""
    have = {s["name"]: s for s in sounds if s.get("n", 1) > 0}

    def listed(names: list[str]) -> str:
        return " ".join(f"{n}({have[n]['n']})" if have[n]["n"] > 1 else n for n in names if n in have)

    lines = ["SOUNDS (only these names exist; name(8) holds 8 samples, chosen with .n(0) to .n(7) or \"name:3\")",
             "Synths, played with note() or n().scale(): " + " ".join(n for n in SYNTHS if n in have)
             + " (sbd is a synthesised kick; white, pink, brown and crackle are noise)"]
    banks = [b for b in BANKS if any(f"{b.lower()}_{h}" in have for h in HITS)]
    if banks:
        lines.append('Drum machines, as s("bd*4, ~ cp, hh*8").bank("RolandTR909"). Hits: ' + " ".join(HITS) + ". Not every machine has every hit:")
        lines += [f"  {b}: " + " ".join(h for h in HITS if f"{b.lower()}_{h}" in have) for b in banks[:4]]
        lines.append("  also " + " ".join(banks[4:]) + " (all have bd and sd, most hh, oh and cp)")
    kit = listed([h for h in HITS + ["brk"] if h in have])
    if kit:
        lines.append("Default kit, without .bank(): " + kit)
    for use, names in PICKS.items():
        if listed(names):
            lines.append(f"Samples, {use}: {listed(names)}")
    lines.append("Tuned instruments, played with note(): " + " ".join(n for n in TUNED if n in have))
    return "\n".join(lines)


GUIDE = """\
You write Strudel live-coding programs for evercycle, a system that plays endless electronic music by editing one program over and over. A listener hears every version; you cannot hear, so you work from the listener's notes and from measurements. Write the way a skilled live coder plays on stage: few layers, each with a shaped and moving sound, all locked into one groove.

THE PROGRAM
- Line one is setcpm(BPM/4): one cycle is one 4/4 bar.
- Then the layers. A layer is one statement `$: pattern...`, with one comment line above it that names its role (// kick, // bass, // lead). Layers play together. Values that several layers share may be declared before the layers: const prog = "<0 3 5 4>".
- {min_layers} to {max_layers} layers, at most 3,500 characters, and no layer longer than about 12 lines.
- The engine rejects a program that uses anything outside the pattern language: samples(), register(), function, loops, if, assignment after a declaration, await, ${{}} in template strings, window or document.
- Every sound name must come from SOUNDS at the end.

PATTERNS (mini-notation, inside double quotes)
"a b c d" steps of one cycle · "a*4" repeat · "a/2" stretch · "[a b]" subdivide · "<a b c>" one per cycle · "a, b" at once · "~" rest · "a@3" hold longer · "a!3" repeat · "a?" drop at random · "a(3,8)" or "a(3,8,2)" euclidean rhythm · "a:3" sample number 3 · "[c3,eb3,g3]" a chord
s("bd*4, ~ cp, hh*8").bank("RolandTR909")            drums: s() names sounds, .bank() picks the machine
note("c2 ~ c2 [eb2 g2]").s("sawtooth")                pitches by name (c2, eb3, f#4) or MIDI number
n("0 2 4 <7 6>").scale("C:minor").s("square")         scale degrees; scale("C2:minor") sets the octave. Scales: major minor dorian phrygian lydian mixolydian
chord("<Cm7 Fm7 Bb^7 G7>").voicing().s("supersaw")    chords by name; chord("<Cm7 Fm7>").rootNotes(2) gives their roots for a bass
note("<[c3,eb3,g3] [bb2,d3,f3]>").arp("0 1 2 1")      arpeggio by index into the chord
Methods on a pattern: .fast(2) .slow(2) .rev() .ply(2) .euclid(3,8) .struct("x ~ x x ~ x ~ x") .mask("<1 1 1 0>") .degradeBy(0.2) .swingBy(1/6, 4) .early(1/16) .late(0.01) .iter(4) .linger(0.25) .segment(16) .rib(0, 2)
  .off(1/8, x => x.add(note(7)).gain(0.4)) .every(4, x => x.fast(2)) .sometimesBy(0.3, x => x.speed(2)) .jux(rev) .superimpose(x => x.add(note(12))) .add(note("<0 3 5>")) .transpose(12) .echo(3, 1/8, 0.5) .chunk(4, x => x.hurry(2))
Combining: stack(a, b) at once, cat(a, b) one cycle each.

SOUND (each takes a number or a pattern: .lpf(800), .lpf("<400 1600>"), .lpf(sine.range(300, 3000).slow(8)))
level: .gain(0.8) .velocity("1 0.6") .postgain(1.2) .pan(0.3)
amplitude envelope: .attack(0.01) .decay(0.2) .sustain(0) .release(0.1), all at once .adsr("0.01:0.2:0:0.1"); .clip(0.5) and .legato(0.8) shorten notes
filters: .lpf(hz) .lpq(0 to 20) .hpf(hz) .hpq() .bpf(hz) .bpq() .ftype("ladder") or .ftype("24db") .vowel("<a e i o>") .djf(0.3)
filter envelope: .lpenv(depth, 1 to 8) with .lpattack() .lpdecay(0.15) .lpsustain(0) .lprelease(); the same with hp
pitch: .penv(semitones) .pattack() .pdecay(0.05) .vib(hz) .vibmod(semitones) .detune(0.3)
oscillators: supersaw takes .unison(5) .detune(0.3) .spread(0.8); pulse takes .pw(0.3) .pwrate(2) .pwsweep(0.2); any of them takes FM, .fm(index) .fmh(ratio) .fmdecay(0.2) .fmsustain(0), and .noise(0.2)
drive: .distort(1.5) .shape(0.3) .crush(6) .coarse(4); they make a layer much louder, so lower its gain or add .postgain(0.5)
space: .room(0.4) .roomsize(4) .delay(0.4) .delaytime(seconds) or .delaysync(3/16 of a cycle) .delayfeedback(0.5) .phaser(2) .phaserdepth(0.5) .tremolosync(4) .tremolodepth(0.6)
ducking (sidechain): the kick layer gets .duckorbit(2).duckattack(0.15).duckdepth(0.8), and every layer that should duck under it gets .orbit(2). Layers on one orbit share one reverb and one delay: leave drums on orbit 1, put ducked synths on 2 and a layer with a reverb of its own on 3 or 4.
samples: .n(3) .speed(1) .begin(0) .end(0.5) .cut(1); a loop is fitted with .loopAt(2).chop(16), cut and reordered with .slice(8, "0 1 <2 6> 3 4 5 6 7") or .splice(8, "0 1 2 3 4*2 5 6 7"), or stretched to one cycle with .fit()
signals for movement, each from 0 to 1: sine cosine saw tri square perlin rand, with .range(lo, hi) .slow(cycles) .fast(n) .segment(n); irand(8) gives whole numbers

WHAT GOOD SOUNDS LIKE
- A bare oscillator held at one level is the mark of a first patch. Every synth layer needs an envelope (a short decay with sustain 0 for basses, plucks and stabs; a slow attack for pads), a filter, and something that moves over 4 to 16 bars: a filter LFO, a pattern of cutoffs, an envelope depth that changes, a gain ramp.
- Bass: below c3, one note at a time, lowpassed, in the key. Kick and bass leave each other room: duck the bass under the kick or keep it off the kick's beats.
- Gains: kick 0.8 to 1, snare or clap 0.6 to 0.8, hats 0.25 to 0.5, bass 0.5 to 0.7, chords and pads 0.2 to 0.4, leads 0.3 to 0.5. The sum must not clip: the more layers, the lower the gains.
- The style decides what the layers are. A dance style stands on drums and a bass; a style without a beat (ambient) stands on pads, drones and sparse notes, and there every sound needs slow attacks, long tails and space. The engine needs at least two notes or hits in a bar.
- Eight bars are not eight identical bars: use <a b> alternation, .every, .sometimesBy, .off and euclidean rhythms so that the loop breathes.
- One key and one tempo for the whole program.

"""


def guide(sounds: list[dict[str, Any]], min_layers: int = 3, max_layers: int = 6) -> str:
    """Everything the writer is told that is the same in every call: sent as the cached prefix."""
    return GUIDE.format(min_layers=min_layers, max_layers=max_layers) + palette(sounds) + "\n"


# ------------------------------------------------------------------------------------- the program


def tidy(code: str) -> str:
    """Tempo and shared values first, then the layers, a blank line between blocks."""
    code = re.sub(r"^```\w*\n|\n```\s*$", "", code.strip())  # a model sometimes fences its code
    blocks = B.split(code + "\n")
    head = [b.text.strip() for b in blocks if b.kind == "header" and b.text.strip()]
    layers = [b.text.strip() for b in blocks if b.kind == "layer"]
    return "\n\n".join(head + layers) + "\n"


def parts(code: str) -> tuple[str, list[str]]:
    """The header text and the text of each layer of a tidy program."""
    blocks = B.split(code)
    return "\n".join(b.text.strip() for b in blocks if b.kind == "header" and b.text.strip()), [b.text.strip() for b in blocks if b.kind == "layer"]


def numbered(code: str) -> str:
    """The program as the writer sees it: [0] is the header, [1] onwards the layers."""
    head, layers = parts(code)
    return "\n\n".join([f"[0]\n{head}"] + [f"[{i}]\n{text}" for i, text in enumerate(layers, 1)])


def apply(code: str, changes: list[dict[str, Any]]) -> str:
    """The program after an edit. A change names a layer by its number and gives its new text:
    empty text removes the layer, a number past the last layer adds one, 0 is the header."""
    head, layers = parts(code)
    if not changes:
        raise ValueError("the edit has no changes")
    seen, added = set(), []
    for ch in changes:
        k, text = int(ch["layer"]), tidy_layer(str(ch.get("code") or ""))
        if k < 0:
            raise ValueError(f"there is no layer {k}")
        if k in seen and k <= len(layers):
            raise ValueError(f"layer {k} is changed twice")
        seen.add(k)
        if k == 0:
            if not text or any(b.kind == "layer" for b in B.split(text + "\n")):
                raise ValueError("[0] holds the tempo and shared values, not a layer, and cannot be removed")
            head = text
        elif k > len(layers):
            if not text:
                raise ValueError(f"there is no layer {k} to remove")
            added.append(text)
        else:
            layers[k - 1] = text
    for text in [t for t in layers + added if t]:
        if not any(b.kind == "layer" for b in B.split(text + "\n")):
            raise ValueError(f"a layer must be a `$:` statement, got: {text[:50]!r}")
    new = tidy("\n\n".join([head] + [t for t in layers if t] + added))
    if not parts(new)[1]:
        raise ValueError("the edit leaves no layer")
    if new == tidy(code):
        raise ValueError("the edit changes nothing")
    return new


def tidy_layer(text: str) -> str:
    return re.sub(r"^```\w*\n|\n```\s*$", "", text.strip()).strip()


def hole(old: str, new: str) -> tuple[str, str, str, str] | None:
    """(prefix, fill, suffix, "layer") when the edit rewrote or added exactly one layer and left
    the rest alone: the form in which rollouts become fill-in examples (evercycle.ranked)."""
    (head_a, a), (head_b, b) = parts(old), parts(new)
    if head_a != head_b or len(b) < len(a) or len(b) > len(a) + 1:
        return None
    changed = [i for i in range(len(b)) if i >= len(a) or a[i] != b[i]]
    if len(changed) != 1:
        return None
    blocks = B.split(new)
    index = B.layers(blocks)[changed[0]]
    prefix, suffix = B.infill_context(blocks, index)
    fill = new[len(prefix): len(new) - len(suffix)]
    return (prefix, fill, suffix, "layer") if prefix + fill + suffix == new else None


# --------------------------------------------------------------------------------------- direction


COMPLEXITY = (5, 25)  # the range of the Complexity control: calls chained in one layer


@dataclass
class Direction:
    """Where the next step should take the music. Every field can change between steps."""

    style: str | None = None
    mood: str | None = None
    instruction: str | None = None  # free text from the listener, above everything else
    energy: float | None = None  # target, 0 sparse and quiet .. 1 dense, loud and bright
    change: float = 0.5  # how large one edit is, 0 one number .. 0.5 one layer .. 1 half of the layers
    updates: float | None = None  # the least share of steps that end in a change (as in jam); None: 1, or 0 with --elitist
    complexity: int | None = None  # the most calls one layer may chain, 5 to 25 (stream); None: only the engine's own limit

    def updated(self, controls: dict[str, Any] | None) -> "Direction":
        """With controls from a script or from the player page laid over it. Unknown names and
        values of the wrong kind are left out; an empty text clears a field."""
        d = Direction(**asdict(self))
        for k, v in (controls or {}).items():
            if k in ("style", "mood", "instruction") and (v is None or isinstance(v, str)):
                setattr(d, k, (v or "").strip()[:300] or None)
            elif k == "energy" and (v is None or isinstance(v, (int, float))):
                d.energy = None if v is None else float(min(max(v, 0.0), 1.0))
            elif k == "change" and isinstance(v, (int, float)):
                d.change = float(min(max(v, 0.0), 1.0))
            elif k == "updates" and isinstance(v, (int, float)) and not isinstance(v, bool):
                d.updates = float(min(max(v, 0.0), 1.0))
            elif k == "complexity" and isinstance(v, (int, float)) and not isinstance(v, bool):
                d.complexity = int(min(max(round(v), COMPLEXITY[0]), COMPLEXITY[1]))
        return d

    @property
    def asks(self) -> bool:
        """True when there is something a candidate can follow or fail to follow."""
        return bool(self.instruction) or self.energy is not None

    def style_line(self) -> str:
        if not self.style:
            return "electronic dance music"
        what = STYLES.get(canonical_style(self.style))
        return self.style + (f", {self.mood}" if self.mood else "") + (f" ({what})" if what else "")

    def edit_size(self) -> str:
        c = self.change
        if c <= 0.2:
            return "small: each edit changes one number, or adds, removes or swaps one method of one layer"
        if c <= 0.5:
            return "one layer: each edit rewrites the pattern or the sound of one layer, or adds or removes one layer"
        if c <= 0.8:
            return "two layers in one edit: for example one rewritten and another added, removed or made to answer it"
        return "large: each edit reworks about half of the layers, and adds or removes one"

    def for_listener(self, energy_now: float | None = None) -> str:
        lines = [f"Style of the set: {self.style_line()}."]
        if canonical_style(self.style) in LISTENING:
            lines.append(LISTENING[canonical_style(self.style)])
        if self.energy is not None:
            now = f"; the measured energy of \"now\" is {energy_now:.2f}" if energy_now is not None else ""
            lines.append(f"Energy asked for: {self.energy:.2f} on a scale from 0 (sparse, quiet, dark) to 1 (dense, loud, bright){now}.")
        if self.instruction:
            lines.append(f'Instruction from the person steering the set, which counts above everything else: "{self.instruction}"')
        return "\n".join(lines)


# ----------------------------------------------------------------------------------- hearing a program


@dataclass
class Heard:
    """A program after the engine: what was measured, which gates it failed, and its audio."""

    code: str
    r: R.Rendered
    failed: list[str]
    clip: J.Clip | None = None

    @property
    def ok(self) -> bool:
        return not self.failed


def hear(engine: EngineClient, code: str, cycles: int = 8, limits: R.Limits | None = None, name: str = "clip") -> Heard:
    """Guard, events, render and gates for one program. The audio is kept for the listener."""
    ev = engine.events(code, cycles=cycles)
    if not ev.get("ok"):
        r = R.Rendered(code, False, ev.get("error"), ev.get("stage"))
        return Heard(code, r, R.gates(r))
    r = R.Rendered(code, True, cps=ev["cps"], cycles=cycles, unknown_sounds=ev["unknownSounds"], invalid_events=ev.get("invalidEvents", []),
                   sym=symbolic(ev["haps"], ev["cps"], cycles), n_layers=sum(1 for b in B.split(code) if b.kind == "layer" and not b.muted))
    au = engine.render(code, cycles=cycles, sample_rate=RENDER_SR)
    if not au.get("ok"):
        r = R.Rendered(code, False, au.get("error"), au.get("stage") or "render")
        return Heard(code, r, R.gates(r))
    x, sr = A.decode_wav(au["wav"])
    r.audio = A.measure(x, sr)
    r.failed_events, r.render_failures = int(au.get("failedEvents", 0)), list(au.get("failures", []))
    r.emb = A.profile(x, sr, A.SLOTS_PER_CYCLE * cycles)
    return Heard(code, r, R.gates(r, limits or R.Limits()), J.Clip(x, sr, name))


def moved(a: Heard, b: Heard) -> float | None:
    """How far apart two versions sound (`audio.distance` of their loudness maps)."""
    return A.distance(a.r.emb, b.r.emb) if a.r.emb is not None and b.r.emb is not None else None


def measured(h: Heard, key: str | None) -> str:
    """One line of numbers for a writer who cannot hear."""
    a, s = h.r.audio or {}, h.r.sym
    low, mid, high = a.get("sub", 0) + a.get("bass", 0), a.get("mid", 0), a.get("high", 0) + a.get("air", 0)
    return (f"{s.get('bpm', 0):.0f} bpm, key {key or s.get('key')}, {h.r.n_layers} layers, {s.get('events_per_second', 0):.1f} events a second, "
            f"level {a.get('rms_db', 0):.0f} dB RMS with {a.get('clip_frac', 0):.1%} of samples clipped, "
            f"spectrum {low:.0%} below 250 Hz, {mid:.0%} from 250 Hz to 2 kHz, {high:.0%} above, energy {h.r.energy:.2f}")


# --------------------------------------------------------------------------------- what Astra is asked

PROGRAM_SCHEMA = J._object({
    "note": {"type": "string", "description": "What this opening is, in one short line."},
    "key": {"type": "string", "description": "The key of the program as Tonic:mode, e.g. C:minor or F#:dorian."},
    "code": {"type": "string", "description": "The whole program."},
})
REPAIR_SCHEMA = J._object({"code": {"type": "string", "description": "The whole corrected program."}})
EDITS_SCHEMA = J._object({"edits": {"type": "array", "items": J._object({
    "note": {"type": "string", "description": "What the edit does, in a few words, as a live coder would log it."},
    "changes": {"type": "array", "items": J._object({
        "layer": {"type": "integer", "description": "The number of the layer. 0 is the header; a number past the last layer adds a layer."},
        "code": {"type": "string", "description": "The whole new text of that layer with its comment line, or an empty string to remove the layer."},
    })},
})}})

PICK_TASK = """\
You heard the loop as it plays in the set now (clip "now") and then {n} {candidates} of it ({labels}): the same loop after one edit to its code. One candidate will replace "now", and the edits after that start from it.
{direction}
For each candidate say what is audibly different from "now", score it on every criterion, and say whether a listener would find it better than "now", the same, or worse. Candidates that sound alike to you get the same scores.{follows}
Score "now" as well, on the same scale, so that the set can be followed from step to step.
Then rank the candidates from best to worst and name the best: the one that takes the set furthest in the direction above without making the music worse.
Last, advice for whoever writes the next edits. They cannot hear, so be concrete about the part and the sound: what is the weakest thing in the best candidate, and what should the next change fix or add."""

FOLLOWS = """
follows: how far the candidate does what the direction asks, from 1 (nothing of it, or the opposite) to 10 (exactly that, clearly audible). Judge it against "now": an instruction to change something is not followed by a candidate that leaves it as it was."""


def pick_schema(labels: list[str], style: bool, follows: bool) -> dict[str, Any]:
    axes = J.AXES + (("style_fit",) if style else ()) + (("follows",) if follows else ())
    score = {"type": "integer", "minimum": 1, "maximum": 10}
    cand = J._object({
        "heard": {"type": "string", "description": 'What is audibly different from "now", in one sentence.'},
        **{a: score for a in axes}, "overall": score,
        "vs_now": {"type": "string", "enum": ["better", "same", "worse"], "description": 'Against "now", for a listener.'},
    })
    return J._object({
        "now": J._object({"heard": {"type": "string", "description": "The parts and how each sounds, in one or two sentences."},
                          "problems": {"type": "array", "items": {"type": "string"}, "description": "Audible faults, a few words each."},
                          **{a: score for a in axes if a != "follows"}, "overall": score}),
        "candidates": J._object({label: cand for label in labels}),
        "ranking": {"type": "array", "items": {"type": "string", "enum": labels}, "description": "Every candidate, best first."},
        "best": {"type": "string", "enum": labels},
        "reason": {"type": "string", "description": "Why that one, in one or two sentences."},
        "advice": {"type": "string", "description": "For the writer of the next edits, in one or two sentences."},
    })


def weighted(scores: dict[str, Any], weights: dict[str, float]) -> float:
    """One number from a candidate's scores: the weighted mean of the measures it has."""
    used = {k: w for k, w in weights.items() if w > 0 and isinstance(scores.get(k), (int, float))}
    return sum(w * scores[k] for k, w in used.items()) / sum(used.values()) if used else 0.0


# ---------------------------------------------------------------------------------------- the loop


@dataclass
class Config:
    iterations: int = 4
    candidates: int = 4
    cycles: int = 8  # length of every clip the listener hears
    min_layers: int = 3
    max_layers: int = 6
    final_cycles: int = 16  # length of final.wav
    weights: dict[str, float] = field(default_factory=lambda: dict(WEIGHTS))
    elitist: bool = False  # keep the playing version when the best candidate is judged worse than it
    # max_output_tokens of a writing and of a listening call: about three times what they use, since
    # a cut-off answer is paid for and lost, and no more, since the cap is what the budget holds back.
    writer_tokens: int = 3000
    listener_tokens: int = 1500
    seed: int | None = None
    keep_candidates: bool = True  # write every candidate's clip, not only the states


class Evolution:
    """One example: an opening program and the steps that follow."""

    def __init__(self, engine: EngineClient, writer: J.Judge, listener: J.Judge, out: Path, direction: Direction, cfg: Config = Config(),
                 script: dict[str, dict[str, Any]] | None = None, live: bool = False, key: str | None = None, bpm: float | None = None,
                 sounds: list[dict[str, Any]] | None = None, say=print):
        self.engine, self.writer, self.listener, self.out, self.cfg = engine, writer, listener, out, cfg
        self.base, self.script, self.live, self.key, self.bpm, self.say = direction, script or {}, live, key, bpm, say
        self.rng = random.Random(cfg.seed)
        self.prefix = guide(sounds if sounds is not None else engine.sounds(), cfg.min_layers, cfg.max_layers)
        self.limits = R.Limits(max_layers=cfg.max_layers)
        self.pool = ThreadPoolExecutor(max(1, cfg.candidates))
        self.states: list[dict[str, Any]] = []  # code, note, heard, what the listener said of it
        self.kept: list[str] = []  # notes of the edits that were kept, in order
        self.credit = 0.0  # every step adds `updates`, a kept edit spends 1; with 1 saved up a step is due a change (as in jam)
        self.last: dict[str, Any] | None = None  # the step before: what was tried and what came of it
        self.usd = 0.0
        self.calls: list[dict[str, Any]] = []
        out.mkdir(parents=True, exist_ok=True)
        self.log = (out / "steps.jsonl").open("a")

    # -- calls

    @property
    def floor(self) -> float:
        """The audio distance under which a candidate is no step (the reward's floor)."""
        return R.step_bands(None)["floor"]

    def _ask(self, who: J.Judge, kind: str, content: list[dict[str, Any]], schema: dict[str, Any], **kw: Any) -> dict[str, Any]:
        res = who.ask(kind, content, schema, **kw)
        u = res["usage"]
        self.usd += u["usd"]
        self.calls.append({k: u.get(k) for k in ("kind", "usd", "input_tokens", "cached_tokens", "cache_write_tokens", "output_tokens", "seconds")})
        return res["answer"]

    def _write(self, kind: str, text: str, schema: dict[str, Any]) -> dict[str, Any]:
        return self._ask(self.writer, kind, [J._text(text)], schema, instructions=None, prefix=self.prefix, max_output_tokens=self.cfg.writer_tokens)

    # -- the opening

    def open(self, code: str | None = None) -> Heard:
        """State 0: a program Astra writes for the brief, or the one given. A program the engine
        rejects goes back to the writer with the reason, twice at most."""
        d, note = self.base, "seed program"
        if code is None:
            ask = (f"Write the opening program of a set.\nStyle: {d.style_line()}.\n"
                   + (f"Key: {self.key}.\n" if self.key else "") + (f"Tempo: {self.bpm:g} bpm.\n" if self.bpm else "")
                   + (f"Energy: about {d.energy:.1f} on a scale from 0 (sparse, quiet) to 1 (dense, loud, bright).\n" if d.energy is not None else "")
                   + (f'Asked for by the listener: "{d.instruction}"\n' if d.instruction else "")
                   + f"Start the way a set starts: {self.cfg.min_layers} or {self.cfg.min_layers + 1} layers that stand by themselves, "
                   + ("a pad or drone, a low foundation and one sparse musical idea" if beatless(d.style) else "drums, a bass and one musical idea")
                   + ". Later edits build on it, so leave room.")
            answer = self._write("program", ask, PROGRAM_SCHEMA)
            code, note = answer["code"], answer["note"]
            if not self.key and re.fullmatch(r"[A-G][#b]?:[a-z]+", answer.get("key", "")):
                self.key = answer["key"]  # the writer knows what it wrote; an estimate from few notes can be wrong
        h = hear(self.engine, tidy(code), self.cfg.cycles, self.limits, "state-00")
        for _ in range(2):
            if h.ok:
                break
            self.say(f"   opening rejected: {'; '.join(h.failed)[:150]}")
            fixed = self._write("repair", "The engine rejected this program:\n" + "\n".join(f"- {f}" for f in h.failed)
                                + "\nReturn the whole program corrected, changing as little as possible.\n\n" + h.code, REPAIR_SCHEMA)
            h = hear(self.engine, tidy(fixed["code"]), self.cfg.cycles, self.limits, "state-00")
        if not h.ok:
            raise ValueError(f"no playable opening: {'; '.join(h.failed)}")
        if not self.key and h.r.sym.get("key") not in (None, "none"):
            self.key = h.r.sym["key"]  # the key belongs to the set from here on (docs/design.md, Inputs)
        self._keep(h, note)
        self.log.write(json.dumps({"step": 0, "t": time.time(), "accepted": True, "note": note, "code": h.code, "tags": self._tags(h),
                                   "audio": h.r.audio, "direction": asdict(d), "candidates": [], "usd": round(self.usd, 6)}, default=float) + "\n")
        self.log.flush()
        if self.live:
            self.engine.push(h.code, quantize=0, note=note)
        return h

    def _tags(self, h: Heard) -> dict[str, Any]:
        return {"style": self.base.style, "key": self.key, "cpm": round(h.r.cps * 60, 2), "energy": round(h.r.energy, 2)}

    def _keep(self, h: Heard, note: str, said: dict[str, Any] | None = None) -> None:
        n = len(self.states)
        (self.out / f"state-{n:02d}.js").write_text(h.code)
        (self.out / f"state-{n:02d}.wav").write_bytes(J.wav_bytes(h.clip.x, h.clip.sr))
        self.states.append({"n": n, "code": h.code, "note": note, "heard": h, "said": said})

    # -- one step

    def direction(self, step: int) -> Direction:
        """The direction in force at a step: the brief, the script up to this step, then the
        controls of the player page when the loop runs live."""
        d = self.base
        for k in sorted((int(k) for k in self.script), key=int):
            if k <= step:
                d = d.updated(self.script[str(k)])
        return d.updated(self.engine.controls()) if self.live else d

    def _edit_request(self, now: dict[str, Any], d: Direction, k: int, failures: list[str] | None = None) -> str:
        h: Heard = now["heard"]
        lines = ["The program that plays now. Layers are numbered; [0] holds the tempo and shared values.", "", numbered(h.code), "",
                 "Measured: " + measured(h, self.key) + "."]
        said = now.get("said")
        if said:
            lines.append(f"The listener on this version: {said.get('heard', '')}"
                         + (f" Problems: {'; '.join(said['problems'])}." if said.get("problems") else "")
                         + (f" Advice: {said['advice']}" if said.get("advice") else ""))
        if self.kept:
            lines.append("Edits kept so far: " + "; ".join(f"{i}. {n.rstrip('.')}" for i, n in enumerate(self.kept, 1)) + ".")
        if self.last:
            for c in self.last["tried"]:
                lines.append(f"- tried in the last step, {c['fate']}: {c['note']}" + (f" ({c['why']})" if c.get("why") else ""))
        steps = [s["moved"] for s in self.states[1:] if s.get("moved") is not None]
        if steps:  # the writer cannot hear how little an edit did: the measurement says it
            far = moved(self.states[0]["heard"], h)
            lines.append("How far each kept edit moved the sound (the share of the loudness map over time and frequency that changed): "
                         + ", ".join(f"{x:.3f}" for x in steps) + (f"; the set is now {far:.3f} from its opening" if far is not None else "")
                         + ". For scale: a live coder's edit moves it by 0.06 at the median, a new layer by 0.17, and two different pieces of one style are 0.3 apart.")
        lines += ["", f"Direction. Style: {d.style_line()}. Key: {self.key or 'as it is'}; keep key and tempo unless the instruction says otherwise."]
        if d.energy is not None:
            lines.append(f"Energy asked for: {d.energy:.2f} (now {h.r.energy:.2f}; 0 is sparse, quiet and dark, 1 dense, loud and bright).")
        if d.instruction:
            lines.append(f'Instruction from the person steering the set, above everything else: "{d.instruction}"')
        lo = R.step_bands(d.change)["distance"][0]
        lines.append(f"Size of an edit: {d.edit_size()}. Every edit must be heard at once by someone who knows the loop: on the scale above it "
                     f"should move the sound by {lo:.3f} or more, and an edit under {self.floor:g} is thrown away unheard. Refining what is "
                     "there (a touch more resonance, a slightly longer tail, a velocity pattern) is too little; change what the part plays, how it "
                     "sounds or whether it plays at all. An edit may remove a layer (an empty text) or replace one outright.")
        if failures:
            lines += ["", "These edits were just rejected and must not come back as they were:"] + [f"- {f}" for f in failures]
        lines += ["", f"Write {k} edits of this program. Each is a candidate for the next version: the listener hears all of them next to the "
                      "version that plays, and one is kept. Make them different kinds of change, not several values of one number: for "
                      "example one on the sound of a layer (envelope, filter, drive, space), one on a pattern (rhythm or notes), one that "
                      "adds movement over several bars, one on the arrangement (a layer the music lacks, or the weakest layer replaced or "
                      "removed). An edit gives the whole new text of each layer it touches."]
        return "\n".join(lines)

    def _candidates(self, now: dict[str, Any], edits: list[dict[str, Any]], step: int, start: int = 0) -> list[dict[str, Any]]:
        """Each edit applied, run through the engine and gated."""
        parent: Heard = now["heard"]
        out = []
        for i, e in enumerate(edits, start):
            c: dict[str, Any] = {"i": i, "note": str(e.get("note", "")).strip()[:200], "changes": e.get("changes") or [], "code": None, "failed": []}
            try:
                c["code"] = apply(parent.code, c["changes"])
            except (ValueError, KeyError, TypeError) as err:
                c["failed"] = [f"edit: {err}"]
            out.append(c)
        if len({c["code"] for c in out if c["code"]}) < len([c for c in out if c["code"]]):
            seen: set[str] = set()
            for c in out:
                if c["code"] in seen:
                    c["failed"], c["code"] = ["edit: the same program as another candidate"], None
                seen.add(c["code"] or "")
        live = [c for c in out if c["code"]]
        for c, h in zip(live, self.pool.map(lambda c: hear(self.engine, c["code"], self.cfg.cycles, self.limits, f"step-{step:02d}-cand-{c['i']}"), live)):
            c["h"], c["failed"] = h, list(h.failed)
            c["moved"] = moved(parent, h) if h.ok else None
            if h.ok and c["moved"] < self.floor:  # nobody would hear it, so the listener is not asked (docs/kickoff.md, finding 7)
                c["failed"] = [f"no audible change: it moved the sound by {c['moved']:.3f}, and under {self.floor:g} nobody hears a step"]
        return out

    def step(self, step: int) -> dict[str, Any]:
        cfg, now = self.cfg, self.states[-1]
        parent: Heard = now["heard"]
        d = self.direction(step)
        spent, t0 = self.usd, time.monotonic()
        edits = self._write("edits", self._edit_request(now, d, cfg.candidates), EDITS_SCHEMA)["edits"][: cfg.candidates]
        cands = self._candidates(now, edits, step)
        if sum(not c["failed"] for c in cands) < 2 and len(cands) - sum(not c["failed"] for c in cands) > 0:
            # Too few to choose from: ask once more for as many as were lost, saying what went wrong.
            lost = [f"{c['note']}: {'; '.join(c['failed'])[:160]}" for c in cands if c["failed"]]
            more = self._write("edits", self._edit_request(now, d, len(lost), lost), EDITS_SCHEMA)["edits"][: len(lost)]
            cands += self._candidates(now, more, step, start=len(cands))
        valid = [c for c in cands if not c["failed"]]
        rec: dict[str, Any] = {"step": step, "t": time.time(), "direction": asdict(d), "tags": self._tags(parent), "prev_code": parent.code,
                               "proposals": len(cands), "valid": len(valid)}
        answer, winner = None, None
        updates = d.updates if d.updates is not None else (0.0 if cfg.elitist else 1.0)
        self.credit = min(self.credit + updates, 1.0 + updates)
        due = self.credit >= 1.0 - 1e-9  # a change is owed: the best candidate is kept even when it is judged worse
        rec.update(updates=updates, due=due)
        if valid:
            order = list(range(len(valid)))
            self.rng.shuffle(order)  # the listener must not learn anything from the position
            labels = [f"c{j + 1}" for j in range(len(valid))]
            for label, k in zip(labels, order):
                valid[k]["label"] = label
            shown = [parent.clip] + [valid[k]["h"].clip for k in order]
            wavs = [J.wav_bytes(c.x.mean(axis=1, keepdims=True), c.sr) for c in J.level_match(shown)]  # it hears the mono sum anyway
            content = [J._text('Clip "now":'), J._audio(wavs[0])]
            for label, wav in zip(labels, wavs[1:]):
                content += [J._text(f"Candidate {label}:"), J._audio(wav)]
            task = PICK_TASK.format(n=len(valid), candidates="candidate edits" if len(valid) > 1 else "candidate edit", labels=", ".join(labels),
                                    direction=d.for_listener(parent.r.energy), follows=FOLLOWS if d.asks else "")
            answer = self._ask(self.listener, "pick", content + [J._text(task)], pick_schema(labels, bool(d.style), d.asks),
                               audio_s=sum(c.seconds for c in shown), max_output_tokens=cfg.listener_tokens)
            rank = {label: i for i, label in enumerate(answer.get("ranking") or [])}
            for c in valid:
                c["astra"] = answer["candidates"][c["label"]]
                c["astra_score"] = round(weighted(c["astra"], cfg.weights), 3)
            # The weighted measures choose, among the candidates the listener called better when
            # there are any: one it called the same is a step nobody asked for (docs/kickoff.md,
            # step 0). The listener's own ranking settles a tie.
            # Without a change owed (Direction.updates), only a candidate it called better, or
            # failing that one it called the same, is kept: never one it called worse.
            verdict = lambda *v: [c for c in valid if c["astra"]["vs_now"] in v]
            pool = verdict("better") or verdict("same") or (valid if due else [])
            if pool:
                winner = max(pool, key=lambda c: (c["astra_score"], -rank.get(c["label"], len(valid)), c["label"] == answer["best"]))
            # What it says of "now" is the fuller description: the parts, and the faults it hears.
            now["said"] = {**(now.get("said") or {}), **{k: v for k, v in answer["now"].items() if not isinstance(v, int)},
                           **({} if now.get("said") else {"advice": None})}
            # A kept version is scored twice, as a candidate and one step later as "now": both are
            # logged, and how far they agree says how steady the listener is.
            now["as_now"] = {k: v for k, v in answer["now"].items() if isinstance(v, int)}
            now.setdefault("scores", now["as_now"])

        for c in cands:  # what the next step's writer is told about this one
            h: Heard | None = c.get("h")
            verdict = {"better": "better than before", "same": "the same as before", "worse": "worse than before"}.get(c.get("astra", {}).get("vs_now"), "")
            c["fate"] = "kept" if c is winner else "rejected by the engine" if c["failed"] else f"heard and not kept ({verdict})" if "astra" in c else "not heard"
            c["why"] = "; ".join(c["failed"])[:160] if c["failed"] else c.get("astra", {}).get("heard", "")
            if not c["failed"] and c.get("moved") is not None:
                c["why"] = f"moved the sound by {c['moved']:.3f}. " + c["why"]
            if h is not None and h.clip is not None and cfg.keep_candidates:
                (self.out / f"step-{step:02d}-cand-{c['i']}.wav").write_bytes(J.wav_bytes(h.clip.x, h.clip.sr))
        self.last = {"tried": [{"note": c["note"], "fate": c["fate"], "why": c["why"]} for c in cands if c is not winner]}

        rec["candidates"] = []
        for c in cands:
            h = c.get("h")
            scored = R.score(h.r, parent.r, None, d.energy, self.limits, key=self.key, change=d.change) if h is not None else R.Score(R.GATE_PENALTY, False, failed=c["failed"])
            rec["candidates"].append({
                "i": c["i"], "op": "edit", "note": c["note"], "changes": c["changes"], "code": c["code"], "failed": c["failed"],
                "hole": hole(parent.code, c["code"]) if c["code"] else None,
                "score": {**scored.as_dict(), "ok": scored.ok and not c["failed"], "failed": c["failed"] or scored.failed},  # the reward, for comparison
                "audio": h.r.audio if h is not None else None, "energy": round(h.r.energy, 3) if h is not None and h.r.ok else None,
                "edit_ratio": round(R.edit_ratio(parent.code, c["code"]), 3) if c["code"] else None,
                "moved": None if c.get("moved") is None else round(c["moved"], 5),
                "label": c.get("label"), "astra": c.get("astra"), "astra_score": c.get("astra_score"), "chosen": c is winner,
            })
        far = moved(self.states[0]["heard"], winner["h"]) if winner else None
        rec["moved"] = {"step": None if not winner or winner.get("moved") is None else round(winner["moved"], 5), "from_opening": None if far is None else round(far, 5)}
        rec.update(judge=answer, weights=cfg.weights, accepted=winner is not None, code=winner["code"] if winner else parent.code,
                   note=winner["note"] if winner else None, usd=round(self.usd - spent, 6), seconds=round(time.monotonic() - t0, 1))
        if winner:
            self.credit = max(0.0, self.credit - 1.0)
            said = {"heard": winner["astra"]["heard"], "advice": answer["advice"], "vs_before": winner["astra"]["vs_now"],
                    **{k: v for k, v in winner["astra"].items() if isinstance(v, int)}}
            self._keep(winner["h"], winner["note"], said)
            self.states[-1]["scores"] = {k: v for k, v in winner["astra"].items() if isinstance(v, int)}
            self.states[-1]["moved"] = winner.get("moved")
            self.kept.append(winner["note"])
            if self.live:
                self.engine.push(winner["code"], quantize=4, note=winner["note"])
        elif answer:
            now["said"] = {**(now.get("said") or {}), "advice": answer["advice"]}
        self.log.write(json.dumps(rec, default=float) + "\n")
        self.log.flush()
        return rec

    # -- the whole example

    def run(self, code: str | None = None) -> dict[str, Any]:
        t0, stopped, misses = time.monotonic(), None, 0
        try:
            self.open(code)
            self.say(f"   0  opening: {self.states[0]['note']}")
            for step in range(1, self.cfg.iterations + 1):
                try:
                    rec = self.step(step)
                except J.BudgetError:
                    raise
                except J.JudgeError as err:  # a cut-off or refused answer: the version that plays stays
                    misses += 1
                    self.say(f"  {step:2d}  call failed: {err}")
                    if misses >= 2 or self.writer.halted or self.listener.halted:
                        stopped = str(err)
                        break
                    continue
                best = next((c for c in rec["candidates"] if c["chosen"]), None)
                self.say(f"  {step:2d}  heard {rec['valid']}/{rec['proposals']}  "
                         + (f"kept: {best['note']}  [{best['astra']['vs_now']}, overall {best['astra']['overall']}]" if best
                            else "no change: every candidate was judged worse than what plays" if rec["valid"] else "nothing kept")
                         + f"  (updates {rec['updates']:.2f})"
                         + f"  {rec['usd']:.3f} USD")
        except J.BudgetError as err:
            stopped = str(err)
        except (J.JudgeError, ValueError) as err:
            stopped = str(err)
        finally:
            self.log.close()
            self.pool.shutdown(wait=False)
        return self.finish(stopped, time.monotonic() - t0)

    def finish(self, stopped: str | None, seconds: float) -> dict[str, Any]:
        """final.js, final.wav and evolution.wav, and the summary the report is built from."""
        summary: dict[str, Any] = {"dir": str(self.out), "style": self.base.style, "mood": self.base.mood, "key": self.key, "stopped": stopped,
                                   "usd": round(self.usd, 4), "seconds": round(seconds, 1), "calls": self.calls, "states": []}
        if self.states:
            last = self.states[-1]
            (self.out / "final.js").write_text(last["code"])
            gap = np.zeros((int(GAP_S * RENDER_SR), 2), dtype=np.float32)
            reel = [p for s in self.states for p in (s["heard"].clip.x, gap)][:-1]
            (self.out / "evolution.wav").write_bytes(J.wav_bytes(np.concatenate(reel), RENDER_SR))
            au = self.engine.render(last["code"], cycles=self.cfg.final_cycles, sample_rate=RENDER_SR)
            if au.get("ok"):
                (self.out / "final.wav").write_bytes(au["wav"])
            at = 0.0
            for s in self.states:
                h: Heard = s["heard"]
                summary["states"].append({"n": s["n"], "note": s["note"], "starts_at_s": round(at, 1), "bpm": round(h.r.sym.get("bpm", 0), 1),
                                          "layers": h.r.n_layers, "energy": round(h.r.energy, 2), "scores": s.get("scores"), "as_now": s.get("as_now"),
                                          "said": s.get("said"), "moved": None if s.get("moved") is None else round(s["moved"], 4),
                                          "from_opening": round(moved(self.states[0]["heard"], h) or 0.0, 4)})
                at += h.clip.seconds + GAP_S
            summary["bpm"] = summary["states"][-1]["bpm"]
        (self.out / "summary.json").write_text(json.dumps(summary, indent=1, default=float))
        return summary


# ------------------------------------------------------------------------------------------ report


def report(root: Path) -> Path:
    """README.md and index.html for a folder of examples, from their logs. The page plays the
    audio from the files next to it, so it opens straight from disk."""
    rows = []
    for f in sorted(root.glob("*/summary.json")):
        s = json.loads(f.read_text())
        steps = [json.loads(line) for line in (f.parent / "steps.jsonl").read_text().splitlines() if line.strip()]
        rows.append((f.parent, s, steps))
    md = [f"# {root.name}", "",
          "Programs written, edited and chosen by GPT-6.3 Astra (`python -m evercycle.evolve`). Each example is an opening and the edits kept after it.",
          "`final.wav` is the last version; `evolution.wav` plays every version in order, with 0.4 s of silence between them. Scores are Astra's own, 1 to 10.", ""]
    page = ["<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width, initial-scale=1'>",
            f"<title>{html.escape(root.name)}</title>",
            "<style>:root{color-scheme:dark;--bg:#101214;--panel:#171a1d;--line:#262b30;--text:#d7dce1;--dim:#8a949e;--good:#3fb37a;--bad:#e06c6c}"
            "body{margin:0 auto;max-width:1080px;padding:24px 16px 80px;background:var(--bg);color:var(--text);font:14px/1.55 system-ui,sans-serif}"
            "h1{font-size:20px}h2{font-size:16px;margin:40px 0 4px;padding-top:20px;border-top:1px solid var(--line)}p{margin:6px 0}.dim{color:var(--dim)}"
            "audio{width:100%;height:36px;margin:4px 0 10px}pre{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:12px;overflow:auto;font:12.5px/1.5 ui-monospace,Menlo,Consolas,monospace}"
            "table{border-collapse:collapse;width:100%;margin:8px 0}td,th{border-bottom:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:top}"
            "th{color:var(--dim);font-weight:500;font-size:12px}td.n{font-variant-numeric:tabular-nums;white-space:nowrap}details{margin:6px 0}"
            "summary{cursor:pointer;color:var(--dim)}.kept{color:var(--good)}.fail{color:var(--bad)}.cand audio{height:30px;margin:2px 0}</style>",
            f"<h1>{html.escape(root.name)}</h1>",
            "<p class=dim>Programs written, edited and chosen by GPT-6.3 Astra. Each example is an opening and the edits kept after it. "
            "Scores are Astra's own, from 1 to 10: they say what it preferred, not whether it was right.</p>"]
    e = html.escape
    for folder, s, steps in rows:
        name, states = folder.name, s["states"]
        title = f"{name}: {s.get('style') or ''}" + (f", {s['mood']}" if s.get("mood") else "")
        first, last = (states[0].get("scores") or {}).get("overall"), (states[-1].get("scores") or {}).get("overall") if states else None
        md += [f"## {title}", "", f"{s.get('bpm', '?')} bpm, key {s.get('key')}, {len(states)} versions, {s['usd']:.2f} USD"
               + (f", Astra's overall {first} -> {last}" if first and last else "") + (f". Stopped early: {s['stopped']}" if s.get("stopped") else "."), ""]
        md += [f"- {st['starts_at_s']:>6} s  version {st['n']}: {st['note']}" + (f" (overall {st['scores']['overall']})" if st.get("scores") else "") for st in states] + [""]
        page += [f"<h2 id='{e(name)}'>{e(title)}</h2>",
                 f"<p class=dim>{s.get('bpm', '?')} bpm · key {e(str(s.get('key')))} · {len(states)} versions · {s['usd']:.2f} USD"
                 + (f" · Astra's overall {first} → {last}" if first and last else "") + (f" · <span class=fail>stopped early: {e(s['stopped'])}</span>" if s.get("stopped") else "") + "</p>"]
        if not states:
            continue
        page += [f"<p>Last version</p><audio controls preload=none src='{e(name)}/final.wav'></audio>",
                 f"<p>Every version in order</p><audio controls preload=none src='{e(name)}/evolution.wav'></audio>",
                 "<table><tr><th>Version</th><th>At</th><th>Edit kept</th><th title='As a candidate, and when it was scored again one step later as the playing version'>Overall</th>"
                 "<th>What Astra heard</th></tr>"]
        for st in states:
            said = st.get("said") or {}
            overall, again = (st.get("scores") or {}).get("overall", ""), (st.get("as_now") or {}).get("overall")
            later = f" <span class=dim>({again} a step later)</span>" if st["n"] and again is not None else ""
            page.append(f"<tr><td class=n>{st['n']}</td><td class=n>{st['starts_at_s']:.0f} s</td><td>{e(st['note'])}</td>"
                        f"<td class=n>{overall}{later}</td><td>{e(said.get('heard') or '')}</td></tr>")
        page.append("</table>")
        for rec in steps[1:]:
            d = rec["direction"]
            asked = " · ".join(x for x in [f"instruction: {d['instruction']}" if d.get("instruction") else "", f"energy {d['energy']:.2f}" if d.get("energy") is not None else "",
                                           f"change {d['change']:.2f}"] if x)
            page += [f"<details class=cand><summary>Step {rec['step']}: {rec['valid']} of {rec['proposals']} candidates heard · {e(asked)}</summary>",
                     "<table><tr><th>Candidate</th><th>Edit</th><th>Score</th><th>Against before</th><th>What Astra heard, or why the engine refused</th></tr>"]
            for c in rec["candidates"]:
                a = c.get("astra") or {}
                wav = f"{name}/step-{rec['step']:02d}-cand-{c['i']}.wav"
                audio = f"<audio controls preload=none src='{e(wav)}'></audio>" if (folder / Path(wav).name).exists() else ""
                page.append(f"<tr><td class='n {'kept' if c['chosen'] else ''}'>{c.get('label') or '–'}{' kept' if c['chosen'] else ''}</td><td>{e(c['note'])}{audio}</td>"
                            f"<td class=n>{c.get('astra_score') or ''}</td><td class=n>{e(a.get('vs_now', ''))}</td>"
                            f"<td class='{'fail' if c['failed'] else ''}'>{e(a.get('heard') or '; '.join(c['failed']))}</td></tr>")
            page.append("</table>" + (f"<p class=dim>Advice for the next step: {e(rec['judge']['advice'])}</p>" if rec.get("judge") else "") + "</details>")
        page.append(f"<details><summary>Code of the last version</summary><pre>{e((folder / 'final.js').read_text())}</pre></details>")
    total = sum(s["usd"] for _, s, _ in rows)
    tried = [c for _, _, steps in rows for rec in steps[1:] for c in rec["candidates"]]
    heard = [c for c in tried if not c["failed"]]
    kept = [c for c in tried if c["chosen"]]
    facts = [f"{len(rows)} example{'s' if len(rows) != 1 else ''}, {total:.2f} USD in all.",
             f"{len(heard)} of {len(tried)} edits passed the engine and its gates ({len(heard) / max(1, len(tried)):.0%})."]
    if kept:
        better = sum(c["astra"]["vs_now"] == "better" for c in kept)
        facts.append(f"Of {len(kept)} edits kept, Astra called {better} better than the version before, "
                     f"{sum(c['astra']['vs_now'] == 'same' for c in kept)} the same and {sum(c['astra']['vs_now'] == 'worse' for c in kept)} worse.")
        spots = [int(c["label"][1:]) for c in kept if c.get("label")]
        facts.append("Position of the kept candidate among those played: " + ", ".join(f"{p}: {spots.count(p)}" for p in sorted(set(spots))) + ".")
    pairs = [(s["states"][0]["scores"]["overall"], s["states"][-1]["scores"]["overall"]) for _, s, _ in rows
             if len(s["states"]) > 1 and s["states"][0].get("scores") and s["states"][-1].get("scores")]
    if pairs:
        facts.append(f"Astra's overall score, opening to last version: {statistics.fmean(a for a, _ in pairs):.1f} to {statistics.fmean(b for _, b in pairs):.1f} "
                     f"over {len(pairs)} example{'s' if len(pairs) != 1 else ''}; the opening is scored as the playing version and the last one as a candidate.")
    steps_moved = [st["moved"] for _, s, _ in rows for st in s["states"][1:] if st.get("moved") is not None]
    ends = [s["states"][-1]["from_opening"] for _, s, _ in rows if len(s["states"]) > 1 and s["states"][-1].get("from_opening") is not None]
    if steps_moved and ends:
        facts.append(f"Distance travelled: a kept edit moved the sound by {statistics.median(steps_moved):.3f} (median of {len(steps_moved)}), and a last version is "
                     f"{statistics.median(ends):.3f} from its opening (median). A live coder's edit moves it by 0.06; two pieces of one style are 0.3 apart.")
    twice = [(st["scores"]["overall"], st["as_now"]["overall"]) for _, s, _ in rows for st in s["states"][1:] if st.get("scores") and st.get("as_now")]
    if twice:
        facts.append(f"Versions scored twice, as a candidate and a step later as the playing version: {sum(a == b for a, b in twice)} of {len(twice)} got the same "
                     f"overall score both times, and the mean difference is {statistics.fmean(abs(a - b) for a, b in twice):.1f} points.")
    md[4:4] = facts + [""]
    page[5:5] = ["<p>" + " ".join(e(f) for f in facts) + "</p>"]
    (root / "README.md").write_text("\n".join(md) + "\n")
    (root / "index.html").write_text("\n".join(page) + "\n</html>\n")
    return root / "index.html"


# --------------------------------------------------------------------------------------------- CLI


def expected(writer: J.Judge, listener: J.Judge, prefix: str, cfg: Config, examples: int, bpm: float = 135.0) -> dict[str, float]:
    """Calls and cost of `examples` runs, before any is made. Repairs and second requests are
    counted as one extra writing call in five."""
    cached = len(prefix) / J.PREFIX_CHARS_PER_TOKEN
    clip_s = cfg.cycles * 240.0 / bpm
    schema = pick_schema([f"c{i + 1}" for i in range(cfg.candidates)], True, True)
    opening = writer.expect_call("program", 100, cached, 600)
    edits = writer.expect_call("edits", 1300, cached, 230 * cfg.candidates)
    pick = listener.expect_call("pick", listener._input_tokens((cfg.candidates + 1) * clip_s, schema, PICK_TASK + FOLLOWS), 0, 110 * cfg.candidates + 100)
    per = opening + cfg.iterations * (1.2 * edits + pick)
    # The guide is written to the cache once for each kind of writing call (the answer's schema is
    # part of what is cached), and again when half an hour has passed without a call.
    first_write = 2 * cached * J.PRICES[writer.model]["cache_write"] / 1e6
    return {"calls": examples * (1 + 2 * cfg.iterations), "opening": opening, "edits": edits, "pick": pick, "example": per,
            "total": examples * per + first_write, "audio_min": examples * cfg.iterations * (cfg.candidates + 1) * clip_s / 60}


def _weights(text: str | None) -> dict[str, float]:
    w = dict(WEIGHTS)
    for item in filter(None, (text or "").split(",")):
        k, _, v = item.partition("=")
        if k.strip() not in WEIGHTS:
            raise SystemExit(f"--weights: no measure {k.strip()!r} (measures: {', '.join(WEIGHTS)})")
        w[k.strip()] = float(v)
    return w


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.evolve", description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=["run", "batch", "report"])
    ap.add_argument("path", nargs="?", help="report: the folder of a batch")
    ap.add_argument("--style", default="techno", help="run: " + ", ".join(STYLES) + ", or any text")
    ap.add_argument("--only", help="batch: only the briefs of these styles, separated by commas")
    ap.add_argument("--mood", help="run: a few words on the character of the set")
    ap.add_argument("--key", help="run: the key, e.g. C:minor (the writer chooses when left out)")
    ap.add_argument("--bpm", type=float, help="run: the tempo (the writer chooses when left out)")
    ap.add_argument("--instruction", help="run: an instruction that holds from the first step")
    ap.add_argument("--energy", type=float, help="run: energy target, 0 to 1")
    ap.add_argument("--change", type=float, default=0.5, help="how large one edit is: 0 one number, 0.5 one layer, 1 half of the layers")
    ap.add_argument("--script", help="run: JSON file {step: {control: value}} that changes the direction from a step on")
    ap.add_argument("--live", action="store_true", help="run: read the controls of the player page before every step and play each kept version")
    ap.add_argument("--seed-file", help="run: start from this program instead of asking for one")
    ap.add_argument("--n", type=int, default=10, help="batch: how many examples")
    ap.add_argument("--briefs", help="batch: JSON file with a list of {style, mood, key, bpm, script}; the built-in ten when left out")
    ap.add_argument("--jobs", type=int, default=3, help="batch: examples made at the same time")
    ap.add_argument("--iterations", type=int, default=4, help="steps after the opening")
    ap.add_argument("--candidates", type=int, default=4, help="edits written and heard at each step")
    ap.add_argument("--cycles", type=int, default=8, help="length of each clip the listener hears")
    ap.add_argument("--max-layers", type=int, default=6)
    ap.add_argument("--weights", help="how much each measure counts in the choice, e.g. overall=2,follows=3,mix=0 (measures: " + ", ".join(WEIGHTS) + ")")
    ap.add_argument("--elitist", action="store_true", help="keep the playing version when the best candidate is judged worse than it (the same as --updates 0)")
    ap.add_argument("--updates", type=float, help="run: the least share of steps that end in a change, 0 to 1 (1 when left out; --live reads it from the player): "
                    "a step that is not due one keeps a candidate only when it is not judged worse than what plays")
    ap.add_argument("--writer-effort", default="low", choices=list(J.OUTPUT_CAP))
    ap.add_argument("--judge-effort", default="low", choices=list(J.OUTPUT_CAP))
    ap.add_argument("--seed", type=int, help="seed of the order in which candidates are played")
    ap.add_argument("--name", help="folder under runs/evolve/ (the time when left out)")
    ap.add_argument("--no-candidate-audio", action="store_true", help="write the clips of the kept versions only")
    ap.add_argument("--budget", type=float, help="USD a day that calls may cost (EC_JUDGE_BUDGET_USD; no limit when neither is set)")
    ap.add_argument("--dry-run", action="store_true", help="show the calls and their expected cost, and make none")
    ap.add_argument("--port", type=int, default=8770, help="engine port (started if not already running)")
    args = ap.parse_args(argv)

    if args.cmd == "report":
        if not args.path:
            ap.error("report takes the folder of a batch")
        print(f"report: {report(Path(args.path))}")
        return 0

    cfg = Config(iterations=args.iterations, candidates=args.candidates, cycles=args.cycles, max_layers=args.max_layers,
                 weights=_weights(args.weights), elitist=args.elitist, seed=args.seed, keep_candidates=not args.no_candidate_audio)
    ledger = J.Ledger(budget=args.budget)
    writer, listener = J.Judge(effort=args.writer_effort, ledger=ledger), J.Judge(effort=args.judge_effort, ledger=ledger)
    if args.cmd == "run":
        briefs = [{"style": args.style, "mood": args.mood, "key": args.key, "bpm": args.bpm, "instruction": args.instruction, "energy": args.energy,
                   "script": json.loads(Path(args.script).read_text()) if args.script else None}]
    else:
        briefs = json.loads(Path(args.briefs).read_text()) if args.briefs else BRIEFS
        if args.only:
            wanted = {canonical_style(x) for x in args.only.split(",")}
            briefs = [b for b in briefs if canonical_style(b.get("style")) in wanted] or ap.error(f"--only: no brief in {args.only}")
            args.n = min(args.n, len(briefs))
        briefs = [briefs[i % len(briefs)] for i in range(args.n)]
    root = RUNS / (args.name or time.strftime("%Y%m%d-%H%M%S"))

    with EngineProcess(port=args.port, pages=max(4, args.candidates), timeout_s=120) as engine:
        sounds = engine.sounds()
        prefix = guide(sounds, cfg.min_layers, cfg.max_layers)
        est = expected(writer, listener, prefix, cfg, len(briefs))
        print(f"{len(briefs)} examples of {cfg.iterations} steps with {cfg.candidates} candidates: about {est['calls']:.0f} calls and "
              f"{est['audio_min']:.0f} min of audio, {est['total']:.2f} USD ({est['example']:.2f} an example: opening {est['opening']:.3f}, "
              f"a step {1.2 * est['edits'] + est['pick']:.3f}); {ledger.standing()}")
        if args.dry_run:
            return 0
        if est["total"] > ledger.left():
            print("over budget: nothing was sent (--budget USD raises it for this run, fewer --n or --iterations lowers the cost)")
            return 2
        if args.live:
            print(f"open http://127.0.0.1:{args.port}/player.html, press Start audio and use the controls")

        def one(item: tuple[int, dict[str, Any]]) -> dict[str, Any]:
            i, b = item
            slug = re.sub(r"[^a-z0-9]+", "-", canonical_style(b.get("style")) or "set").strip("-")
            out = root / f"{i + 1:02d}-{slug}"
            d = Direction(style=b.get("style"), mood=b.get("mood"), instruction=b.get("instruction"), energy=b.get("energy"), change=b.get("change", args.change),
                          updates=b.get("updates", args.updates))
            lines: list[str] = []
            mine = replace(cfg, seed=None if cfg.seed is None else cfg.seed + i)  # another order of play in each example
            ev = Evolution(engine, writer, listener, out, d, mine, script=b.get("script"), live=args.live and len(briefs) == 1, key=b.get("key"),
                           bpm=b.get("bpm"), sounds=sounds, say=print if len(briefs) == 1 or args.jobs == 1 else lines.append)
            s = ev.run(Path(args.seed_file).read_text() if args.seed_file else None)
            print(f"[{out.name}] {len(s['states'])} versions, {s['usd']:.2f} USD, {s['seconds']:.0f} s" + (f"; stopped: {s['stopped']}" if s["stopped"] else "")
                  + "".join("\n" + line for line in lines), flush=True)
            return s

        with ThreadPoolExecutor(max(1, min(args.jobs, len(briefs)))) as pool:
            done = list(pool.map(one, enumerate(briefs)))
    index = report(root)
    print(f"{sum(bool(s['states']) for s in done)} of {len(done)} examples for {sum(s['usd'] for s in done):.2f} USD -> {index}\n{ledger.standing()}")
    return 0 if all(s["states"] and not s["stopped"] for s in done) else 1


if __name__ == "__main__":
    raise SystemExit(main())
