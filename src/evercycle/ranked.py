"""Reward-ranked fine-tuning data (stage C of docs/design.md): the diverse top slice of what the
editor proposed during rollouts, turned back into fill-in examples.

    evercycle jam --fast --steps 300 --editor dcoder:models/dcoder-sft --name roll1
    python -m evercycle.ranked runs/roll1 runs/roll2 --out data/ranked/round1.jsonl

Each kept example is a hole the model filled itself whose result passed every gate and scored
near the top of its step. Policy-gradient RL needs far more samples than one GPU gives; filtered
imitation of the model's own best output is the method that fits (docs/research.md, section 3).
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from . import data as D

INTENT = {"add": "grow"}


def top_slice(step_files: list[Path], margin: float = 0.03, floor: float = 0.0, per_step: int = 2, per_fill: int = 2,
              need_gain: bool = True) -> list[dict[str, Any]]:
    """Examples {prefix, target, suffix, kind, reward}. Kept: candidates with a logged hole that
    passed the gates, scored within `margin` of the best of their step and at least `floor`;
    at most `per_step` per step and `per_fill` copies of the same text over the whole set."""
    out: list[dict[str, Any]] = []
    seen: Counter[str] = Counter()
    for path in step_files:
        for rec in D.read_jsonl(path):
            cands = [c for c in rec.get("candidates", []) if c.get("hole") and c["score"]["ok"]]  # an opening has none
            if not cands:
                continue
            best = max(c["score"]["total"] for c in cands)
            kept = 0
            for c in sorted(cands, key=lambda c: -c["score"]["total"]):
                total = c["score"]["total"]
                if kept >= per_step or total < max(floor, best - margin):
                    break
                prefix, fill, suffix, kind = c["hole"]
                key = re.sub(r"\s+", " ", fill).strip()
                if not key or seen[key] >= per_fill:
                    continue
                seen[key] += 1
                kept += 1
                head = D.header({**(rec.get("tags") or {}), "intent": INTENT.get(c["op"], "vary")})
                out.append({"prefix": head + prefix, "target": fill, "suffix": suffix, "kind": kind, "reward": round(total, 4),
                            "op": c["op"], "chosen": bool(c.get("chosen")), "run": path.parent.name, "step": rec["step"]})
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.ranked")
    ap.add_argument("runs", nargs="+", help="run directories holding steps.jsonl")
    ap.add_argument("--out", required=True)
    ap.add_argument("--margin", type=float, default=0.03)
    ap.add_argument("--floor", type=float, default=0.0)
    ap.add_argument("--per-step", type=int, default=2)
    args = ap.parse_args(argv)
    rows = top_slice([Path(r) / "steps.jsonl" for r in args.runs], args.margin, args.floor, args.per_step)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    kinds = Counter(r["kind"] for r in rows)
    print(json.dumps({"examples": len(rows), "kinds": dict(kinds), "mean_reward": round(sum(r["reward"] for r in rows) / max(1, len(rows)), 4), "out": str(out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
