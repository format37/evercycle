"""Distance travelled: how far a session moves, in sound and in code (docs/kickoff.md, step 0).

    python -m evercycle.travel runs/roll1-techno runs/evolve/first            # logged sessions of either loop
    python -m evercycle.travel data/sessions/incoming/switchangel --audition data/sessions/audition/switchangel
    python -m evercycle.travel --between examples/seeds                       # two pieces of one style
    python -m evercycle.travel heard runs/evolve/first runs/evolve/genres     # what a listener calls "the same"

A session is a list of versions of one program. For each kept step: the audio distance to the
version before and to the opening (`audio.distance` between the loudness maps of `audio.profile`,
which is what the reward measures a transition with when no audio encoder is loaded: the share
of the audible time-frequency plane that changed), which layers the edit touched, and whether it
stayed on the layer of the edit before. For the whole session: the share of the opening's
layers nobody touched and the share of steps under the floor below which a step is no step.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np

from . import audio as A
from . import blocks as B
from . import reward as R

CYCLES = 8  # as long as the clips the Astra loop's listener hears


@dataclass
class State:
    code: str
    note: str = ""
    said: str | None = None  # a listener's verdict against the version before: better | same | worse
    change: float | None = None  # the size of a step that was asked for
    moved: tuple[float | None, float | None] | None = None  # what the loop logged itself: (to the version before, to the opening)


# ------------------------------------------------------------------------------------------ reading


def read_run(path: Path) -> list[State]:
    """The versions of a logged session, opening first. Both loops write `steps.jsonl`: a record
    of the diffusion loop holds `prev_code` and `code`; the Astra loop's first record is the opening."""
    out: list[State] = []
    for line in (path / "steps.jsonl").read_text().splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if not out:
            out.append(State(rec.get("prev_code") or rec["code"], "opening"))
            if "prev_code" not in rec:
                continue
        if rec.get("accepted") and rec["code"] != out[-1].code:
            kept = next((c for c in rec.get("candidates", []) if c.get("chosen")), {})
            change = (rec.get("direction") or rec.get("controls") or {}).get("change")
            m = rec.get("moved") or {}
            out.append(State(rec["code"], rec.get("note") or "", (kept.get("astra") or {}).get("vs_now"), change,
                             (m.get("step"), m.get("from_opening")) if m else None))
    return out


def read_sessions(path: Path, stand_ins: bool = False) -> dict[str, list[State]]:
    """Sessions collected from artists (docs/session-format-prompt.md): {id: versions}. With
    `stand_ins` each version is the program the engine can play: the session's setup in front
    of it and the stand-in sounds of `evercycle.sessions` for samples only the artist has."""
    from . import sessions as S

    doc = json.loads(path.read_text())
    code = (lambda s, st: S.playable(s, st["code"], S.AUDITION_SOUNDS)) if stand_ins else (lambda s, st: st["code"])
    return {s.get("id") or path.stem: [State(code(s, st), st.get("note") or "") for st in s.get("states", [])] for s in doc.get("sessions", [])}


def find_runs(root: Path) -> list[Path]:
    """`root` if it holds steps.jsonl, else the run directories below it (a batch, seeds of an evaluation)."""
    if (root / "steps.jsonl").exists():
        return [root]
    return sorted(p.parent for p in root.glob("*/steps.jsonl"))


# ----------------------------------------------------------------------------------------- the sound


def describe_all(engine, codes: list[str], cycles: int = CYCLES, workers: int = 4, limit: bool = False) -> dict[str, np.ndarray | None]:
    """The loudness map of each distinct program, rendered as the reward renders (22.05 kHz).
    `limit` saturates softly where the mix passes full scale, as a session mixed far over it
    is meant to be heard; the reward's own renders clip."""
    distinct = list(dict.fromkeys(codes))

    def one(code: str):
        au = engine.render(code, cycles=cycles, sample_rate=R.RENDER_SR, limit=limit)
        return A.profile(*A.decode_wav(au["wav"]), A.SLOTS_PER_CYCLE * cycles) if au.get("ok") else None

    with ThreadPoolExecutor(workers) as pool:
        return dict(zip(distinct, pool.map(one, distinct)))


def audition_embs(folder: Path, cycles: int = CYCLES) -> dict[str, dict[int, np.ndarray]]:
    """Loudness maps of the states in the files of `evercycle.sessions audition`: {session id: {state: map}}.
    The report of the audition says how many cycles each state plays."""
    from . import judge as J

    said = re.search(r"plays for (\d+) cycles", (folder / "README.md").read_text())
    slots = A.SLOTS_PER_CYCLE * (int(said[1]) if said else cycles)
    return {Path(name).stem: {row["state"]: A.profile(clip.x, clip.sr, slots) for clip, row in clips} for name, clips in J.audition_clips(folder).items()}


# --------------------------------------------------------------------------------------- the numbers


def _med(values: list[float]) -> float | None:
    return round(statistics.median(values), 5) if values else None


def travel(states: list[State], embs: list[np.ndarray | None] | None = None, floor: float | None = None, logged: bool = False) -> dict[str, Any]:
    """Everything this module reports about one session. `embs` holds a loudness map per version
    (None where it could not be rendered); without it only the code is measured, or with
    `logged` the distances the loop wrote into its own log (four cycles, the reward's render)."""
    floor = R.BANDS["step_floor"][0] if floor is None else floor
    embs = embs or [None] * len(states)
    opening = B.bodies(states[0].code) if states else []
    untouched = Counter(opening)
    steps, before = [], None
    for i in range(1, len(states)):
        e = B.edit(states[i - 1].code, states[i].code)
        untouched &= Counter(B.bodies(states[i].code))
        d = A.distance(embs[i], embs[i - 1]) if embs[i] is not None and embs[i - 1] is not None else None
        d0 = A.distance(embs[i], embs[0]) if embs[i] is not None and embs[0] is not None else None
        if logged and states[i].moved:
            d, d0 = states[i].moved
        where = None if before is None or e["kind"] in ("none", "header") else "stay" if B.stays(before, e) else "move"
        steps.append({"n": i, "kind": e["kind"], "layers": e["layers"], "where": where, "distance": None if d is None else round(d, 5),
                      "from_opening": None if d0 is None else round(d0, 5), "note": states[i].note[:80], "said": states[i].said,
                      "change": states[i].change, "edit_ratio": round(R.edit_ratio(states[i - 1].code, states[i].code), 3)})
        if e["kind"] not in ("none", "header"):
            before = e
    ds = [s["distance"] for s in steps if s["distance"] is not None]
    kinds, where, said = Counter(s["kind"] for s in steps), Counter(s["where"] for s in steps if s["where"]), Counter(s["said"] for s in steps if s["said"])
    far = [s["from_opening"] for s in steps if s["from_opening"] is not None]
    return {
        "versions": len(states), "steps": len(steps),
        "step_distance": {"median": _med(ds), "p10": round(float(np.percentile(ds, 10)), 5) if ds else None,
                          "p90": round(float(np.percentile(ds, 90)), 5) if ds else None},
        "under_floor": round(sum(d < floor for d in ds) / len(ds), 3) if ds else None, "floor": floor,
        "opening_to_end": far[-1] if far else None, "opening_to_8": far[7] if len(far) >= 8 else None,
        "farthest_from_opening": round(max(far), 5) if far else None,
        "lines_changed": round(R.edit_ratio(states[0].code, states[-1].code), 3) if states else None,
        "opening_layers": len(opening), "opening_layers_untouched": sum(untouched.values()),
        "kinds": dict(kinds), "stay": where.get("stay", 0), "move": where.get("move", 0),
        "several_layers": sum(s["layers"] > 1 for s in steps), "said": dict(said) or None,
        "edit_ratio": _med([s["edit_ratio"] for s in steps]), "per_step": steps,
    }


def between(embs: dict[str, np.ndarray], group=lambda name: name) -> dict[str, Any]:
    """Distances between different pieces: all pairs, and the pairs that share a group (a style)."""
    names = [n for n, e in embs.items() if e is not None]
    pairs = [(a, b, A.distance(embs[a], embs[b])) for a, b in combinations(names, 2)]
    same = [d for a, b, d in pairs if group(a) == group(b)]
    return {"pieces": len(names), "pairs": len(pairs), "median": _med([d for _, _, d in pairs]),
            "same_group_pairs": len(same), "same_group_median": _med(same),
            "same_group_p25": round(float(np.percentile(same, 25)), 5) if same else None}


def pooled(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """One line for several sessions: steps pooled, per-session numbers as medians."""
    steps = [s for r in rows for s in r["per_step"]]
    ds = [s["distance"] for s in steps if s["distance"] is not None]
    floor = rows[0]["floor"] if rows else 0.0
    where = Counter(s["where"] for s in steps if s["where"])
    return {"sessions": len(rows), "steps": len(steps), "step_distance_median": _med(ds),
            "under_floor": round(sum(d < floor for d in ds) / len(ds), 3) if ds else None,
            "opening_to_end_median": _med([r["opening_to_end"] for r in rows if r["opening_to_end"] is not None]),
            "opening_to_8_median": _med([r["opening_to_8"] for r in rows if r["opening_to_8"] is not None]),
            "opening_layers": sum(r["opening_layers"] for r in rows), "opening_layers_untouched": sum(r["opening_layers_untouched"] for r in rows),
            "kinds": dict(Counter(s["kind"] for s in steps)), "stay": where.get("stay", 0), "move": where.get("move", 0),
            "several_layers": sum(s["layers"] > 1 for s in steps), "said": dict(Counter(s["said"] for s in steps if s["said"])) or None}


def _f(v: float | None, digits: int = 3) -> str:
    return "-" if v is None else f"{v:.{digits}f}"


def table(rows: dict[str, dict[str, Any]]) -> str:
    head = ["session", "steps", "step median", "p10", "p90", "under floor", "to end", "after 8", "layers untouched", "lines", "stay/move", "several", "kinds"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for name, r in rows.items():
        sd = r["step_distance"]
        lines.append("| " + " | ".join([
            name, str(r["steps"]), _f(sd["median"], 4), _f(sd["p10"], 4), _f(sd["p90"], 4), "-" if r["under_floor"] is None else f"{r['under_floor']:.0%}",
            _f(r["opening_to_end"]), _f(r["opening_to_8"]), f"{r['opening_layers_untouched']} of {r['opening_layers']}", f"{r['lines_changed']:.0%}",
            f"{r['stay']}/{r['move']}", str(r["several_layers"]), " ".join(f"{k} {v}" for k, v in sorted(r["kinds"].items()))]) + " |")
    return "\n".join(lines)


# ------------------------------------------------------------------------- what a listener calls "the same"


def heard(engine, run_dirs: list[Path], cycles: int = CYCLES, workers: int = 4) -> list[dict[str, Any]]:
    """Every candidate the Astra loop's listener heard, with its distance to the version that was
    playing and the verdict (better, same, worse). The programs are rendered again from the log:
    the clips the first runs kept came from renders that were not yet the same twice."""
    recs = [(run, json.loads(line)) for run in run_dirs for line in (run / "steps.jsonl").read_text().splitlines() if line.strip()]
    recs = [(run, r) for run, r in recs if "prev_code" in r]
    maps = describe_all(engine, [c for _, r in recs for c in [r["prev_code"]] + [x["code"] for x in r["candidates"] if x.get("astra")]], cycles, workers)
    rows = []
    for run, rec in recs:
        base = maps.get(rec["prev_code"])
        for c in rec["candidates"]:
            if c.get("astra") and base is not None and maps.get(c["code"]) is not None:
                rows.append({"run": run.name, "step": rec["step"], "i": c["i"], "vs_now": c["astra"]["vs_now"], "chosen": bool(c.get("chosen")),
                             "distance": round(A.distance(maps[c["code"]], base), 5), "edit_ratio": c.get("edit_ratio")})
    return rows


def heard_report(rows: list[dict[str, Any]], edges=(0.005, 0.01, 0.02, 0.04, 0.08, 0.16)) -> str:
    lines = ["| distance to the playing version | candidates | called the same | better | worse |", "|---|---|---|---|---|"]
    bounds = [0.0, *edges, float("inf")]
    for lo, hi in zip(bounds, bounds[1:]):
        part = [r for r in rows if lo <= r["distance"] < hi]
        said = Counter(r["vs_now"] for r in part)
        name = f"under {hi:g}" if lo == 0 else f"{lo:g} and over" if hi == float("inf") else f"{lo:g} to {hi:g}"
        lines.append(f"| {name} | {len(part)} | " + (f"{said['same'] / len(part):.0%}" if part else "-") + f" | {said['better']} | {said['worse']} |")
    return "\n".join(lines)


# ------------------------------------------------------------------------------------------- command


def main(argv: list[str] | None = None) -> int:
    from .engine import EngineProcess

    ap = argparse.ArgumentParser(prog="evercycle.travel")
    ap.add_argument("paths", nargs="*", help="run directories (or folders of them), session files (.json) or folders of those; "
                                             "first word `heard`: the Astra loop's candidates against its listener's verdicts")
    ap.add_argument("--audition", help="folder of `evercycle.sessions audition`: take the audio of session files from its clips")
    ap.add_argument("--prelude", help="session files: page code they rely on (an artist's prebake file); they are then rendered here, with stand-in sounds")
    ap.add_argument("--packs", nargs="*", default=[], help="session files: folders with a strudel.json sample map")
    ap.add_argument("--between", nargs="*", default=[], help="folders of programs (style-N.js): distance between pieces of one style")
    ap.add_argument("--cycles", type=int, default=CYCLES)
    ap.add_argument("--no-audio", action="store_true", help="measure the code only")
    ap.add_argument("--logged", action="store_true", help="take the distances the loop logged with every step instead of rendering (needs no engine)")
    ap.add_argument("--floor", type=float, help="distance under which a step is no step (default: the reward's)")
    ap.add_argument("--json", help="write every number to this file")
    ap.add_argument("--steps", action="store_true", help="print every step")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--pages", type=int, default=4)
    args = ap.parse_args(argv)

    if args.paths[:1] == ["heard"]:
        with EngineProcess(port=args.port, pages=args.pages, timeout_s=120) as engine:
            rows = heard(engine, [r for p in args.paths[1:] for r in find_runs(Path(p))], args.cycles, args.pages)
        print(heard_report(rows))
        for verdict in ("same", "better", "worse"):
            ds = [r["distance"] for r in rows if r["vs_now"] == verdict]
            print(f"{verdict}: {len(ds)} candidates, distance median {_f(_med(ds), 4)}")
        if args.json:
            Path(args.json).write_text(json.dumps(rows, indent=1))
        return 0

    sessions: dict[str, list[State]] = {}
    hot = False
    clips: dict[str, dict[int, np.ndarray]] = audition_embs(Path(args.audition), args.cycles) if args.audition else {}
    for p in map(Path, args.paths):
        files = [p] if p.suffix == ".json" else sorted(p.glob("*.json")) if not find_runs(p) else []
        for f in files:
            sessions.update(read_sessions(f, stand_ins=not args.audition))
            hot = True  # artists mix over full scale
        for run in find_runs(p):
            sessions[str(run.relative_to(p.parent)) if run != p else run.name] = read_run(run)
    pieces = {f"{f.parent.name}/{f.stem}": f.read_text() for d in args.between for f in sorted(Path(d).glob("*.js"))}

    rendered: dict[str, np.ndarray | None] = {}
    need = [s.code for name, ss in sessions.items() if name not in clips for s in ss] + list(pieces.values())
    if need and not args.no_audio and not args.logged:
        # A long timeout: eight cycles of a dense program with reverb. A prelude needs an engine of its own.
        with EngineProcess(port=args.port, pages=args.pages, timeout_s=120, prelude=args.prelude, packs=args.packs) as engine:
            rendered = describe_all(engine, need, args.cycles, args.pages, limit=hot)

    out: dict[str, Any] = {"cycles": args.cycles, "sessions": {}}
    for name, ss in sessions.items():
        if name in clips:  # an audition leaves out the states that did not render
            embs = [clips[name].get(i) for i in range(len(ss))]
        else:
            embs = [rendered.get(s.code) for s in ss]
        out["sessions"][name] = travel(ss, None if args.no_audio or args.logged else embs, args.floor, args.logged)
    if out["sessions"]:
        print(table(out["sessions"]))
        out["all"] = pooled(list(out["sessions"].values()))
        print("\nall: " + json.dumps(out["all"]))
        if args.steps:
            for name, r in out["sessions"].items():
                print(f"\n{name}")
                for s in r["per_step"]:
                    print(f"  {s['n']:3d}  {s['kind']:8s} {s['where'] or '':5s} {_f(s['distance'], 4):>7s} {_f(s['from_opening'], 4):>7s}  {s['said'] or '':7s} {s['note']}")
        openings = {name: (clips[name].get(0) if name in clips else rendered.get(ss[0].code)) for name, ss in sessions.items() if ss}
        if not args.no_audio and not args.logged and len(openings) > 1:
            out["between_openings"] = between(openings)
            print("between openings: " + json.dumps(out["between_openings"]))
    if pieces and not args.no_audio:
        out["between"] = between({n: rendered.get(c) for n, c in pieces.items()}, group=lambda n: re.sub(r"-\d+$", "", n))
        print("between pieces: " + json.dumps(out["between"]))
    if args.json:
        Path(args.json).write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
