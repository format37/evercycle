"""Model bake-off on Strudel block infilling.

Three stages, so GPU time is never spent waiting for renders and scores can be recomputed when
the reward changes:

    python -m evercycle.bakeoff generate --model dreamon --n 4     # fills -> runs/bakeoff/dreamon.gen.jsonl
    python -m evercycle.bakeoff score --model dreamon              # gates + reward -> dreamon.scored.jsonl
    python -m evercycle.bakeoff report                             # table -> docs/bakeoff.md

`--model rule` is the rule-based editor, `--model truth` puts the removed layer back (the
ceiling), both generated without a GPU.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from . import data as D
from . import reward as R
from .engine import PROJECT_DIR, EngineProcess
from .propose import RuleProposer

AUDIO_GATES = ("too quiet", "clipping")
BENCH = PROJECT_DIR / "data/bench/infill.jsonl"
OUT = PROJECT_DIR / "runs/bakeoff"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def splice(prefix: str, fill: str, suffix: str) -> str:
    if fill and not fill.endswith("\n"):
        fill += "\n"
    if suffix and fill and not fill.endswith("\n\n"):
        fill += "\n"
    return prefix + fill + suffix


def generate(args) -> None:
    items = list(D.read_jsonl(Path(args.bench)))[: args.limit]
    out = Path(args.out or OUT / f"{args.tag or args.model.split(':')[0]}.gen.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {r["id"] for r in D.read_jsonl(out)} if out.exists() else set()
    model = None
    rule = RuleProposer(seed=0)
    if args.model not in ("rule", "truth"):
        from . import models

        kwargs = json.loads(args.kwargs) if args.kwargs else {}
        t0 = time.monotonic()
        model = models.load(args.model, **kwargs)
        print(f"loaded {args.model} in {time.monotonic() - t0:.0f} s", flush=True)
    engine_ctx = EngineProcess(port=args.port, pages=2) if args.repair and model is not None else None
    if engine_ctx:  # syntax-guided re-masking needs the engine's parser while generating
        engine = engine_ctx.__enter__()
        model.check = lambda code: engine.events(code, cycles=1)
    with out.open("a") as f:
        for k, it in enumerate(items):
            if it["id"] in done:
                continue
            head = "" if args.no_header else D.header(it["tags"])
            t0 = time.monotonic()
            error = None
            if args.model == "truth":
                codes, fills = [it["code"]], [it["target"]]
            elif args.model == "rule":
                props = rule.propose(it["ablated"], args.n, hint="grow")
                codes = fills = [p.code for p in props]  # rule edits are not all appends; the program is the "fill"
            else:
                try:
                    fills = model.infill(head + it["prefix"], it["suffix"], args.n)
                except Exception as err:  # one bad item must not end a long run
                    fills, error = [], f"{type(err).__name__}: {err}"[:300]
                codes = [splice(it["prefix"], x, it["suffix"]) for x in fills]
            secs = time.monotonic() - t0
            rec = {"id": it["id"], "model": args.model, "n": args.n, "seconds": round(secs, 3), "fills": fills, "codes": codes}
            if error:
                rec["error"] = error
            if model is not None:
                rec["vram_gb"] = round(model.vram_peak_gb(), 2)
            f.write(json.dumps(rec) + "\n")
            f.flush()
            if k % 10 == 0:
                print(f"[{k + 1}/{len(items)}] {secs / max(1, args.n):.2f} s/candidate  {fills[0][:70]!r}" if fills else f"[{k + 1}] no fills {error}", flush=True)
    if engine_ctx:
        engine_ctx.__exit__(None, None, None)


def score_one(engine, it: dict[str, Any], gen: dict[str, Any], cycles: int = 4) -> dict[str, Any]:
    """Gate and score every candidate of one benchmark item as an "add a layer" edit."""
    prev = R.measure(engine, it["ablated"], cycles=cycles)
    full = R.measure(engine, it["code"], cycles=cycles)
    target = full.energy if full.ok else None
    # The engine's digest stands for every value of every event; the events it lists carry a
    # few controls only, so a fill that differs in a filter envelope alone looked inactive.
    sig = lambda ev: ev.get("digest") or D.event_signature(ev.get("haps", []))
    base_sig = sig(engine.events(it["ablated"], cycles=cycles))
    seen: set[str] = set()
    cands = []
    for fill, code in zip(gen["fills"], gen["codes"]):
        c: dict[str, Any] = {"fill": fill}
        key = _norm(fill)
        c["distinct"] = bool(key) and key not in seen
        seen.add(key)
        ev = engine.events(code, cycles=cycles) if fill.strip() else {"ok": False, "stage": "empty", "error": "empty fill"}
        c["evaluates"] = bool(ev.get("ok"))
        c["unknown"] = ev.get("unknownSounds", []) + ev.get("invalidEvents", []) if ev.get("ok") else []
        # A fill that leaves the event stream unchanged added nothing audible.
        c["active"] = bool(ev.get("ok")) and sig(ev) != base_sig
        if not ev.get("ok"):
            c.update(valid=False, ok=False, total=R.GATE_PENALTY, failed=[f"{ev.get('stage')}: {str(ev.get('error'))[:120]}"])
        else:
            r = R.measure(engine, code, cycles=cycles)
            if not r.ok and r.stage in ("timeout", "crash"):
                r = R.measure(engine, code, cycles=cycles)  # usually a sample being fetched for the first time
            s = R.score(r, prev if prev.ok else None, None, target)
            failed = s.failed + ([] if c["active"] else ["no audible change"])
            # `valid` is what the fill is responsible for; level gates (too quiet, clipping) mostly
            # reflect the surrounding program and are a known calibration debt of the reward.
            c.update(valid=not [x for x in failed if not x.startswith(AUDIO_GATES)], ok=not failed, total=s.total, terms=s.terms, failed=failed)
            if r.ok:
                c["energy"] = round(r.energy, 3)
        cands.append(c)
    return {"id": it["id"], "model": gen["model"], "seconds": gen["seconds"], "n": gen["n"], "vram_gb": gen.get("vram_gb"),
            "error": gen.get("error"), "target_energy": target, "candidates": cands}


def score(args) -> None:
    items = {it["id"]: it for it in D.read_jsonl(Path(args.bench))}
    name = args.tag or args.model.split(":")[0]
    src = Path(args.gen or OUT / f"{name}.gen.jsonl")
    out = Path(args.out or OUT / f"{name}.scored.jsonl")
    done = {r["id"] for r in D.read_jsonl(out)} if out.exists() else set()
    gens = [g for g in D.read_jsonl(src) if g["id"] not in done and g["id"] in items]
    with EngineProcess(port=args.port, pages=args.pages) as engine, out.open("a") as f, ThreadPoolExecutor(args.pages) as pool:
        for k, rec in enumerate(pool.map(lambda g: score_one(engine, items[g["id"]], g), gens)):
            f.write(json.dumps(rec, default=float) + "\n")
            f.flush()
            if k % 25 == 0:
                print(f"[{k + 1}/{len(gens)}] scored", flush=True)


def summarise(path: Path) -> dict[str, Any]:
    recs = list(D.read_jsonl(path))
    cands = [c for r in recs for c in r["candidates"]]
    asked = sum(r["n"] for r in recs) or 1
    passed = [c for c in cands if c["ok"]]
    secs = sum(r["seconds"] for r in recs)
    per = sorted(r["seconds"] / max(1, r["n"]) for r in recs)
    pct = lambda q: per[min(len(per) - 1, int(q * len(per)))] if per else float("nan")
    terms: dict[str, list[float]] = {}
    for c in passed:
        for k, v in c.get("terms", {}).items():
            terms.setdefault(k, []).append(v)
    share = lambda f: sum(bool(f(c)) for c in cands) / asked
    good = sum(c["valid"] and c["distinct"] for c in cands)
    return {
        "model": path.name.replace(".scored.jsonl", ""), "items": len(recs), "asked": asked, "returned": len(cands),
        "valid": share(lambda c: c["valid"]), "all_gates": share(lambda c: c["ok"]),
        "evaluates": share(lambda c: c["evaluates"]), "unknown_sound": share(lambda c: c["unknown"]),
        "inactive": share(lambda c: c["evaluates"] and not c["active"]),
        "distinct": share(lambda c: c["distinct"]), "valid_distinct": good / asked,
        "reward": statistics.fmean(c["total"] for c in passed) if passed else float("nan"),
        "terms": {k: statistics.fmean(v) for k, v in sorted(terms.items())},
        "p50_s": pct(0.5), "p95_s": pct(0.95),
        "valid_distinct_per_s": good / secs if secs > 1.0 else None,
        "vram_gb": max((r.get("vram_gb") or 0.0) for r in recs) if recs else 0.0,
        "errors": sum(1 for r in recs if r.get("error")),
    }


COLUMNS = "| Model | Valid | All gates | Evaluates | Unknown sound | No audible change | Distinct | Valid and distinct | Reward | p50 s | p95 s | Valid distinct / s | VRAM GB |"


def table(rows: list[dict[str, Any]]) -> str:
    lines = [COLUMNS, "|" + "---|" * (COLUMNS.count("|") - 1)]
    for r in rows:
        speed = "n/a" if r["valid_distinct_per_s"] is None else f"{r['valid_distinct_per_s']:.2f}"
        lines.append(
            f"| {r['model']} | {r['valid']:.1%} | {r['all_gates']:.1%} | {r['evaluates']:.1%} | {r['unknown_sound']:.1%} | {r['inactive']:.1%} | "
            f"{r['distinct']:.1%} | {r['valid_distinct']:.1%} | {r['reward']:.3f} | {r['p50_s']:.2f} | {r['p95_s']:.2f} | {speed} | {r['vram_gb']:.1f} |"
        )
    return "\n".join(lines) + "\n"


def report(args) -> None:
    rows = [summarise(p) for p in sorted(Path(args.dir).glob("*.scored.jsonl"))]
    rows.sort(key=lambda r: -(r["valid_distinct_per_s"] or 1e9))
    print(table(rows))
    if args.json:
        Path(args.json).write_text(json.dumps(rows, indent=1))


def quick(args) -> None:
    """Events-only check of a model on the first items: validity, distinctness and speed in a
    minute, for tuning sampler settings without waiting for renders."""
    from . import models

    items = list(D.read_jsonl(Path(args.bench)))[: args.limit or 40]
    kwargs = json.loads(args.kwargs) if args.kwargs else {}
    repair = kwargs.pop("repair", False)
    model = models.load(args.model, **kwargs)
    tally = {"asked": 0, "evaluates": 0, "valid": 0, "distinct": 0, "valid_distinct": 0, "unknown": 0, "chars": 0}
    secs = 0.0
    fails: dict[str, int] = {}
    with EngineProcess(port=args.port, pages=2) as engine:
        if repair:
            model.check = lambda code: engine.events(code, cycles=1)
        for it in items:
            base = D.event_signature(engine.events(it["ablated"]).get("haps", []))
            t0 = time.monotonic()
            fills = model.infill(D.header(it["tags"]) + it["prefix"], it["suffix"], args.n)
            secs += time.monotonic() - t0
            seen: set[str] = set()
            for fill in fills:
                tally["asked"] += 1
                tally["chars"] += len(fill)
                new = bool(_norm(fill)) and _norm(fill) not in seen
                seen.add(_norm(fill))
                ev = engine.events(splice(it["prefix"], fill, it["suffix"])) if fill.strip() else {"ok": False, "stage": "empty", "error": ""}
                good = bool(ev.get("ok")) and not ev["unknownSounds"] and not ev.get("invalidEvents") and D.event_signature(ev["haps"]) != base
                if not ev.get("ok"):
                    key = f"{ev.get('stage')}: {re.sub(r'[0-9]+', 'N', str(ev.get('error')))[:50]}"
                    fails[key] = fails.get(key, 0) + 1
                tally["evaluates"] += bool(ev.get("ok"))
                tally["unknown"] += bool(ev.get("ok") and (ev["unknownSounds"] or ev.get("invalidEvents")))
                tally["valid"] += good
                tally["distinct"] += new
                tally["valid_distinct"] += good and new
    n = max(1, tally["asked"])
    print(json.dumps({"model": args.model, "kwargs": args.kwargs, "items": len(items), **{k: round(v / n, 3) for k, v in tally.items() if k not in ("asked", "chars")},
                      "mean_chars": round(tally["chars"] / n), "s_per_candidate": round(secs / n, 3), "valid_distinct_per_s": round(tally["valid_distinct"] / secs, 2),
                      "vram_gb": round(model.vram_peak_gb(), 1), "top_failures": sorted(fails.items(), key=lambda t: -t[1])[:4]}))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.bakeoff")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--model", required=True)
    g.add_argument("--n", type=int, default=4)
    g.add_argument("--limit", type=int)
    g.add_argument("--bench", default=str(BENCH))
    g.add_argument("--out")
    g.add_argument("--tag", help="file name stem when one model is run with several settings")
    g.add_argument("--kwargs", help="JSON keyword arguments for the adapter")
    g.add_argument("--no-header", action="store_true", help="do not prepend the @tag comment header")
    g.add_argument("--repair", action="store_true", help="let the model re-mask and rewrite fills the engine rejects")
    g.add_argument("--port", type=int, default=8771)
    s = sub.add_parser("score")
    s.add_argument("--model", required=True)
    s.add_argument("--tag")
    s.add_argument("--gen")
    s.add_argument("--out")
    s.add_argument("--bench", default=str(BENCH))
    s.add_argument("--port", type=int, default=8766)
    s.add_argument("--pages", type=int, default=4)
    q = sub.add_parser("quick")
    q.add_argument("--model", required=True)
    q.add_argument("--kwargs")
    q.add_argument("--n", type=int, default=4)
    q.add_argument("--limit", type=int, default=40)
    q.add_argument("--bench", default=str(BENCH))
    q.add_argument("--port", type=int, default=8769)
    r = sub.add_parser("report")
    r.add_argument("--dir", default=str(OUT))
    r.add_argument("--json")
    args = ap.parse_args(argv)
    {"generate": generate, "score": score, "report": report, "quick": quick}[args.cmd](args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
