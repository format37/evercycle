"""A language model edits the playing program directly: one edit, no rendering, no listening, no choice.

    python -m evercycle.stream --style techno                 # open http://127.0.0.1:8770/player.html
    python -m evercycle.stream --style techno --bars 8 --updates 0.5 --steps 20
    python -m evercycle.stream --seed-file examples/seeds/techno-1.js --dry-run
    python -m evercycle.stream --writer ollama:orcarouter/Qwen4-35B-A3B-abliterated --style techno

The writer is Astra (paid) unless `--writer ollama:MODEL` names a model that Ollama serves on this
machine (free, evercycle.ollama); `--effort` is how much either thinks before it answers.

Time runs in ticks of `--bars` bars of the playing program. Every tick adds the Updates value
(the player's Updates control, else `--updates`) to a credit, as in `jam`; with 1 saved up the
writer is asked for one edit of the program that plays, the engine checks that it evaluates and
names only known sounds (no render), and it is pushed to the players at the next 4-bar line.
Updates 1 is an edit every tick, 0.5 every second tick, 0 none until it is raised. A rejected
edit goes back to the writer once with the reason; if that fails as well the music plays on.

A program holds 6 layers and 3,500 characters, as the writer's guide says. Every request says how
full the program is, because a writer adds more readily than it removes and a long session sits
at the limit. An edit that leaves more than 4,000 characters (the size gate of the other loops) or
adds a layer to a program that has six is written again as an edit, with the reason. It is not
sent to the repair: that returns the whole program, and a model told to make a program shorter
rewrites or drops layers that the edit never named, under a note that no longer says what changed.
A program that fires more than 256 events a cycle (the reward's gate) goes to the repair: nothing
is rendered before it plays, and one careless call multiplies a pattern past what a browser can
play (`grow("1:8")` made 84 events 504).
A call that takes longer than a tick makes that tick longer: the next one starts when it is done.

`--cards N` puts N function cards of the documentation into every request, drawn from those the
guide does not name (docs/kickoff-finetune.md): a writer uses what it is shown and hardly
anything else. Which were shown is logged with the step (`cards`), and `probe used` counts the taken.

Nothing hears what is played: this is the plain "a language model live-codes" baseline, without
the Astra loop's candidates and listener (evolve.py) or the reward (loop.py). The player's style,
instruction, energy, change and updates controls are read before every tick.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Callable

from . import judge as J
from . import reward as R
from .critics import beatless
from .engine import PROJECT_DIR, EngineClient, EngineProcess
from .evolve import EDITS_SCHEMA, GUIDE, PROGRAM_SCHEMA, REPAIR_SCHEMA, Direction, apply, guide, numbered, parts, tidy
from .llamacpp import LlamaCpp
from .ollama import Ollama, tokens
from .probe import _WORD, Card, bare, cards, judged, plays, uses

RUNS = PROJECT_DIR / "runs" / "stream"
MAX_CHARS = int(R.GATES["max_chars"])  # 4,000: a longer program is not played (it was 3,500 until 21 Dec 2026)
MAX_EVENTS = R.GATES["max_events_per_cycle"]  # 256: with more the player stutters or stops, and only a render would show it
MAX_CHAIN, LONG_CHAIN = 29, 20  # calls chained in one layer: about where the engine's guard refuses it, and from where the writer is warned
GOAL_CHARS, MAX_LAYERS = 3500, 6  # what the writer's guide asks for (evolve.GUIDE): the room a request speaks of
EDIT_USD = 0.016  # one edit call at low effort with the prefix cached (runs/judge/usage.jsonl, 21 Dec 2026)
NOT_DRAWN = {"cpm", "silence", "useRNG", "setDefaultJoin", "setGainCurve", "setMaxPolyphony"}  # the tempo, nothing at all, and switches for the whole program


class Deck:
    """The function cards a writer is not shown by its guide, drawn a few at a time: none comes
    again before all have been seen, and none whose function the program already uses. An example
    is shown only if it plays in the engine that will play the edit."""

    def __init__(self, engine: EngineClient, n: int, lib: dict[str, Card] | None = None, rng: random.Random | None = None):
        self.engine, self.n, self.rng, self.pile = engine, n, rng or random.Random(), []
        self.pool = [c for c in (lib if lib is not None else cards()).values() if c.eligible and c.name not in NOT_DRAWN
                     and not any(re.search(_WORD % re.escape(name), GUIDE) for name in c.names)]

    def draw(self, code: str) -> list[tuple[Card, str]]:
        out: list[tuple[Card, str]] = []
        for _ in range(len(self.pool)):
            if len(out) == self.n:
                break
            if not self.pile:
                self.pile = self.rng.sample(self.pool, len(self.pool))
            c = self.pile.pop()
            if uses(code, c.names) or any(c is d for d, _ in out):
                continue
            example = next((e for e in c.examples if plays(judged(self.engine, e))), None)
            if example:
                out.append((c, example))
        return out


def shown_text(shown: list[tuple[Card, str]]) -> str:
    """The drawn cards as the request gives them."""
    lines = ["Functions from the documentation that the guide leaves out. Build this edit on one of them if it can serve the music, "
             "called the way its example calls it; if none fits, write the edit without them."]
    for c, example in shown:
        also = f" (also {', '.join(c.synonyms)})" if c.synonyms else ""
        params = " Parameters: " + "; ".join(c.params.splitlines()).replace("- ", "") + "." if c.params else ""
        lines.append(f"- {c.name}{also}: {c.desc[:400].rstrip('.')}.{params[:300]} Example: {' '.join(example.split())}")
    return "\n".join(lines)


def checked(engine: EngineClient, code: str, dense: bool = False) -> tuple[list[str], float | None]:
    """What is wrong with a program as the engine sees it, without rendering it, and its cycles a
    second. `dense` lets a program pass that fires more events than MAX_EVENTS a cycle."""
    if len(code) > MAX_CHARS:
        return [f"the program is {len(code)} characters, more than {MAX_CHARS}"], None
    ev = engine.events(code, cycles=4)
    if not ev.get("ok"):
        return [f"{ev.get('stage') or 'eval'}: {ev.get('error')}"], None
    failed = []
    if ev.get("unknownSounds"):
        failed.append("unknown sounds: " + ", ".join(ev["unknownSounds"][:8]))
    if ev.get("invalidEvents"):
        failed.append(f"{len(ev['invalidEvents'])} invalid events, e.g. {json.dumps(ev['invalidEvents'][0])[:120]}")
    if not ev.get("haps"):
        failed.append("the program plays nothing")
    if (per := len(ev.get("haps") or []) / 4) > MAX_EVENTS and not dense:
        failed.append(f"it fires {per:.0f} events a cycle, more than {MAX_EVENTS:g}, and the player cannot keep up: "
                      "a function multiplies a pattern; take it out or give it far fewer repeats")
    return failed, ev.get("cps")


def chain(layer: str) -> int:
    """How many calls a layer chains one after another; those inside the brackets of a call do not count."""
    n = depth = 0
    for m in re.finditer(r"([A-Za-z_$][\w$]*\s*)?(\()|\)", bare(layer)):
        if m[2]:
            n += depth == 0 and bool(m[1])
            depth += 1
        else:
            depth -= 1
    return n


def room(code: str) -> str:
    """What the writer is told about the size of the program, so that an edit does not run into its limits."""
    chars, n = len(code), len(parts(code)[1])
    said = f"It is {chars} characters in {n} layers; a program holds at most {GOAL_CHARS} characters and {MAX_LAYERS} layers."
    if chars > GOAL_CHARS or n > MAX_LAYERS:
        return said + " That is too much: this edit removes a layer or makes the program shorter."
    if n == MAX_LAYERS:
        said += " It has every layer it may have: an edit that adds one removes another in the same edit."
    if chars > GOAL_CHARS - 300:
        said += " It is nearly full: what this edit adds in characters it takes away elsewhere."
    for i, layer in enumerate(parts(code)[1], 1):
        if (calls := chain(layer)) >= LONG_CHAIN:
            said += f" Layer {i} chains {calls} calls and may have at most {MAX_CHAIN}: do not add to it, replace or remove calls in it, or edit another layer."
    return said


def too_large(code: str, before: str) -> list[str]:
    """Why an edit leaves the program too large: longer than MAX_CHARS, or with more layers than
    MAX_LAYERS and than it had `before` (a session that already has seven may keep seven)."""
    n, most = len(parts(code)[1]), max(MAX_LAYERS, len(parts(before)[1]))
    return ([f"the program would be {len(code)} characters, more than {MAX_CHARS}"] if len(code) > MAX_CHARS else []) \
        + ([f"the program would have {n} layers, more than {most}"] if n > most else [])


class Stream:
    def __init__(self, engine: EngineClient, writer: J.Judge | Ollama, out: Path, direction: Direction, live: bool = True,
                 bars: int = 8, sounds: list[dict[str, Any]] | None = None, say: Callable[[str], None] = print,
                 sleep: Callable[[float], None] = time.sleep, key: str | None = None, bpm: float | None = None, deck: Deck | None = None):
        self.engine, self.writer, self.out, self.base, self.live, self.bars, self.say, self.sleep = engine, writer, out, direction, live, bars, say, sleep
        self.key, self.bpm = key, bpm
        self.prefix = guide(sounds if sounds is not None else engine.sounds())
        self.code, self.cps, self.notes, self.credit, self.usd = "", 0.5, [], 0.0, 0.0
        self.who = getattr(writer, "spec", "astra")  # logged with every step; --resume goes on with the same writer
        self.took = 0.0  # seconds the writer took for the step at hand
        # How often a rejected opening and a rejected edit go back to the writer: a local writer's repairs cost seconds only.
        self.repairs = (6, 2) if getattr(writer, "free", False) else (2, 1)
        self.last_failure: str | None = None
        self.deck, self.shown = deck, []  # the cards of the step at hand
        out.mkdir(parents=True, exist_ok=True)
        self.log = (out / "steps.jsonl").open("a")

    def _write(self, kind: str, text: str, schema: dict[str, Any]) -> dict[str, Any]:
        res = self.writer.ask(kind, [J._text(text)], schema, instructions=None, prefix=self.prefix)
        self.usd += res["usage"]["usd"]
        self.took += res["usage"].get("seconds", 0.0)
        return res["answer"]

    def direction(self) -> Direction:
        return self.base.updated(self.engine.controls()) if self.live else self.base

    def _record(self, **kw: Any) -> None:
        self.log.write(json.dumps({"t": time.time(), **kw, "writer": self.who, "seconds": round(self.took, 1), "usd": round(self.usd, 6)}, default=float) + "\n")
        self.log.flush()

    def _repaired(self, code: str, failed: list[str]) -> str:
        fixed = self._write("repair", "The engine rejected this program:\n" + "\n".join(f"- {f}" for f in failed)
                            + "\nReturn the whole program corrected, changing as little as possible.\n\n" + code, REPAIR_SCHEMA)
        return tidy(fixed["code"])

    def open(self, code: str | None = None) -> None:
        d, note = self.direction(), "seed program"
        if code is None:
            ask = (f"Write the opening program of a set.\nStyle: {d.style_line()}.\n"
                   + (f"Key: {self.key}.\n" if self.key else "") + (f"Tempo: {self.bpm:g} bpm.\n" if self.bpm else "")
                   + (f"Energy: about {d.energy:.1f} on a scale from 0 (sparse, quiet) to 1 (dense, loud, bright).\n" if d.energy is not None else "")
                   + (f'Asked for by the listener: "{d.instruction}"\n' if d.instruction else "")
                   + "Start the way a set starts: 3 or 4 layers that stand by themselves, "
                   + ("a pad or drone, a low foundation and one sparse musical idea" if beatless(d.style) else "drums, a bass and one musical idea")
                   + ". Later edits build on it, so leave room.")
            answer = self._write("program", ask, PROGRAM_SCHEMA)
            code, note = answer["code"], answer["note"]
            if not self.key and re.fullmatch(r"[A-G][#b]?:[a-z]+", answer.get("key", "")):
                self.key = answer["key"]
        code = tidy(code)
        failed, cps = checked(self.engine, code)
        for _ in range(self.repairs[0]):
            if not failed:
                break
            self.say(f"   opening rejected: {'; '.join(failed)[:150]}")
            code = self._repaired(code, failed)
            failed, cps = checked(self.engine, code)
        if failed:
            raise ValueError(f"no playable opening: {'; '.join(failed)}")
        self.code, self.cps = code, cps or self.cps
        self.engine.push(code, quantize=0, note=note)
        (self.out / "state-00.js").write_text(code)
        self._record(step=0, accepted=True, note=note, code=code, key=self.key, direction=asdict(d))
        self.say(f"   0  opening: {note}")

    def _request(self, d: Direction) -> str:
        lines = ["The program that plays now. Layers are numbered; [0] holds the tempo and shared values.", "", numbered(self.code), "", room(self.code)]
        if self.notes:
            lines.append("Edits made so far, oldest first: " + "; ".join(n.rstrip(".") for n in self.notes[-12:]) + ".")
        if self.last_failure:
            lines.append(f"The last edit was rejected by the engine and never played: {self.last_failure}")
        lines += ["", f"Direction. Style: {d.style_line()}. Key: {self.key or 'as it is'}; keep key and tempo unless the instruction says otherwise."]
        if d.energy is not None:
            lines.append(f"Energy asked for: {d.energy:.2f} (0 is sparse, quiet and dark, 1 dense, loud and bright).")
        if d.instruction:
            lines.append(f'Instruction from the person steering the set, above everything else: "{d.instruction}"')
        lines += [f"Size of the edit: {d.edit_size()}.", ""] + ([shown_text(self.shown), ""] if self.shown else []) + [
                  "Write 1 edit of this program. It goes straight into the music at the next 4-bar line: nobody hears it first and there is "
                  "no other candidate, so it must sound right as written, keep the groove going and be heard as a change by someone who knows "
                  "the loop. Change what a part plays, how it sounds, or whether it plays at all; vary the kind of change from one edit to the "
                  "next. An edit gives the whole new text of each layer it touches; an empty text removes a layer."]
        return "\n".join(lines)

    def step(self, n: int, d: Direction) -> dict[str, Any]:
        self.took = 0.0
        self.shown = self.deck.draw(self.code) if self.deck else []
        ask, cps = self._request(d), None
        sent_back: list[str] = []  # what was wrong each time the edit went back to the writer: a repaired edit is accepted, and would leave no trace
        for left in range(self.repairs[1], -1, -1):
            edit = (self._write("edits", ask, EDITS_SCHEMA)["edits"] or [{}])[0]
            note = str(edit.get("note", "")).strip()[:200]
            try:
                code = tidy(apply(self.code, edit.get("changes") or []))
            except (ValueError, KeyError, TypeError) as err:
                code, failed = None, [f"edit: {err}"]
                break
            failed = too_large(code, self.code)
            if not failed or not left:
                break
            sent_back.append("; ".join(failed)[:300])
            self.say(f"  {n:3d}  too large ({'; '.join(failed)}), asking for the edit again")  # not for a repair: see the top of this file
            ask = self._request(d) + (f'\n\nYou just wrote the edit "{note}" and it was not played: {"; ".join(failed)}. Write it again so that the '
                                      "program fits: make the same change in fewer characters, or remove in the same edit a layer that has played long enough.")
        if code is not None and not failed:
            failed, cps = checked(self.engine, code)
            for _ in range(self.repairs[1]):
                if not failed or len(code) > MAX_CHARS:
                    break
                sent_back.append("; ".join(failed)[:300])
                self.say(f"  {n:3d}  rejected ({'; '.join(failed)[:120]}), asking for a repair")
                code = self._repaired(code, failed)
                failed, cps = checked(self.engine, code)
            failed = failed or too_large(code, self.code)
        rec = {"step": n, "note": note, "direction": asdict(d), "credit": round(self.credit, 3), "prev_code": self.code, "failed": failed, "sent_back": sent_back,
               **({"cards": [c.name for c, _ in self.shown]} if self.deck else {})}
        if failed or code is None or code == self.code:
            self.last_failure = f"{note}: {'; '.join(failed) or 'no change'}"[:300]
            self._record(**rec, accepted=False, code=self.code)
            return {**rec, "accepted": False}
        self.code, self.cps, self.last_failure = code, cps or self.cps, None
        self.notes.append(note)
        self.engine.push(code, quantize=4, note=note)
        (self.out / f"state-{len(self.notes):02d}.js").write_text(code)
        self._record(**rec, accepted=True, code=code)
        return {**rec, "accepted": True}

    def resume(self) -> int:
        """The session logged in `out` picks up where it stopped: its last version plays at once,
        the writer is told the edits made so far, and the log and the state files go on."""
        recs = read_log(self.out)
        kept = [r for r in recs if r.get("accepted")]
        if not kept:
            raise ValueError(f"nothing to resume in {self.out}")
        self.code = kept[-1]["code"]
        self.notes = [r["note"] for r in kept if r.get("step")]
        self.key = self.key or next((r["key"] for r in recs if r.get("key")), None)
        failed, cps = checked(self.engine, self.code, dense=True)  # a session logged before the limit goes on
        if failed:
            raise ValueError(f"the last version does not play: {'; '.join(failed)}")
        self.cps = cps or self.cps
        self.engine.push(self.code, quantize=0, note="resumed")
        self.say(f"   resumed after {len(self.notes)} edits: {self.notes[-1] if self.notes else 'the opening'}")
        return max(r.get("step", 0) for r in recs)

    def run(self, code: str | None = None, steps: int | None = None, resume: bool = False) -> None:
        n, misses = (self.resume(), 0) if resume else (0, 0)
        if not resume:
            self.open(code)
        last = n + steps if steps is not None else None
        try:
            while last is None or n < last:
                started = time.monotonic()
                n += 1
                d = self.direction()
                updates = 1.0 if d.updates is None else d.updates
                self.credit = min(self.credit + updates, 1.0 + updates)
                if self.credit >= 1.0 - 1e-9:
                    try:
                        rec = self.step(n, d)
                        misses = 0
                    except J.JudgeError as err:
                        misses += 1
                        self.say(f"  {n:3d}  call failed: {err}")
                        if misses >= 3 or self.writer.halted:
                            raise
                    else:
                        if rec["accepted"]:
                            self.credit = max(0.0, self.credit - 1.0)
                        self.say(f"  {n:3d}  " + (f"edit: {rec['note']}" if rec["accepted"] else f"no edit: {'; '.join(rec['failed'])[:120] or 'no change'}")
                                 + f"  (updates {updates:.2f}, {self.took:.0f} s" + ("" if self.who != "astra" else f", {self.usd:.3f} USD so far") + ")")
                else:
                    self.say(f"  {n:3d}  waiting (updates {updates:.2f})")
                period = self.bars / max(self.cps, 1e-3)
                self.sleep(max(0.0, period - (time.monotonic() - started)))
        except KeyboardInterrupt:
            self.say("stopped")
        finally:
            (self.out / "final.js").write_text(self.code)
            self.log.close()


def read_log(path: Path) -> list[dict[str, Any]]:
    """The records of a session: a run folder or its steps.jsonl."""
    f = path / "steps.jsonl" if path.is_dir() else path
    return [json.loads(line) for line in f.read_text().splitlines() if line.strip()]


def written_by(log: list[dict[str, Any]], named: str | None = None) -> str:
    """Who writes: the writer named on the command line, else the one the logged session had, else
    Astra. A session written on this machine does not go on with paid calls because --writer was left out."""
    return named or next((r["writer"] for r in reversed(log) if r.get("writer")), "astra")


def branch(path: Path, version: int) -> Path:
    """A new session folder that holds a logged session up to `version` (0 the opening), to go on
    from there with --resume; the session itself is left as it is."""
    src = path if path.is_dir() else path.parent
    recs, kept, cut = read_log(src), 0, None
    for i, r in enumerate(recs):
        if r.get("accepted"):
            if kept == version:
                cut = i
                break
            kept += 1
    if cut is None:
        raise ValueError(f"{src} has versions 0 to {kept - 1}, not {version}")
    out = RUNS / f"{src.name}-from{version}"
    if out.exists():
        out = RUNS / f"{src.name}-from{version}-{time.strftime('%H%M%S')}"
    out.mkdir(parents=True)
    (out / "steps.jsonl").write_text("".join(json.dumps(r, default=float) + "\n" for r in recs[: cut + 1]))
    for n in range(version + 1):
        f = src / f"state-{n:02d}.js"
        if f.exists():
            (out / f.name).write_text(f.read_text())
    return out


def replay(engine: EngineClient, path: Path, start: int = 0, speed: float = 1.0, bars: int | None = None,
           say: Callable[[str], None] = print, sleep: Callable[[float], None] = time.sleep) -> None:
    """Play a logged session again as it was played: every kept version, in order, at the times
    it came in (`speed` 2 twice as fast), or one every `bars` bars. No call is made."""
    kept = [r for r in read_log(path) if r.get("accepted")]
    if not kept:
        raise ValueError(f"no version in {path}")
    kept = kept[start:]
    cps = checked(engine, kept[0]["code"])[1] or 0.5
    for i, r in enumerate(kept):
        if i:
            wait = bars / cps if bars else (r["t"] - kept[i - 1]["t"]) / max(speed, 1e-3)
            sleep(max(0.0, wait))
        engine.push(r["code"], quantize=0 if i == 0 else 4, note=r.get("note"))
        say(f"  {start + i:3d}/{start + len(kept) - 1}  {r.get('note') or ''}")
        cps = checked(engine, r["code"])[1] or cps


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.stream", description=__doc__.split("\n\n")[0])
    ap.add_argument("--style", help="techno when left out (with --resume: the session's)")
    ap.add_argument("--mood")
    ap.add_argument("--key", help="e.g. C:minor (the writer chooses when left out)")
    ap.add_argument("--bpm", type=float)
    ap.add_argument("--instruction")
    ap.add_argument("--energy", type=float)
    ap.add_argument("--change", type=float, help="how large one edit is: 0 one number, 0.5 one layer, 1 half of the layers")
    ap.add_argument("--updates", type=float, help="1 when left out: the share of ticks that end in an edit, 0 to 1 (the player's Updates control overrides it once touched)")
    ap.add_argument("--bars", type=int, default=8, help="bars in a tick")
    ap.add_argument("--steps", type=int, help="ticks to run (until Ctrl-C when left out)")
    ap.add_argument("--seed-file", help="start from this program instead of asking for one")
    ap.add_argument("--resume", type=Path, help="go on with a logged session (its folder under runs/stream/): its last version, its edits so far, its log")
    ap.add_argument("--replay", type=Path, help="play a logged session again (its folder or steps.jsonl), as it was played; no call is made")
    ap.add_argument("--from", dest="start", type=int, help="replay: start at this version (0 the opening); resume: go on from this "
                    "version in a new folder (runs/stream/<session>-fromN), leaving the session as it is")
    ap.add_argument("--speed", type=float, default=1.0, help="replay: 2 plays it twice as fast")
    ap.add_argument("--no-live", action="store_true", help="do not read the player's controls")
    ap.add_argument("--writer", help="astra (paid; the default), ollama:MODEL, a model served by Ollama on this machine (free), or llamacpp[:URL], "
                    "the llama-server of `python -m evercycle.llamacpp serve` (free; a GGUF with a LoRA adapter on it); "
                    "with --resume: the session's writer unless one is named")
    ap.add_argument("--effort", default="low", choices=["none", *J.OUTPUT_CAP], help="how much the writer thinks before it answers (none: a local writer only)")
    ap.add_argument("--ctx", type=int, help="context of a local writer in tokens (Ollama's num_ctx). 16384 when left out, which holds a request "
                    "(about 5,000) and its answer; 32768 from --effort high, which may think for longer than that")
    ap.add_argument("--cards", type=int, default=0, help="function cards of the documentation drawn into every request, from those the guide does not name (0: none)")
    ap.add_argument("--name", help="folder under runs/stream/ (the time when left out)")
    ap.add_argument("--budget", type=float, help="USD a day that calls may cost (EC_JUDGE_BUDGET_USD; no limit when neither is set)")
    ap.add_argument("--dry-run", action="store_true", help="say what a tick costs and make no call")
    ap.add_argument("--port", type=int, default=8770, help="engine port (started if not already running)")
    a = ap.parse_args(argv)

    given = {k: v for k, v in dict(style=a.style, mood=a.mood, instruction=a.instruction, energy=a.energy, change=a.change, updates=a.updates).items() if v is not None}
    # A resumed session keeps the direction it was last played with; what the command line names replaces it.
    if a.resume and a.start is not None and not a.dry_run:  # 0 is the opening, not "left out"
        a.resume = branch(a.resume, a.start)
        print(f"version {a.start} and the edits before it copied to {a.resume}")
    log = read_log(a.resume) if a.resume else []
    was = (log[-1].get("direction") or {}) if log else {}
    who = written_by(log, a.writer)
    kind, _, model = who.partition(":")
    if who != "astra" and kind != "llamacpp" and (kind != "ollama" or not model):
        ap.error(f"--writer is astra, ollama:MODEL or llamacpp[:URL], not {who}")
    if who == "astra" and a.effort == "none":
        ap.error("--effort none is for a local writer; Astra's least is low")
    ledger = J.Ledger(budget=a.budget)
    writer = J.Judge(effort=a.effort, ledger=ledger) if who == "astra" else LlamaCpp(model or None, effort=a.effort) if kind == "llamacpp" else Ollama(model, effort=a.effort, ctx=a.ctx)
    if getattr(writer, "free", False) and not a.replay:
        try:
            writer.about()  # before the engine starts: is the server there, and does it have the model
        except J.JudgeError as err:
            ap.error(str(err))
    d = Direction(**{"style": "techno", "change": 0.5, "updates": 1.0, **{k: v for k, v in was.items() if k in Direction.__dataclass_fields__}, **given})
    d.updates = min(max(d.updates if d.updates is not None else 1.0, 0.0), 1.0)
    with EngineProcess(port=a.port, pages=2, timeout_s=120) as engine:
        if a.replay:
            print(f"open http://127.0.0.1:{a.port}/player.html and press Start audio; Ctrl-C stops")
            try:
                replay(engine, a.replay, a.start or 0, a.speed, a.bars if "--bars" in (argv or sys.argv) else None)
                print("the last version plays on; Ctrl-C stops")
                while True:
                    time.sleep(3600)
            except KeyboardInterrupt:
                return 0
        if a.dry_run:
            bpm = a.bpm or 130.0
            tick = a.bars * 4 * 60 / bpm
            if isinstance(writer, LlamaCpp):
                print(f"a tick is {a.bars} bars, {tick:.0f} s at {bpm:g} bpm; {who} writes on this machine at no cost, thinking {'off' if a.effort == 'none' else 'as the model does'}.")
            elif isinstance(writer, Ollama):
                think, ask = writer.think(), tokens(guide(engine.sounds())) + tokens("x" * MAX_CHARS) + 700
                print(f"a tick is {a.bars} bars, {tick:.0f} s at {bpm:g} bpm; {who} writes on this machine at no cost. "
                      f"Thinking: {'the model has none' if think is None else think or 'off'}. A request is about {ask} tokens and the answer at most "
                      f"{writer.max_output_tokens}, in a context of {writer.ctx}. The first call loads the model, which takes 10 to 30 s.")
                return 0
            print(f"a tick is {a.bars} bars, {tick:.0f} s at {bpm:g} bpm; one edit call costs about 0.015 USD and takes 4-6 s at low effort "
                  f"(a repair one more call). At updates {d.updates:g}: about {EDIT_USD * (d.updates or 0) * 3600 / tick:.2f} USD an hour, "
                  f"plus about 0.02 for the opening. {ledger.standing()}")
            return 0
        out = a.resume or RUNS / (a.name or time.strftime("%Y%m%d-%H%M%S"))
        print(f"open http://127.0.0.1:{a.port}/player.html, press Start audio and use the controls; Ctrl-C stops. Log: {out}")
        print(f"writer: {who}, effort {a.effort} ({'this machine, no cost' if getattr(writer, 'free', False) else 'paid'})")
        if a.resume and not a.no_live:  # the player's sliders show the direction the session goes on with
            engine.control(**{k: v for k, v in asdict(d).items() if k in ("style", "instruction", "energy", "change", "updates")})
        s = Stream(engine, writer, out, d, live=not a.no_live, bars=a.bars, key=a.key, bpm=a.bpm,
                   deck=Deck(engine, a.cards) if a.cards > 0 else None)
        try:
            s.run(Path(a.seed_file).read_text() if a.seed_file else None, a.steps, resume=a.resume is not None)
        finally:
            print(f"{len(s.notes)} edits, " + (f"written by {who} at no cost" if getattr(writer, "free", False) else f"{s.usd:.2f} USD; {ledger.standing()}"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
