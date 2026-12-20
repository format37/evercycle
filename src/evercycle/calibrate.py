"""Measure a sample of corpus programs, and each with one layer removed, to calibrate the reward.

    python -m evercycle.calibrate collect --n 500      # -> data/calibration/measures.jsonl
    python -m evercycle.calibrate collect --distances-only   # after a change of the audio distance
    python -m evercycle.calibrate fit                  # -> src/evercycle/calibration.json

The bands of the reward are read off the distribution of real programs instead of being guessed:
the level and density a normal program has, how far apart two versions that differ by one layer
are in embedding space, how similar programs are to each style prompt.
"""

from __future__ import annotations

import argparse
import json
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from . import audio as A
from . import blocks as B
from . import critics as C
from . import data as D
from . import reward as R
from .engine import PROJECT_DIR, EngineProcess

OUT = PROJECT_DIR / "data/calibration/measures.jsonl"
CAL = Path(__file__).with_name("calibration.json")

# What a step should do to the sound for each value of the `change` control (docs/kickoff.md,
# decision 12), as a distance between loudness maps (`audio.distance`). These are set by hand
# from references and not read off the corpus sample, which holds no steps of a person:
# - under 0.005 nobody hears a step. The listening judge called the Switch Angel steps at 0.0000
#   and 0.0043 inaudible in both orders, was split on one at 0.0099, and called every step from
#   0.024 up clear in both. On a techno seed, a gain moved by 5% or a cutoff from 600 to 650 Hz
#   measures under 0.001, a reverb doubled 0.001, a resonance doubled 0.009, a chord moved up a
#   fourth 0.010, other notes in the bass 0.024, a kick or hat pattern changed 0.08 to 0.16.
# - a step of a person moves the sound by 0.06: the medians of three Switch Angel sessions are
#   0.057, 0.058 and 0.059, a rewrite of a layer 0.049 and a layer that comes in 0.17 (39 steps,
#   quartiles 0.017 and 0.15). A kept step of the Astra loop moves it by 0.044 and one of the
#   diffusion loop, before `change` existed, by 0.036.
# - removing one layer of a corpus program moves it by 0.07 at the median and 0.28 at the 90th
#   percentile; two seed programs of one style are 0.31 apart.
# (change, least distance, largest distance): at 0.5, one layer, a step moves the sound about as
# far as a person's does or further; at 1 it may go as far as another piece.
STEP_FLOOR = 0.005
STEP_DISTANCE = [(0.0, 0.008, 0.06), (0.2, 0.015, 0.10), (0.5, 0.05, 0.28), (0.8, 0.10, 0.40), (1.0, 0.15, 0.60)]
# (change, largest level jump in dB) and (change, least and largest share of lines that differ)
STEP_LEVEL_JUMP = [(0.0, 2.0), (0.5, 3.5), (1.0, 5.0)]
STEP_EDIT_RATIO = [(0.0, 0.01, 0.15), (0.5, 0.03, 0.45), (1.0, 0.10, 0.80)]


def remeasure(args) -> None:
    """Measure the audio distance of every one-layer edit of the sample again and leave the rest
    of each row as it is: for a change of `audio.profile` or `audio.distance`, which needs the
    engine and no critic. The layer removed is the one `collect` removed."""
    out = Path(args.out)
    rows = list(D.read_jsonl(out))
    code = {r["id"]: r["code"] for r in D.read_jsonl(Path(args.corpus)) if r.get("code")}
    slots = A.SLOTS_PER_CYCLE * args.cycles

    def one(row, engine):
        if "edit" not in row or row["id"] not in code:
            return row, None
        blocks = B.split(code[row["id"]])
        idx = [i for i in B.layers(blocks) if not blocks[i].muted]
        ablated = B.join(B.remove(blocks, random.Random(row["id"]).choice(idx)))
        maps = []
        for c in (code[row["id"]], ablated):
            au = engine.render(c, cycles=args.cycles, sample_rate=R.RENDER_SR)
            if not au.get("ok"):
                return row, None
            maps.append(A.profile(*A.decode_wav(au["wav"]), slots))
        return row, round(A.distance(*maps), 5)

    done = 0
    with EngineProcess(port=args.port, pages=args.pages) as engine, ThreadPoolExecutor(args.pages) as pool:
        for k, (row, d) in enumerate(pool.map(lambda r: one(r, engine), rows)):
            if d is None:
                row.get("edit", {}).pop("cheap", None)  # a distance of the measure before must not stay
            else:
                row["edit"]["cheap"] = d
                done += 1
            if k % 50 == 0:
                print(f"[{k + 1}/{len(rows)}]", flush=True)
    out.write_text("".join(json.dumps(r, default=float) + "\n" for r in rows))
    print(f"{done} of {len(rows)} edits measured again -> {out}")


def collect(args) -> None:
    if args.distances_only:
        return remeasure(args)
    recs = [r for r in D.read_jsonl(Path(args.corpus)) if r.get("split") == "train" and D.usable(r, 3)]
    random.Random(args.seed).shuffle(recs)
    recs = recs[: args.n]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {r["id"] for r in D.read_jsonl(out)} if out.exists() else set()
    clap = C.Clap() if not args.no_critics else None
    aes = C.Aesthetics() if not args.no_critics else None
    rng = random.Random(args.seed)

    def render(code: str, engine):
        au = engine.render(code, cycles=args.cycles, sample_rate=R.RENDER_SR)
        if not au.get("ok"):
            return None
        return (*A.decode_wav(au["wav"]), au.get("failedEvents", 0), au.get("events", 0), au.get("renderMs", 0), au.get("failures", []))

    def one(rec, engine):
        blocks = B.split(rec["code"])
        idx = [i for i in B.layers(blocks) if not blocks[i].muted]
        ablated = B.join(B.remove(blocks, random.Random(rec["id"]).choice(idx)))
        full, part = render(rec["code"], engine), render(ablated, engine)
        return rec, full, part

    with EngineProcess(port=args.port, pages=args.pages) as engine, out.open("a") as f, ThreadPoolExecutor(args.pages) as pool:
        todo = [r for r in recs if r["id"] not in done]
        for k, (rec, full, part) in enumerate(pool.map(lambda r: one(r, engine), todo)):
            if full is None:
                continue
            x, sr, failed, events, ms, failures = full
            row = {"id": rec["id"], "sym": rec["sym"], "cps": rec["cps"], "layers": rec["layers"], "audio": A.measure(x, sr),
                   "failed_events": failed, "events": events, "render_ms": ms, "failures": failures}
            cheap = A.profile(x, sr, A.SLOTS_PER_CYCLE * args.cycles)
            if clap:
                e = clap.embed(x, sr)
                row["style_sim"] = {s: round(clap.similarity(e, p), 4) for s, p in C.STYLE_PROMPTS.items()}
                row["aes"] = {k: round(v, 3) for k, v in aes.axes(x, sr).items()}
                row["emb"] = [round(float(v), 5) for v in e]
            if part is not None:
                y = part[0]
                row["edit"] = {"cheap": round(A.distance(cheap, A.profile(y, sr, A.SLOTS_PER_CYCLE * args.cycles)), 5),
                               "level_jump_db": round(abs(A.measure(y, sr)["rms_db"] - row["audio"]["rms_db"]), 3)}
                if clap:
                    row["edit"]["clap"] = round(A.cosine_distance(e, clap.embed(y, sr)), 5)
            f.write(json.dumps(row, default=float) + "\n")
            f.flush()
            if k % 25 == 0:
                print(f"[{k + 1}/{len(todo)}]", flush=True)


def pct(values, qs) -> list[float]:
    v = np.array([x for x in values if x is not None and np.isfinite(x)], dtype=float)
    return [round(float(x), 5) for x in np.percentile(v, qs)] if len(v) else [float("nan")] * len(qs)


def fit(args) -> None:
    """Percentiles of the measured sample, and the reward bands and gates read off them.
    Programs with events the synth refused are left out: part of their audio is missing."""
    rows = [r for r in D.read_jsonl(Path(args.src)) if not r.get("failed_events")]
    a = lambda k: [r["audio"][k] for r in rows]
    s = lambda k: [r["sym"][k] for r in rows]
    top_band = [max(r["audio"]["sub"] + r["audio"]["bass"], r["audio"]["mid"], r["audio"]["high"] + r["audio"]["air"]) for r in rows]
    edits = [r["edit"] for r in rows if "edit" in r]
    report = {
        "n": len(rows), "sample_rate": R.RENDER_SR,
        "rms_db": pct(a("rms_db"), [2, 5, 25, 50, 75, 95, 98]),
        "crest_db": pct(a("crest_db"), [2, 5, 50, 95, 98]),
        "silence_frac": pct(a("silence_frac"), [50, 90, 95, 98, 99, 100]),
        "clip_frac": pct(a("clip_frac"), [50, 75, 90, 95, 98]),
        "centroid_hz": pct(a("centroid_hz"), [5, 25, 50, 75, 95]),
        "dc": pct(a("dc"), [50, 95, 99]),
        "top_band_share": pct(top_band, [50, 75, 95, 98]),
        "events_per_second": pct(s("events_per_second"), [2, 5, 25, 50, 75, 95, 98]),
        "events_per_cycle": pct(s("events_per_cycle"), [1, 2, 50, 98, 99]),
        "voices": pct(s("voices"), [2, 5, 50, 95, 98]),
        "polyphony_max": pct(s("polyphony_max"), [2, 50, 95, 98]),
        "grid_fit": pct(s("grid_fit"), [2, 5, 10, 50]),
        "onset_entropy": pct(s("onset_entropy"), [2, 5, 50, 95, 98]),
        "in_scale": pct([r["sym"]["in_scale"] for r in rows if r["sym"]["key"] != "none"], [2, 5, 10, 50]),
        "edit_cheap": pct([e.get("cheap") for e in edits], [5, 10, 25, 50, 75, 90, 95]),
        "edit_level_jump_db": pct([e["level_jump_db"] for e in edits], [50, 75, 90, 95]),
    }
    q = lambda name, i: report[name][i]
    # Rule for a band: full marks between the 5th and 95th percentile of real programs, gone
    # about as far outside as the distance from there to the 2nd / 98th. Lower ends that would
    # shut out a three-layer seed (voices, polyphony) stay where they were.
    bands = {
        "events_per_second": (q("events_per_second", 1), q("events_per_second", 5), 10.0),
        "voices": (2, q("voices", 3), 4),
        "polyphony_max": (1, q("polyphony_max", 2), 8),
        "grid_fit": (round(q("grid_fit", 2), 2), 1.0, 0.4),
        "onset_entropy": (round(q("onset_entropy", 1), 2), round(q("onset_entropy", 3), 2), 0.3),
        "in_scale": (round(q("in_scale", 1), 2), 1.0, 0.35),
        "rms_db": (round(q("rms_db", 1), 1), round(q("rms_db", 5), 1), 8.0),
        "crest_db": (round(q("crest_db", 1), 1), round(q("crest_db", 3), 1), 4.0),
        "top_band_share": (0.0, round(q("top_band_share", 2), 2), 0.09),
        "dc": (0.0, round(q("dc", 1), 3), 0.05),
        "clip_frac": (0.0, round(q("clip_frac", 1), 4), round(q("clip_frac", 3) - q("clip_frac", 1), 4)),
        "level_jump_db": (0.0, round(q("edit_level_jump_db", 2), 1), 4.0),
        "energy_level_db": (round(q("rms_db", 1), 1), round(q("rms_db", 5), 1)),
        "energy_centroid_hz": (round(q("centroid_hz", 0)), round(q("centroid_hz", 4))),
    }
    gates = {
        # Clipping is common in the corpus (dense mixes at full gain), so the hard limit sits at the
        # 95th percentile and the quality term handles the range below it.
        "max_clip_frac": round(q("clip_frac", 3), 4),
        "max_silence_frac": 0.5, "min_rms_db": -45.0,  # under 1% of corpus programs fail these as they are
    }
    if rows and "style_sim" in rows[0]:
        report["edit_clap"] = pct([e.get("clap") for e in edits], [5, 10, 25, 50, 75, 90, 95])
        report["style_sim"] = {k: pct([r["style_sim"][k] for r in rows], [5, 25, 50, 75, 95, 99]) for k in rows[0]["style_sim"]}
        report["aes"] = {k: pct([r["aes"][k] for r in rows], [5, 25, 50, 75, 95]) for k in rows[0]["aes"]}
        embs = np.array([r["emb"] for r in rows])
        sims = embs @ embs.T
        np.fill_diagonal(sims, -1)
        report["nearest_other_clap"] = pct(1 - sims.max(axis=1), [5, 25, 50, 75, 95])
        # One-layer edits define "audible but not jarring"; the novelty floor is a small edit.
        e = report["edit_clap"]
        bands["edit_distance_learned"] = (e[1], e[5], round(e[6] - e[5] + e[5] / 2, 4))
        bands["novelty_learned"] = (e[2], 1.0, e[2])
        all_sims = [v for r in rows for v in r["style_sim"].values()]
        critics = {"clap": {"lo": pct(all_sims, [50])[0], "hi": pct(all_sims, [99])[0],
                            "styles": {k: [v[2], v[5]] for k, v in report["style_sim"].items()}},  # median -> 0, 99th percentile -> 1
                   "aesthetics": {"lo": round(pct([(r["aes"]["CE"] + r["aes"]["PQ"]) / 2 for r in rows], [5])[0], 2),
                                  "hi": round(pct([(r["aes"]["CE"] + r["aes"]["PQ"]) / 2 for r in rows], [95])[0], 2)}}
    else:
        critics = {}
    e = report["edit_cheap"]  # the same two bands for the cheap descriptor, used when no audio encoder is loaded
    bands["edit_distance"] = (e[1], e[5], round(e[6], 4))
    bands["novelty"] = (e[2], 1.0, e[2])
    # The step bands on both scales. A distance of the cheap descriptor becomes one of the learned
    # embedding through the sample's one-layer edits, which were measured with both: the value at
    # the same rank.
    both = [(x["cheap"], x["clap"]) for x in edits if x.get("clap") is not None and x.get("cheap") is not None]
    bands["step_floor"] = [STEP_FLOOR]
    bands["step_distance"] = [list(row) for row in STEP_DISTANCE]
    bands["step_level_jump_db"] = [list(row) for row in STEP_LEVEL_JUMP]
    bands["step_edit_ratio"] = [list(row) for row in STEP_EDIT_RATIO]
    if both:
        cheap, learned = np.sort([a for a, _ in both]), np.sort([b for _, b in both])
        rank = lambda d: round(float(np.quantile(learned, min(1.0, np.searchsorted(cheap, d) / len(cheap)))), 4)
        bands["step_floor"].append(rank(STEP_FLOOR))
        bands["step_distance_learned"] = [[c, rank(lo), rank(hi)] for c, lo, hi in STEP_DISTANCE]
    print(json.dumps(report, indent=1))
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=1))
    if args.write:
        CAL.write_text(json.dumps({"source": f"{len(rows)} Strudel-Synth programs, 4 cycles at {R.RENDER_SR} Hz", "bands": bands, "gates": gates,
                                   "critics": critics}, indent=1) + "\n")
        print(f"wrote {CAL}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.calibrate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--n", type=int, default=500)
    c.add_argument("--cycles", type=int, default=4)
    c.add_argument("--corpus", default=str(PROJECT_DIR / "data/corpus/programs.jsonl"))
    c.add_argument("--out", default=str(OUT))
    c.add_argument("--port", type=int, default=8767)
    c.add_argument("--pages", type=int, default=4)
    c.add_argument("--seed", type=int, default=0)
    c.add_argument("--no-critics", action="store_true")
    c.add_argument("--distances-only", action="store_true", help="measure the one-layer edits of the existing sample again, nothing else")
    f = sub.add_parser("fit")
    f.add_argument("--src", default=str(OUT))
    f.add_argument("--report", default=str(PROJECT_DIR / "data/calibration/percentiles.json"))
    f.add_argument("--write", action="store_true", help="write src/evercycle/calibration.json")
    args = ap.parse_args(argv)
    {"collect": collect, "fit": fit}[args.cmd](args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
