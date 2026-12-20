"""Long-run evaluation: the same unattended session for every editor, then one table.

    python -m evercycle.evalrun sessions --editor rule --name eval-rule --seeds 3 --steps 80
    python -m evercycle.evalrun sessions --editor dcoder:models/dcoder-sft --name eval-sft
    python -m evercycle.evalrun report --group static=runs/eval-static --group rule=runs/eval-rule ...
    python -m evercycle.evalrun sweep --editor diffcoder:models/diffcoder-sft --name depth --changes none,0.2,0.5,0.8 --focus none,0.75
    python -m evercycle.travel runs/depth/*          # how far each setting moved (docs/kickoff.md, step 0)

Sessions run in rollout mode (no waiting for musical time), so a "20-minute session" is the
number of steps 20 minutes of music hold: one edit attempt every 8 cycles.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import statistics
import time
from pathlib import Path
from typing import Any

from . import data as D
from .engine import PROJECT_DIR, EngineProcess
from .loop import Config, Session, seed_for
from .propose import InfillProposer, Proposal, RuleProposer


class StaticProposer:
    """Never proposes anything: the loop that just keeps playing its seed."""

    def propose(self, code: str, k: int, hint: str = "vary", key: str | None = None, tags: dict | None = None) -> list[Proposal]:
        return []


def make_proposer(editor: str, seed: int | None, kwargs: dict | None = None, cache: dict | None = None, engine=None):
    if editor == "static":
        return StaticProposer()
    if editor == "rule":
        return RuleProposer(seed)
    from . import models

    cache = cache if cache is not None else {}
    if editor not in cache:  # one copy of the weights for all seeds
        cache[editor] = models.load(editor, **(kwargs or {}))
        if engine is not None:
            cache[editor].check = lambda code: engine.events(code, cycles=1)
    return InfillProposer(cache[editor], seed)


def sessions(args) -> None:
    cache: dict = {}
    judges = {"critics": None, "embed": None, "observers": None}
    if not args.no_critics:
        from . import critics as C

        judges = C.load()
    styles = [x.strip() for x in args.style.split(",") if x.strip()] or [None]
    with EngineProcess(port=args.port, pages=args.pages) as engine:
        for seed in range(args.first_seed, args.first_seed + args.seeds):
            run_dir = PROJECT_DIR / "runs" / args.name / f"s{seed}"
            if (run_dir / "done").exists():
                continue
            if run_dir.exists():
                for f in run_dir.glob("steps.jsonl"):
                    f.unlink()
            cfg = Config(candidates=args.candidates, seed=seed, change=args.change, focus=args.focus)
            style = styles[seed % len(styles)]  # one style per seed, so an editor is not judged on one style only
            code = Path(args.seed_file).read_text() if args.seed_file else seed_for(style, random.Random(seed))
            session = Session(engine, make_proposer(args.editor, seed, json.loads(args.editor_args or "{}"), cache, engine), cfg, run_dir,
                              code=code, style=style, key=args.key, **judges)
            t0 = time.monotonic()
            session.run(steps=args.steps, realtime=False)
            (run_dir / "done").write_text(json.dumps({"seconds": round(time.monotonic() - t0, 1), "editor": args.editor, "style": style}))
            (run_dir / "final.js").write_text(session.current.code)
            print(f"{args.name} seed {seed}: {args.steps} steps in {time.monotonic() - t0:.0f} s", flush=True)


def sweep(args) -> None:
    """The same seeds under every pair of `change` and `focus`: runs/<name>/c<change>-f<focus>/s<seed>.
    One copy of the weights serves all of them. "none" is the setting without that control."""
    value = lambda t: None if t.strip() in ("none", "") else float(t)
    grid = [(c, f) for c in map(value, args.changes.split(",")) for f in map(value, args.focus.split(","))]
    cache: dict = {}
    judges = {"critics": None, "embed": None, "observers": None}
    if not args.no_critics:
        from . import critics as C

        judges = C.load()
    styles = [x.strip() for x in args.style.split(",") if x.strip()] or [None]
    label = lambda v: "none" if v is None else f"{v:g}"
    with EngineProcess(port=args.port, pages=args.pages) as engine:
        for change, focus in grid:
            for seed in range(args.first_seed, args.first_seed + args.seeds):
                run_dir = PROJECT_DIR / "runs" / args.name / f"c{label(change)}-f{label(focus)}" / f"s{seed}"
                if (run_dir / "done").exists():
                    continue
                for f in run_dir.glob("steps.jsonl"):
                    f.unlink()
                style = styles[seed % len(styles)]
                cfg = Config(candidates=args.candidates, render_top=args.render_top, seed=seed, change=change, focus=focus, select=args.select)
                code = Path(args.seed_file).read_text() if args.seed_file else seed_for(style, random.Random(seed))
                session = Session(engine, make_proposer(args.editor, seed, json.loads(args.editor_args or "{}"), cache, engine), cfg, run_dir,
                                  code=code, style=style, key=args.key, **judges)
                t0 = time.monotonic()
                session.run(steps=args.steps, realtime=False)
                (run_dir / "done").write_text(json.dumps({"seconds": round(time.monotonic() - t0, 1), "editor": args.editor, "style": style,
                                                           "change": change, "focus": focus}))
                (run_dir / "final.js").write_text(session.current.code)
                print(f"{args.name} change {label(change)} focus {label(focus)} seed {seed}: {args.steps} steps in {time.monotonic() - t0:.0f} s", flush=True)


def _pct(values: list[float], q: float) -> float:
    v = sorted(values)
    return v[min(len(v) - 1, int(q * len(v)))] if v else float("nan")


def summarise(run_dirs: list[Path]) -> dict[str, Any]:
    """Numbers for one editor over its seeds."""
    steps = [r for d in run_dirs for r in D.read_jsonl(d / "steps.jsonl")]
    n = len(steps) or 1
    cands = [c for r in steps for c in r["candidates"]]
    proposals = sum(r["proposals"] for r in steps)
    accepted = [r for r in steps if r["accepted"]]
    period_ms = [8 / (r.get("tags", {}).get("cpm", 31.5) / 60) * 1000 for r in steps]  # 8 cycles of music
    terms: dict[str, list[float]] = {}
    for r in accepted:
        for k, v in r["score"]["terms"].items():
            terms.setdefault(k, []).append(v)
    per_run = []
    for d in run_dirs:
        rs = list(D.read_jsonl(d / "steps.jsonl"))
        codes = [r["code"] for r in rs]
        hashes = [hashlib.sha1(c.encode()).hexdigest() for c in codes]
        acc = [r for r in rs if r["accepted"]]
        seen: set[str] = {hashlib.sha1(rs[0]["prev_code"].encode()).hexdigest()} if rs else set()
        revisits = 0
        for r in acc:
            h = hashlib.sha1(r["code"].encode()).hexdigest()
            revisits += h in seen
            seen.add(h)
        per_run.append({
            "distinct_states": len(set(hashes)) / max(1, len(rs)),
            "revisits": revisits / max(1, len(acc)),
            "chars_first": len(rs[0]["prev_code"]) if rs else 0, "chars_last": len(codes[-1]) if codes else 0,
            "layers_last": codes[-1].count("\n$:") + codes[-1].startswith("$:") if codes else 0,
            "energy_error": statistics.fmean(abs(r["energy"] - r["target_energy"]) for r in rs) if rs else float("nan"),
        })
    mean = lambda k: statistics.fmean(x[k] for x in per_run) if per_run else float("nan")

    def playing(*path) -> float:
        """Mean over steps of a value measured on the program that is playing after the step."""
        vals = []
        for r in steps:
            v = r.get("playing") or {}
            for k in path:
                v = (v or {}).get(k) if isinstance(v, dict) else None
            if isinstance(v, (int, float)):
                vals.append(float(v))
        return statistics.fmean(vals) if vals else float("nan")

    return {
        # held-out judges (never part of the reward) and the reward's own style term, on what was playing
        "aes_ce": playing("observed", "aesthetics", "CE"), "aes_pq": playing("observed", "aesthetics", "PQ"),
        "aes_cu": playing("observed", "aesthetics", "CU"), "aes_pc": playing("observed", "aesthetics", "PC"),
        "align_other": playing("observed", "align_other"), "align": playing("critics", "align"), "in_key": playing("in_key"),
        "runs": len(run_dirs), "steps": len(steps),
        "proposals_per_step": proposals / n,
        "gate_pass": sum(c["score"]["ok"] for c in cands) / max(1, len(cands)) if cands else float("nan"),
        "accepted": len(accepted) / n,
        "reward": statistics.fmean(r["score"]["total"] for r in accepted) if accepted else float("nan"),
        "terms": {k: statistics.fmean(v) for k, v in sorted(terms.items())},
        "propose_p50_s": _pct([r.get("propose_ms", 0) / 1000 for r in steps], 0.5),
        "propose_p95_s": _pct([r.get("propose_ms", 0) / 1000 for r in steps], 0.95),
        "step_p95_s": _pct([r["ms"] / 1000 for r in steps], 0.95),
        "missed_deadlines": sum(r["ms"] > p for r, p in zip(steps, period_ms)) / n,
        "distinct_states": mean("distinct_states"), "revisits": mean("revisits"),
        "chars_first": mean("chars_first"), "chars_last": mean("chars_last"), "layers_last": mean("layers_last"),
        "energy_error": mean("energy_error"),
        "ops": dict(sorted({op: sum(1 for r in accepted if r.get("op") == op) for op in {r.get("op") for r in accepted}}.items())),
    }


def table(rows: dict[str, dict[str, Any]]) -> str:
    """Two tables: how the loop ran, and what the held-out judges heard."""
    f = lambda x, spec: "n/a" if x != x else format(x, spec)
    head = "| Editor | Steps | Proposals / step | Gate pass | Steps with an accepted edit | Reward of accepted | Propose p50 s | Propose p95 s | Missed deadlines | Distinct states | Revisits | Code chars start -> end | Layers at end | Energy error |"
    lines = [head, "|" + "---|" * (head.count("|") - 1)]
    for name, r in rows.items():
        lines.append(
            f"| {name} | {r['steps']} | {r['proposals_per_step']:.1f} | {f(r['gate_pass'], '.1%')} | {r['accepted']:.1%} | {f(r['reward'], '.3f')} | "
            f"{r['propose_p50_s']:.2f} | {r['propose_p95_s']:.2f} | {r['missed_deadlines']:.1%} | {r['distinct_states']:.1%} | {r['revisits']:.1%} | "
            f"{r['chars_first']:.0f} -> {r['chars_last']:.0f} | {r['layers_last']:.1f} | {r['energy_error']:.3f} |"
        )
    head2 = "| Editor | Audiobox enjoyment (held out) | Audiobox production quality (held out) | Audiobox complexity (held out) | Style similarity, second CLAP (held out) | Style term of the reward | Notes in session key |"
    lines += ["", head2, "|" + "---|" * (head2.count("|") - 1)]
    for name, r in rows.items():
        lines.append(f"| {name} | {f(r['aes_ce'], '.2f')} | {f(r['aes_pq'], '.2f')} | {f(r['aes_pc'], '.2f')} | {f(r['align_other'], '.3f')} | {f(r['align'], '.3f')} | {f(r['in_key'], '.1%')} |")
    return "\n".join(lines) + "\n"


def report(args) -> None:
    rows = {}
    for g in args.group:
        name, _, path = g.partition("=")
        dirs = sorted(d for d in Path(path).glob("s*") if (d / "steps.jsonl").exists())
        if dirs:
            rows[name] = summarise(dirs)
    print(table(rows))
    if args.json:
        Path(args.json).write_text(json.dumps(rows, indent=1))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.evalrun")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sessions")
    s.add_argument("--editor", required=True, help="static, rule, or a model spec (evercycle.models)")
    s.add_argument("--editor-args")
    s.add_argument("--name", required=True)
    s.add_argument("--seeds", type=int, default=3)
    s.add_argument("--first-seed", type=int, default=0)
    s.add_argument("--steps", type=int, default=80, help="80 steps of 8 cycles are 20 minutes at 126 bpm")
    s.add_argument("--candidates", type=int, default=6)
    s.add_argument("--style", default="techno,electro,drum and bass", help="comma-separated; seed i uses style i")
    s.add_argument("--key")
    s.add_argument("--seed-file")
    s.add_argument("--no-critics", action="store_true")
    s.add_argument("--change", type=float, help="how deep a step goes, 0..1 (default: the first controller's sizes)")
    s.add_argument("--focus", type=float, help="where a step lands, 0..1 (default: a layer drawn at random)")
    s.add_argument("--port", type=int, default=8768)
    s.add_argument("--pages", type=int, default=3)
    w = sub.add_parser("sweep", help="the same seeds under every pair of change and focus")
    w.add_argument("--editor", required=True)
    w.add_argument("--editor-args")
    w.add_argument("--name", required=True)
    w.add_argument("--changes", default="none,0.2,0.5,0.8", help="comma-separated values of change; none is the first controller")
    w.add_argument("--focus", default="none", help="comma-separated values of focus; none draws the layer at random")
    w.add_argument("--seeds", type=int, default=3)
    w.add_argument("--first-seed", type=int, default=0)
    w.add_argument("--steps", type=int, default=12)
    w.add_argument("--candidates", type=int, default=6)
    w.add_argument("--render-top", type=int, default=3)
    w.add_argument("--select", default="reward", choices=["reward", "enjoyment"], help="what chooses among the heard candidates (enjoyment needs the critics)")
    w.add_argument("--style", default="techno,electro,drum and bass", help="comma-separated; seed i uses style i")
    w.add_argument("--key")
    w.add_argument("--seed-file")
    w.add_argument("--no-critics", action="store_true")
    w.add_argument("--port", type=int, default=8768)
    w.add_argument("--pages", type=int, default=3)
    r = sub.add_parser("report")
    r.add_argument("--group", action="append", default=[], help="name=runs/dir, repeatable")
    r.add_argument("--json")
    args = ap.parse_args(argv)
    {"sessions": sessions, "report": report, "sweep": sweep}[args.cmd](args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
