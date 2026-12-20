"""Sessions into edit examples (stage B of docs/design.md): what a person, or the Astra loop,
changed from one version of a program to the next, as holes the editor can be trained to fill.

    python -m evercycle.ingest data/sessions/incoming/switchangel runs/evolve/first --out data/edits/first.jsonl
    python -m evercycle.train_bd --init models/diffcoder-sft --holes data/edits/first.jsonl --replay 2000 --out models/diffcoder-edits

A session is a list of versions of one program: a file collected from an artist
(docs/session-format-prompt.md) or the log of either loop. Every step that rewrote or added a
layer becomes one example per layer it wrote:

    // @style trance            the session's tags, as in stage A
    // @intent vary
    // @last bass: add supersaw; bass: drop two octaves        the edits before this one
    ...the program after the edit, up to the layer...
    // bass                     the layer's own comment
    // was: $: n("0").scale("g:minor").s("supersaw")          the version the edit replaced
    <the hole: the layer as the edit left it>
    ...the rest of the program...

The `@last` line gives the editor a memory of the session and the `// was:` lines show it what
it is changing (docs/kickoff.md, finding 5): a model trained on stage A alone sees neither. The
last version of every session also gives plain stage-A holes, one per layer.

With `--min-moved` every version is rendered and a step that moved the sound by less than that
(`audio.distance`) is left out: an editor trained on edits nobody hears learns to make them
(finding 7). Artists' sessions need their function library and samples for that (`--prelude`,
`--packs`), as in `evercycle.sessions`.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from . import blocks as B
from . import data as D
from . import examples as E
from . import travel as T


def sessions_of(path: Path, candidates: str = "kept") -> dict[str, dict[str, Any]]:
    """{name: {"tags", "states": [travel.State], "source"}} for a session file, a run directory,
    or a folder of either."""
    out: dict[str, dict[str, Any]] = {}
    files = [path] if path.suffix == ".json" else sorted(path.glob("*.json")) if path.is_dir() and not T.find_runs(path) else []
    for f in files:
        for s in json.loads(f.read_text()).get("sessions", []):
            tags = {"style": s.get("style"), "key": s.get("key"), "cpm": (s["bpm"] / 4) if isinstance(s.get("bpm"), (int, float)) else None}
            out[s.get("id") or f.stem] = {"tags": tags, "source": "artist", "states": [T.State(st["code"], st.get("note") or "") for st in s.get("states", [])]}
    for run in T.find_runs(path) if path.is_dir() else []:
        recs = [json.loads(line) for line in (run / "steps.jsonl").read_text().splitlines() if line.strip()]
        tags = next((r["tags"] for r in recs if r.get("tags")), {})
        name = f"{run.parent.name}/{run.name}"
        out[name] = {"tags": {k: tags.get(k) for k in ("style", "key", "cpm")}, "source": "astra" if any("direction" in r for r in recs) else "loop",
                     "states": T.read_run(run)}
        if candidates == "better":  # edits the listener preferred to the version that played, kept or not
            out[name]["branches"] = [(r["prev_code"], c["code"], c.get("note") or "") for r in recs if "prev_code" in r
                                     for c in r.get("candidates", []) if (c.get("astra") or {}).get("vs_now") == "better" and not c.get("chosen")]
    return out


def written(old: str, new: str) -> list[tuple[int, str | None]]:
    """The layers an edit wrote, as (block index in `new`, the version before or None for a new
    layer). Empty for an edit that only removed, or that changed the layers in a way that does
    not pair up (some added and others removed at once)."""
    a = [b for b in B.split(old) if b.kind == "layer"]
    blocks = B.split(new)
    idx = B.layers(blocks)
    if len(idx) == len(a):
        return [(i, a[j].body) for j, i in enumerate(idx) if B.fold(blocks[i].body) != B.fold(a[j].body)]
    if len(idx) == len(a) + 1:
        for k, i in enumerate(idx):
            if [B.fold(blocks[j].body) for j in idx[:k] + idx[k + 1 :]] == [B.fold(b.body) for b in a]:
                return [(i, None)]
    return []


def examples(name: str, session: dict[str, Any], last: int = 3, moved: list[float | None] | None = None, min_moved: float = 0.0) -> list[dict[str, Any]]:
    """Every edit example of one session, and the stage-A holes of its last version. `moved`
    holds the audio distance of each step (index 0 is the opening), where it was measured."""
    states, tags, rows = session["states"], session["tags"], []
    notes: list[str] = []

    def add(old: str, new: str, note: str, step: int, kept: bool) -> None:
        for i, previous in written(old, new):
            head = D.header({**tags, "intent": "vary" if previous else "grow", "last": notes[-last:] or None})
            ex = E.edit_example(new, i, head, previous)
            if ex.target.strip():
                rows.append({"prefix": ex.prefix, "target": ex.target, "suffix": ex.suffix, "kind": "layer", "op": "rewrite" if previous else "add",
                             "source": session["source"], "session": name, "step": step, "note": note, "kept": kept})

    for n in range(1, len(states)):
        heard = moved[n] if moved and n < len(moved) else None
        if heard is None or heard >= min_moved:
            add(states[n - 1].code, states[n].code, states[n].note, n, True)
        if states[n].note:
            notes.append(states[n].note)
    for old, new, note in session.get("branches", []):
        step = next((n for n, s in enumerate(states) if s.code == old), 0)
        saved, notes[:] = list(notes), [s.note for s in states[1 : step + 1] if s.note]
        add(old, new, note, step + 1, False)
        notes[:] = saved
    if states:  # the last version as stage A sees a program: any layer cut out, no memory, no previous version
        blocks = B.split(states[-1].code)
        for i in B.layers(blocks):
            ex = E.edit_example(states[-1].code, i, D.header({**tags, "intent": "grow"}))
            if ex.target.strip() and len(B.layers(blocks)) > 1:
                rows.append({"prefix": ex.prefix, "target": ex.target, "suffix": ex.suffix, "kind": "layer", "op": "final", "source": session["source"],
                             "session": name, "step": len(states) - 1, "note": "", "kept": True})
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.ingest", description=__doc__.split("\n\n")[0])
    ap.add_argument("sources", nargs="+", help="session files, run directories of either loop, or folders of them")
    ap.add_argument("--out", required=True)
    ap.add_argument("--last", type=int, default=3, help="how many earlier edits the @last line holds")
    ap.add_argument("--candidates", choices=["kept", "better"], default="kept",
                    help="Astra loop: only the edits it kept, or every candidate its listener called better than the playing version")
    ap.add_argument("--min-moved", type=float, default=0.0, help="leave out steps that moved the sound by less (renders every version; 0.005 is the reward's floor)")
    ap.add_argument("--holdout", default="", help="names of sessions, separated by commas, that go to OUT.val.jsonl instead")
    ap.add_argument("--prelude", help="page code the sessions rely on, e.g. an artist's prebake file")
    ap.add_argument("--packs", nargs="*", default=[], help="folders with a strudel.json sample map")
    ap.add_argument("--cycles", type=int, default=T.CYCLES)
    ap.add_argument("--port", type=int, default=8782)
    args = ap.parse_args(argv)

    found: dict[str, dict[str, Any]] = {}
    for src in args.sources:
        found.update(sessions_of(Path(src), args.candidates))
    moved: dict[str, list[float | None]] = {}
    if args.min_moved > 0:
        from . import audio as A
        from .engine import EngineProcess

        with EngineProcess(port=args.port, pages=4, prelude=args.prelude, packs=args.packs, timeout_s=120) as engine:
            maps = T.describe_all(engine, [s.code for v in found.values() for s in v["states"]], args.cycles)
        for name, v in found.items():
            m = [maps.get(s.code) for s in v["states"]]
            moved[name] = [None] + [A.distance(m[i], m[i - 1]) if m[i] is not None and m[i - 1] is not None else None for i in range(1, len(m))]

    held = {x.strip() for x in args.holdout.split(",") if x.strip()}
    rows = [r for name, v in found.items() for r in examples(name, v, args.last, moved.get(name), args.min_moved)]
    seen: Counter[str] = Counter()
    kept = []
    for r in rows:  # the same text for the same hole once
        key = re.sub(r"\s+", " ", r["prefix"][-200:] + "|" + r["target"])
        seen[key] += 1
        if seen[key] == 1:
            kept.append(r)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    train, val = [r for r in kept if r["session"] not in held], [r for r in kept if r["session"] in held]
    out.write_text("".join(json.dumps(r) + "\n" for r in train))
    if held:
        out.with_suffix(".val.jsonl").write_text("".join(json.dumps(r) + "\n" for r in val))
    print(json.dumps({"sessions": len(found), "examples": len(train), "held_out": len(val), "by_op": dict(Counter(r["op"] for r in train)),
                      "by_source": dict(Counter(r["source"] for r in train)), "out": str(out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
