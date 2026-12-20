"""Composite reward for one edit: hard gates first, then target-band terms in [0, 1].

The same function ranks candidates at play time and labels rollouts for training. Terms reward
being inside a healthy range, never "more is better", so they cannot be maximised by making
the music louder, denser or more random. Learned critics (aesthetics, text-audio alignment)
plug in through `critics`; held-out evaluators must stay out of this file.
"""

from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import numpy as np

from . import audio as A
from . import blocks as B
from .features import energy_tag, in_key, symbolic


# Every band and gate of the reward in one place: (lo, hi, soft) means 1 inside [lo, hi], falling
# linearly to 0 at distance `soft` outside. `calibration.json` (written by evercycle.calibrate from
# percentiles over rendered corpus programs) overrides these starting values.
BANDS: dict[str, Any] = {
    "events_per_second": (2.0, 14.0, 10.0),
    "voices": (2, 8, 4),
    "polyphony_max": (1, 12, 8),
    "grid_fit": (0.9, 1.0, 0.4),
    "onset_entropy": (0.35, 0.95, 0.35),
    "in_scale": (0.85, 1.0, 0.35),
    "rms_db": (-24.0, -9.0, 12.0),
    "crest_db": (6.0, 22.0, 6.0),
    "top_band_share": (0.0, 0.75, 0.25),  # largest of low / mid / high share of the spectrum
    "dc": (0.0, 0.01, 0.05),
    "clip_frac": (0.0, 0.002, 0.02),  # share of samples at full scale, below the hard gate
    "edit_distance": (0.01, 0.25, 0.25),  # audio distance between consecutive versions (cheap descriptor)
    "edit_distance_learned": (0.007, 0.16, 0.16),  # the same with a learned audio embedding (CLAP)
    "level_jump_db": (0.0, 4.0, 6.0),
    "novelty": (0.01, 1.0, 0.01),  # distance to the nearest remembered state
    "novelty_learned": (0.015, 1.0, 0.015),
    "energy_gap": (0.0, 0.1, 0.5),
    "edit_ratio": (0.02, 0.45, 0.35),
    # energy = 0.5 density quantile + 0.3 level + 0.2 brightness; these map level and brightness to 0..1
    "energy_level_db": (-36.0, -12.0),
    "energy_centroid_hz": (0.0, 3000.0),
}
GATES: dict[str, float] = {
    "min_events_per_cycle": 2.0, "max_events_per_cycle": 256.0, "min_layers": 1, "max_layers": 10, "max_chars": 4000,
    "max_silence_frac": 0.5, "max_clip_frac": 0.002, "min_rms_db": -45.0,
}
_CAL = Path(__file__).with_name("calibration.json")
if _CAL.exists():
    _loaded = json.loads(_CAL.read_text())
    BANDS.update({k: tuple(v) for k, v in _loaded.get("bands", {}).items()})
    GATES.update(_loaded.get("gates", {}))


# Sample rate of the renders the reward listens to. Offline rendering time is roughly proportional
# to it (reverb convolution dominates), and nothing the reward measures needs more than 11 kHz of
# bandwidth; exports for listening use the engine's 44.1 kHz default.
RENDER_SR = 22050


def band(x: float, lo: float, hi: float, soft: float) -> float:
    """1 inside [lo, hi], falling linearly to 0 at distance `soft` outside."""
    if lo <= x <= hi:
        return 1.0
    d = (lo - x) if x < lo else (x - hi)
    return float(max(0.0, 1.0 - d / soft))


@dataclass
class Rendered:
    """Everything measured about one program."""

    code: str
    ok: bool
    error: str | None = None
    stage: str | None = None
    cps: float = 0.5
    cycles: int = 0
    unknown_sounds: list[str] = field(default_factory=list)
    invalid_events: list[str] = field(default_factory=list)  # values the synth refuses, e.g. a chord name as a note
    sym: dict[str, Any] = field(default_factory=dict)
    audio: dict[str, float] | None = None
    emb: np.ndarray | None = None
    learned_emb: bool = False  # emb comes from a learned audio encoder, not the cheap descriptor
    critics: dict[str, float] = field(default_factory=dict)
    observed: dict[str, Any] = field(default_factory=dict)  # held-out judges: logged, never scored
    n_layers: int = 0
    failed_events: int = 0  # events the synth engine could not play; they are missing from the audio
    render_failures: list[str] = field(default_factory=list)

    @property
    def energy(self) -> float:
        """0..1 intensity used by the conductor and by the editor's @energy tag: where the event
        density sits among corpus programs, blended with level and brightness once audio exists."""
        dens = energy_tag(self.sym.get("events_per_second", 0.0))
        if not self.audio:
            return dens
        lo, hi = BANDS["energy_level_db"]
        level = float(np.clip((self.audio["rms_db"] - lo) / (hi - lo), 0.0, 1.0))
        lo, hi = BANDS["energy_centroid_hz"]
        bright = float(np.clip((self.audio["centroid_hz"] - lo) / (hi - lo), 0.0, 1.0))
        return float(0.5 * dens + 0.3 * level + 0.2 * bright)


def measure(engine, code: str, cycles: int = 4, with_audio: bool = True, start: int = 0,
            critics: dict[str, Callable] | None = None, prompt: str | None = None,
            embed: Callable | None = None, sample_rate: int = RENDER_SR,
            observers: dict[str, Callable] | None = None) -> Rendered:
    """Run a program through the engine and collect symbolic and audio measurements. `embed`
    replaces the cheap audio descriptor with a learned embedding (critics.Clap.embed)."""
    ev = engine.events(code, cycles=cycles, start=start)
    if not ev.get("ok"):
        return Rendered(code, False, ev.get("error"), ev.get("stage"))
    r = Rendered(code, True, cps=ev["cps"], cycles=cycles, unknown_sounds=ev["unknownSounds"], invalid_events=ev.get("invalidEvents", []),
                 sym=symbolic(ev["haps"], ev["cps"], cycles),
                 n_layers=sum(1 for b in B.split(code) if b.kind == "layer" and not b.muted))
    if with_audio:
        au = engine.render(code, cycles=cycles, start=start, sample_rate=sample_rate)
        if not au.get("ok"):
            return Rendered(code, False, au.get("error"), au.get("stage") or "render")
        x, sr = A.decode_wav(au["wav"])
        r.audio = A.measure(x, sr)
        r.failed_events, r.render_failures = int(au.get("failedEvents", 0)), list(au.get("failures", []))
        r.emb, r.learned_emb = (embed(x, sr), True) if embed else (A.describe(x, sr), False)
        for name, fn in (critics or {}).items():
            r.critics[name] = float(fn(x, sr, prompt))
        for name, fn in (observers or {}).items():
            r.observed[name] = fn(x, sr, prompt)
    return r


@dataclass
class Limits:
    min_events_per_cycle: float = GATES["min_events_per_cycle"]
    max_events_per_cycle: float = GATES["max_events_per_cycle"]
    min_layers: int = int(GATES["min_layers"])
    max_layers: int = int(GATES["max_layers"])
    max_chars: int = int(GATES["max_chars"])
    max_silence_frac: float = GATES["max_silence_frac"]
    max_clip_frac: float = GATES["max_clip_frac"]
    min_rms_db: float = GATES["min_rms_db"]


@dataclass
class Score:
    total: float
    ok: bool
    terms: dict[str, float] = field(default_factory=dict)
    failed: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {"total": round(self.total, 4), "ok": self.ok, "terms": {k: round(v, 4) for k, v in self.terms.items()}, "failed": self.failed}


# Starting weights (docs/design.md). `align` only counts once a text-audio critic is plugged in;
# the weights are renormalised over the terms that are present.
WEIGHTS = {"align": 0.20, "health": 0.20, "transition": 0.20, "novelty": 0.15, "structure": 0.10, "quality": 0.10, "discipline": 0.05}
GATE_PENALTY = -1.0


def gates(c: Rendered, lim: Limits = Limits()) -> list[str]:
    if not c.ok:
        return [f"{c.stage or 'invalid'}: {c.error}"]
    failed = []
    if c.unknown_sounds:
        failed.append(f"unknown sounds: {', '.join(c.unknown_sounds[:4])}")
    if c.invalid_events:
        failed.append(f"invalid events: {'; '.join(c.invalid_events[:2])}")
    epc = c.sym.get("events_per_cycle", 0.0)
    if not lim.min_events_per_cycle <= epc <= lim.max_events_per_cycle:
        failed.append(f"events per cycle {epc:.1f} outside {lim.min_events_per_cycle:g}..{lim.max_events_per_cycle:g}")
    if not lim.min_layers <= c.n_layers <= lim.max_layers:
        failed.append(f"{c.n_layers} layers outside {lim.min_layers}..{lim.max_layers}")
    if len(c.code) > lim.max_chars:
        failed.append(f"code longer than {lim.max_chars} chars")
    if c.failed_events:
        failed.append(f"{c.failed_events} events could not be played: {(c.render_failures or ['?'])[0][:80]}")
    if c.audio:
        a = c.audio
        if a["silence_frac"] > lim.max_silence_frac or a["rms_db"] < lim.min_rms_db:
            failed.append(f"too quiet (rms {a['rms_db']:.0f} dB, silent {a['silence_frac']:.0%})")
        if a["clip_frac"] > lim.max_clip_frac:
            failed.append(f"clipping ({a['clip_frac']:.2%} of samples at full scale)")
    return failed


def edit_ratio(old: str, new: str) -> float:
    """Share of lines that differ, 0 (identical) .. 1 (rewritten)."""
    a, b = old.splitlines(), new.splitlines()
    return 1.0 - difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def score(cand: Rendered, prev: Rendered | None = None, history: list[np.ndarray] | None = None,
          target_energy: float | None = None, limits: Limits = Limits(),
          weights: dict[str, float] = WEIGHTS, key: str | None = None) -> Score:
    """`key` is the session key ("C:minor"). With it, notes are checked against that key and not
    against whichever key fits the candidate best, so an edit cannot wander into another key."""
    failed = gates(cand, limits)
    if failed:
        return Score(GATE_PENALTY, False, failed=failed)
    s, a = cand.sym, cand.audio
    terms: dict[str, float] = {}
    kind = "_learned" if cand.learned_emb else ""

    # health: the event stream sits in musical ranges
    parts = [
        band(s["events_per_second"], *BANDS["events_per_second"]),
        band(s["voices"], *BANDS["voices"]),
        band(s["polyphony_max"], *BANDS["polyphony_max"]),
        band(s["grid_fit"], *BANDS["grid_fit"]),
        band(s["onset_entropy"], *BANDS["onset_entropy"]),
    ]
    held = in_key(s.get("pc"), key) if s["pitched_ratio"] > 0 else None
    if held is not None:
        parts += [band(held, *BANDS["in_scale"]), 1.0 if s["bass"] else 0.5]
    elif s["pitched_ratio"] > 0 and s["key"] != "none":
        parts += [band(s["in_scale"], *BANDS["in_scale"]), 1.0 if s["bass"] else 0.5]
    terms["health"] = float(np.mean(parts))

    # quality: technical sanity of the mix, blended with learned aesthetics when available
    if a:
        tech = float(np.mean([
            band(a["rms_db"], *BANDS["rms_db"]),
            band(a["crest_db"], *BANDS["crest_db"]),
            band(max(a["sub"] + a["bass"], a["mid"], a["high"] + a["air"]), *BANDS["top_band_share"]),
            band(a["dc"], *BANDS["dc"]),
            band(a["clip_frac"], *BANDS["clip_frac"]),
        ]))
        learned = [v for k, v in cand.critics.items() if k != "align"]
        terms["quality"] = float(0.5 * tech + 0.5 * np.mean(learned)) if learned else tech
    if "align" in cand.critics:
        terms["align"] = float(np.clip(cand.critics["align"], 0.0, 1.0))

    if prev is not None and prev.ok:
        # transition: audible but not jarring, level-matched, tempo kept
        t = [1.0 if abs(cand.cps - prev.cps) < 1e-6 else 0.3]
        if a and prev.audio and cand.emb is not None and prev.emb is not None:
            t.append(band(A.cosine_distance(cand.emb, prev.emb), *BANDS["edit_distance" + kind]))
            t.append(band(abs(a["rms_db"] - prev.audio["rms_db"]), *BANDS["level_jump_db"]))
        terms["transition"] = float(np.mean(t))
        # discipline: a bounded patch, not a rewrite and not a no-op
        terms["discipline"] = band(edit_ratio(prev.code, cand.code), *BANDS["edit_ratio"])

    # novelty: not somewhere the session has just been
    if history and cand.emb is not None:
        nearest = min(A.cosine_distance(cand.emb, h) for h in history)
        terms["novelty"] = band(nearest, *BANDS["novelty" + kind])

    # structure: follow the conductor's energy arc
    if target_energy is not None:
        terms["structure"] = band(abs(cand.energy - target_energy), *BANDS["energy_gap"])

    wsum = sum(weights[k] for k in terms)
    total = sum(weights[k] * v for k, v in terms.items()) / wsum if wsum else 0.0
    return Score(float(total), True, terms)
