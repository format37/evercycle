"""Sets to listen to without knowing who wrote them (docs/kickoff-finetune-2.md, step 5).

    python -m evercycle.blind make NAME RUN RUN RUN      # runs/blind/NAME/A, B, C: the sessions in a drawn order, without their writer
    python -m evercycle.stream --replay runs/blind/NAME/A --bars 8       # in the player, one version every 8 bars
    python -m evercycle.blind open NAME                  # which was which, after the notes are written

The copies hold only what a replay needs: the versions and their notes. The key is in key.json, which
nobody has to open to listen; `open` prints it.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from . import judge as J
from .stream import read_log

RUNS = J.PROJECT_DIR / "runs" / "blind"


def make(folder: Path, runs: list[Path], rng: random.Random, steps: int | None = None) -> dict[str, str]:
    """Copies of the sessions as A, B, C, ... in a drawn order. Refused steps are left out (a gap would tell)."""
    if folder.exists():
        raise ValueError(f"{folder} is there already")
    order = rng.sample(runs, len(runs))
    key = {}
    for letter, run in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", order):
        kept = [r for r in read_log(run) if r.get("accepted")][: None if steps is None else steps + 1]
        out = folder / letter
        out.mkdir(parents=True)
        (out / "steps.jsonl").write_text("".join(json.dumps({"t": 15.0 * i, "step": i, "accepted": True, "note": r.get("note"), "code": r["code"]}) + "\n" for i, r in enumerate(kept)))
        key[letter] = str(run)
    (folder / "key.json").write_text(json.dumps(key, indent=1))
    return key


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.blind", description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["make", "open"])
    ap.add_argument("name", help="folder under runs/blind/")
    ap.add_argument("runs", nargs="*", type=Path, help="make: the sessions, folders of runs/stream/")
    ap.add_argument("--steps", type=int, help="make: only so many edits of each, so that all are as long")
    a = ap.parse_args(argv)
    folder = RUNS / a.name
    if a.cmd == "open":
        print("\n".join(f"{letter}: {run}" for letter, run in json.loads((folder / "key.json").read_text()).items()))
        return 0
    if len(a.runs) < 2:
        ap.error("name at least two sessions")
    make(folder, a.runs, random.Random(), a.steps)
    print("\n".join(f".venv/bin/python -m evercycle.stream --replay {(folder / letter).relative_to(J.PROJECT_DIR)} --bars 8" for letter in sorted(p.name for p in folder.iterdir() if p.is_dir())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
