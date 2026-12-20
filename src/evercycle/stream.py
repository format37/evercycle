"""Astra edits the playing program directly: one edit, no rendering, no listening, no choice.

    python -m evercycle.stream --style techno                 # open http://127.0.0.1:8770/player.html
    python -m evercycle.stream --style techno --bars 8 --updates 0.5 --steps 20
    python -m evercycle.stream --seed-file examples/seeds/techno-1.js --dry-run

Time runs in ticks of `--bars` bars of the playing program. Every tick adds the Updates value
(the player's Updates control, else `--updates`) to a credit, as in `jam`; with 1 saved up the
writer is asked for one edit of the program that plays, the engine checks that it evaluates and
names only known sounds (no render), and it is pushed to the players at the next 4-bar line.
Updates 1 is an edit every tick, 0.5 every second tick, 0 none until it is raised. A rejected
edit goes back to the writer once with the reason; if that fails as well the music plays on.

Nothing hears what is played: this is the plain "a language model live-codes" baseline, without
the Astra loop's candidates and listener (evolve.py) or the reward (loop.py). The player's style,
instruction, energy, change and updates controls are read before every tick.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Callable

from . import judge as J
from .critics import beatless
from .engine import PROJECT_DIR, EngineClient, EngineProcess
from .evolve import EDITS_SCHEMA, PROGRAM_SCHEMA, REPAIR_SCHEMA, Direction, apply, guide, numbered, tidy

RUNS = PROJECT_DIR / "runs" / "stream"
MAX_CHARS = 3500
EDIT_USD = 0.016  # one edit call at low effort with the prefix cached (runs/judge/usage.jsonl, 21 Dec 2026)


def checked(engine: EngineClient, code: str) -> tuple[list[str], float | None]:
    """What is wrong with a program as the engine sees it, without rendering it, and its cycles a second."""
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
    return failed, ev.get("cps")


class Stream:
    def __init__(self, engine: EngineClient, writer: J.Judge, out: Path, direction: Direction, live: bool = True,
                 bars: int = 8, sounds: list[dict[str, Any]] | None = None, say: Callable[[str], None] = print,
                 sleep: Callable[[float], None] = time.sleep, key: str | None = None, bpm: float | None = None):
        self.engine, self.writer, self.out, self.base, self.live, self.bars, self.say, self.sleep = engine, writer, out, direction, live, bars, say, sleep
        self.key, self.bpm = key, bpm
        self.prefix = guide(sounds if sounds is not None else engine.sounds())
        self.code, self.cps, self.notes, self.credit, self.usd = "", 0.5, [], 0.0, 0.0
        self.last_failure: str | None = None
        out.mkdir(parents=True, exist_ok=True)
        self.log = (out / "steps.jsonl").open("a")

    def _write(self, kind: str, text: str, schema: dict[str, Any]) -> dict[str, Any]:
        res = self.writer.ask(kind, [J._text(text)], schema, instructions=None, prefix=self.prefix)
        self.usd += res["usage"]["usd"]
        return res["answer"]

    def direction(self) -> Direction:
        return self.base.updated(self.engine.controls()) if self.live else self.base

    def _record(self, **kw: Any) -> None:
        self.log.write(json.dumps({"t": time.time(), **kw, "usd": round(self.usd, 6)}, default=float) + "\n")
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
        for _ in range(2):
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
        lines = ["The program that plays now. Layers are numbered; [0] holds the tempo and shared values.", "", numbered(self.code), ""]
        if self.notes:
            lines.append("Edits made so far, oldest first: " + "; ".join(n.rstrip(".") for n in self.notes[-12:]) + ".")
        if self.last_failure:
            lines.append(f"The last edit was rejected by the engine and never played: {self.last_failure}")
        lines += ["", f"Direction. Style: {d.style_line()}. Key: {self.key or 'as it is'}; keep key and tempo unless the instruction says otherwise."]
        if d.energy is not None:
            lines.append(f"Energy asked for: {d.energy:.2f} (0 is sparse, quiet and dark, 1 dense, loud and bright).")
        if d.instruction:
            lines.append(f'Instruction from the person steering the set, above everything else: "{d.instruction}"')
        lines += [f"Size of the edit: {d.edit_size()}.", "",
                  "Write 1 edit of this program. It goes straight into the music at the next 4-bar line: nobody hears it first and there is "
                  "no other candidate, so it must sound right as written, keep the groove going and be heard as a change by someone who knows "
                  "the loop. Change what a part plays, how it sounds, or whether it plays at all; vary the kind of change from one edit to the "
                  "next. An edit gives the whole new text of each layer it touches; an empty text removes a layer."]
        return "\n".join(lines)

    def step(self, n: int, d: Direction) -> dict[str, Any]:
        edit = (self._write("edits", self._request(d), EDITS_SCHEMA)["edits"] or [{}])[0]
        note = str(edit.get("note", "")).strip()[:200]
        try:
            code = tidy(apply(self.code, edit.get("changes") or []))
            failed, cps = checked(self.engine, code)
        except (ValueError, KeyError, TypeError) as err:
            code, failed, cps = None, [f"edit: {err}"], None
        if failed and code is not None:
            self.say(f"  {n:3d}  rejected ({'; '.join(failed)[:120]}), asking for a repair")
            code = self._repaired(code, failed)
            failed, cps = checked(self.engine, code)
        rec = {"step": n, "note": note, "direction": asdict(d), "credit": round(self.credit, 3), "prev_code": self.code, "failed": failed}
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
        failed, cps = checked(self.engine, self.code)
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
                                 + f"  (updates {updates:.2f}, {self.usd:.3f} USD so far)")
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
    ap.add_argument("--from", dest="start", type=int, default=0, help="replay: start at this version (0 the opening)")
    ap.add_argument("--speed", type=float, default=1.0, help="replay: 2 plays it twice as fast")
    ap.add_argument("--no-live", action="store_true", help="do not read the player's controls")
    ap.add_argument("--effort", default="low", choices=list(J.OUTPUT_CAP), help="reasoning effort of the writer")
    ap.add_argument("--name", help="folder under runs/stream/ (the time when left out)")
    ap.add_argument("--budget", type=float, help="USD a day that calls may cost (EC_JUDGE_BUDGET_USD; no limit when neither is set)")
    ap.add_argument("--dry-run", action="store_true", help="say what a tick costs and make no call")
    ap.add_argument("--port", type=int, default=8770, help="engine port (started if not already running)")
    a = ap.parse_args(argv)

    ledger = J.Ledger(budget=a.budget)
    writer = J.Judge(effort=a.effort, ledger=ledger)
    given = {k: v for k, v in dict(style=a.style, mood=a.mood, instruction=a.instruction, energy=a.energy, change=a.change, updates=a.updates).items() if v is not None}
    # A resumed session keeps the direction it was last played with; what the command line names replaces it.
    was = (read_log(a.resume)[-1].get("direction") or {}) if a.resume else {}
    d = Direction(**{"style": "techno", "change": 0.5, "updates": 1.0, **{k: v for k, v in was.items() if k in Direction.__dataclass_fields__}, **given})
    d.updates = min(max(d.updates if d.updates is not None else 1.0, 0.0), 1.0)
    with EngineProcess(port=a.port, pages=2, timeout_s=120) as engine:
        if a.replay:
            print(f"open http://127.0.0.1:{a.port}/player.html and press Start audio; Ctrl-C stops")
            try:
                replay(engine, a.replay, a.start, a.speed, a.bars if "--bars" in (argv or sys.argv) else None)
                print("the last version plays on; Ctrl-C stops")
                while True:
                    time.sleep(3600)
            except KeyboardInterrupt:
                return 0
        if a.dry_run:
            bpm = a.bpm or 130.0
            tick = a.bars * 4 * 60 / bpm
            print(f"a tick is {a.bars} bars, {tick:.0f} s at {bpm:g} bpm; one edit call costs about 0.015 USD and takes 4-6 s at low effort "
                  f"(a repair one more call). At updates {d.updates:g}: about {EDIT_USD * (d.updates or 0) * 3600 / tick:.2f} USD an hour, "
                  f"plus about 0.02 for the opening. {ledger.standing()}")
            return 0
        out = a.resume or RUNS / (a.name or time.strftime("%Y%m%d-%H%M%S"))
        print(f"open http://127.0.0.1:{a.port}/player.html, press Start audio and use the controls; Ctrl-C stops. Log: {out}")
        if a.resume and not a.no_live:  # the player's sliders show the direction the session goes on with
            engine.control(**{k: v for k, v in asdict(d).items() if k in ("style", "instruction", "energy", "change", "updates")})
        s = Stream(engine, writer, out, d, live=not a.no_live, bars=a.bars, key=a.key, bpm=a.bpm)
        try:
            s.run(Path(a.seed_file).read_text() if a.seed_file else None, a.steps, resume=a.resume is not None)
        finally:
            print(f"{len(s.notes)} edits, {s.usd:.2f} USD; {ledger.standing()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
