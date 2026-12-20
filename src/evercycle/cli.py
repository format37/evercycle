"""Command line: evercycle check|score|split|jam|corpus|bench|reel"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

from . import blocks as B
from . import reward as R
from .engine import PROJECT_DIR, EngineProcess
from .loop import Config, Session, seed_for
from .propose import RuleProposer


def _read(path: str) -> str:
    return sys.stdin.read() if path == "-" else Path(path).read_text()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle")
    ap.add_argument("--port", type=int, default=8765, help="engine port (started if not already running)")
    ap.add_argument("--pages", type=int, default=2, help="engine worker pages when this command starts the engine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="guard + evaluate a program")
    c.add_argument("file")
    s = sub.add_parser("score", help="measure a program and print gates and reward terms")
    s.add_argument("file")
    s.add_argument("--prev", help="previous version, to score the transition")
    s.add_argument("--cycles", type=int, default=4)
    sp = sub.add_parser("split", help="show how a program splits into editable blocks")
    sp.add_argument("file")
    j = sub.add_parser("jam", help="run the endless loop: an editor keeps rewriting the playing program")
    j.add_argument("--seed-file", help="starting program (default: a small techno seed)")
    j.add_argument("--steps", type=int)
    j.add_argument("--minutes", type=float)
    j.add_argument("--fast", action="store_true", help="do not wait for musical time or push to players (rollout mode)")
    j.add_argument("--candidates", type=int, default=6)
    j.add_argument("--render-top", type=int, default=3, help="how many candidates are rendered and heard per step")
    j.add_argument("--seed", type=int)
    j.add_argument("--name", help="run directory name under runs/")
    j.add_argument("--editor", default="rule", help="rule, or a model: dcoder:models/dcoder-sft, dreamon, ... (evercycle.models)")
    j.add_argument("--editor-args", help="JSON keyword arguments for the model adapter")
    j.add_argument("--style", help="techno, electro, 'drum and bass', kraftwerk, 'hard industrial techno', ambient, lo-fi, synthwave (picks a seed in that style), or any text")
    j.add_argument("--key", help="session key, e.g. C:minor (default: estimated from the seed)")
    j.add_argument("--critics", action="store_true", help="score candidates with the learned critics as well (needs the GPU extras)")
    j.add_argument("--change", type=float, help="how deep a step goes: 0 one number .. 0.5 one layer .. 1 half of the layers (default: the first controller's sizes)")
    j.add_argument("--focus", type=float, help="where a step lands: 1 stays on the layer edited last, 0 moves to the one longest without an edit (default: at random)")
    j.add_argument("--temperature", type=float, help="sampling temperature of the model editor (default: the adapter's own, 0.7; valid fills hold from 0.3 to 1.1)")
    j.add_argument("--select", default="reward", choices=["reward", "enjoyment"],
                   help="what chooses among the heard candidates: the reward, or Audiobox enjoyment (needs --critics; a step is kept only when enjoyment does not fall)")
    j.add_argument("--updates", type=float, help="how often a step ends in a change, as the least share of steps that do: 1 every step, 0.25 at least every fourth, "
                                                 "0 only when a candidate is not worse than what plays (default: 0.25 with the reward, 0 with enjoyment)")
    j.add_argument("--live", action="store_true", help="read style, energy, change, focus, updates and temperature from the player's controls before every step")
    j.add_argument("--cycles-per-step", type=int, default=8, help="musical time between edits")
    co = sub.add_parser("corpus", help="check, normalise and tag a directory of programs (data/corpus/programs.jsonl)")
    co.add_argument("--src", default=str(PROJECT_DIR / "data/strudel-synth/answers"))
    co.add_argument("--out", default=str(PROJECT_DIR / "data/corpus/programs.jsonl"))
    co.add_argument("--limit", type=int)
    be = sub.add_parser("bench", help="build the held-out infill benchmark (data/bench/infill.jsonl)")
    be.add_argument("--corpus", default=str(PROJECT_DIR / "data/corpus/programs.jsonl"))
    be.add_argument("--out", default=str(PROJECT_DIR / "data/bench/infill.jsonl"))
    be.add_argument("-n", type=int, default=300)
    rl = sub.add_parser("reel", help="render a few states of a logged session one after another into one WAV")
    rl.add_argument("run", help="run directory holding steps.jsonl")
    rl.add_argument("--states", type=int, default=10)
    rl.add_argument("--cycles", type=int, default=8)
    args = ap.parse_args(argv)

    if args.cmd == "split":
        for i, b in enumerate(B.split(_read(args.file))):
            print(f"--- {i} {b.kind} label={b.label} comment={b.comment!r}\n{b.text}", end="")
        return 0

    with EngineProcess(port=args.port, pages=args.pages) as engine:
        if args.cmd == "bench":
            from . import data as D

            seen = {"tried": 0, "failed": {}}

            def accept(ex: dict) -> bool:
                """The program as written must pass every gate, and losing the layer must be audible."""
                seen["tried"] += 1
                full = R.measure(engine, ex["code"])
                failed = R.gates(full)
                part = engine.events(ex["ablated"])
                if not failed and not part.get("ok"):
                    failed = ["the program without the layer does not evaluate"]
                if not failed and D.same_events(engine.events(ex["code"]), part):
                    failed = ["removing the layer changes nothing"]
                if failed:
                    key = failed[0].split(":")[0].split("(")[0].strip()[:40]
                    seen["failed"][key] = seen["failed"].get(key, 0) + 1
                else:
                    ex["tags"]["energy"] = round(full.energy, 2)
                return not failed

            items = D.build_bench(D.read_jsonl(Path(args.corpus)), n=args.n, accept=accept)
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text("".join(json.dumps(x) + "\n" for x in items))
            print(f"{len(items)} items -> {args.out}; examined {seen['tried']}, rejected: {seen['failed']}")
            return 0

        if args.cmd == "corpus":
            from . import data as D

            out = Path(args.out)
            done = {r["id"] for r in D.read_jsonl(out)} if out.exists() else set()
            files = sorted(Path(args.src).glob("*.js"))[: args.limit]
            t0 = time.monotonic()
            tally = D.build_corpus(engine, ((f.stem, f.read_text()) for f in files), out, workers=args.pages, done=done)
            print(json.dumps({**tally, "skipped": len(done), "seconds": round(time.monotonic() - t0, 1)}))
            return 0
        if args.cmd == "reel":
            import wave

            import numpy as np

            from . import audio as A

            run = Path(args.run)
            steps = [json.loads(line) for line in (run / "steps.jsonl").read_text().splitlines() if line.strip()]
            codes = [steps[0]["prev_code"]] + [r["code"] for r in steps if r["accepted"]]
            picks = [codes[round(i * (len(codes) - 1) / max(1, args.states - 1))] for i in range(min(args.states, len(codes)))]
            parts, sr = [], 44100
            for k, code in enumerate(picks):  # each state continues where the last one stopped in the cycle count
                au = engine.render(code, cycles=args.cycles, start=k * args.cycles, sample_rate=sr)
                if au.get("ok"):
                    parts.append(A.decode_wav(au["wav"])[0])
            out = run / "reel.wav"
            pcm = (np.clip(np.concatenate(parts), -1, 1) * 32767).astype("<i2")
            with wave.open(str(out), "wb") as w:
                w.setnchannels(pcm.shape[1])
                w.setsampwidth(2)
                w.setframerate(sr)
                w.writeframes(pcm.tobytes())
            print(f"{len(parts)} states, {len(pcm) / sr:.0f} s -> {out}")
            return 0
        if args.cmd == "check":
            r = engine.check(_read(args.file))
            print(json.dumps(r, indent=1))
            return 0 if r.get("ok") else 1
        if args.cmd == "score":
            cand = R.measure(engine, _read(args.file), cycles=args.cycles)
            prev = R.measure(engine, _read(args.prev), cycles=args.cycles) if args.prev else None
            sc = R.score(cand, prev)
            print(json.dumps({"score": sc.as_dict(), "symbolic": cand.sym, "audio": cand.audio, "energy": cand.energy if cand.ok else None}, indent=1, default=float))
            return 0 if sc.ok else 1
        if args.cmd == "jam":
            if not args.fast:
                print(f"open http://127.0.0.1:{args.port}/player.html and press Start audio")
            run_dir = PROJECT_DIR / "runs" / (args.name or time.strftime("jam-%Y%m%d-%H%M%S"))
            cfg = Config(candidates=args.candidates, render_top=args.render_top, seed=args.seed, change=args.change, focus=args.focus,
                         live=args.live, cycles_per_step=args.cycles_per_step, temperature_of_editor=args.temperature, select=args.select, updates=args.updates)
            code = _read(args.seed_file) if args.seed_file else seed_for(args.style, random.Random(args.seed))
            if args.editor == "rule":
                proposer = RuleProposer(args.seed)
            else:
                from . import models
                from .propose import InfillProposer

                model = models.load(args.editor, **json.loads(args.editor_args or "{}"))
                model.check = lambda code: engine.events(code, cycles=1)  # lets the model repair fills that do not parse
                proposer = InfillProposer(model, args.seed)
            judges = {}
            if args.critics:
                from . import critics as C

                judges = C.load()
            session = Session(engine, proposer, cfg, run_dir, code=code, style=args.style, key=args.key, **judges)

            def show(rec):
                gate = rec["gate"]
                if rec["accepted"]:
                    tag = f"{rec['op']}: {rec['note']}  score {rec['score']['total']:.2f}"
                    if rec["moved"]["step"] is not None:
                        tag += f"  moved {rec['moved']['step']:.3f}, {rec['moved']['from_opening']:.3f} from the opening"
                    if gate["forced"]:  # a change was owed (--updates) and no candidate was as good as what plays
                        tag += f"  owed: the best candidate was {gate['best_gain']:+.3f} against what plays, {gate['floor']:+.3f} passes"
                elif gate["best_gain"] is None:
                    tag = "no change: no candidate to compare with what plays"
                else:  # expected, not a fault: the edit must not be worse than staying put (docs/design.md)
                    tag = f"no change: the best candidate is {gate['best_gain']:+.3f} against what plays, {gate['floor']:+.3f} passes"
                print(f"[{rec['step']:4d}] {rec['hint']:6s} energy {rec['energy']:.2f}->{rec['target_energy']:.2f}  heard {rec['valid']}/{rec['proposals']}  {rec['ms']:5d} ms  {tag}", flush=True)

            try:
                session.run(steps=args.steps, minutes=args.minutes, realtime=not args.fast, on_step=show)
            except KeyboardInterrupt:
                pass
            print(f"log: {run_dir / 'steps.jsonl'}")
            return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
