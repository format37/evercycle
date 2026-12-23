"""What a writer knows of the documented Strudel functions (docs/kickoff-finetune.md).

Every function card of data/docs/strudel/functions that has an example and a description gives
two questions, built from the card with no model involved:

    name   write a pattern that uses the function `X`              does it know the call?
    desc   write a pattern that does <the card's description>      does it recall X from what X does?

Each is asked bare and with the guide of `stream` in front (`gname`, `gdesc`), which is how the
writer works in a set. An answer is evaluated in the engine, never here, and searched for the
function's name or a synonym outside its strings: `plays` (it evaluates and gives events) and
`uses`. A function is passed when at least half of the samples do both. That is the upper bound
of knowing: a call that plays is not shown to be a sensible one.

    python -m evercycle.probe run --writer ollama:MODEL --name before [--samples 3] [--arms gname,gdesc]
    python -m evercycle.probe report runs/probe/before.jsonl [runs/probe/after.jsonl]
    python -m evercycle.probe used runs/stream/SESSION...     # the documented functions a session's edits brought in
"""

from __future__ import annotations

import argparse
import json
import re
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import judge as J
from .engine import EngineClient, EngineProcess
from .evolve import GUIDE, guide
from .llamacpp import LlamaCpp, Unreachable
from .ollama import Ollama

CARDS = J.PROJECT_DIR / "data" / "docs" / "strudel" / "functions"
OUT = J.PROJECT_DIR / "runs" / "probe"
SKIP_TAGS = {"external_io", "internals", "internal", "midi", "visualization", "superdirt"}  # not what a writer of music calls
ARMS = ("gname", "gdesc", "name", "desc")
SYSTEM = ("You write code for Strudel (strudel.cc), the JavaScript live-coding language for music. "
          "Use only functions and sounds that exist in Strudel.")
SHAPE = " One expression, at most 200 characters, no comments."
SCHEMA = J._object({"code": {"type": "string"}})
_WORD = r"(?<![A-Za-z0-9_$])%s(?![A-Za-z0-9_$])"


@dataclass
class Card:
    name: str
    synonyms: list[str] = field(default_factory=list)
    tags: set[str] = field(default_factory=set)
    desc: str = ""
    params: str = ""
    examples: list[str] = field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return [self.name] + self.synonyms

    @property
    def eligible(self) -> bool:
        return bool(self.examples) and len(self.desc) >= 25 and not (self.tags & SKIP_TAGS)


def card(path: Path) -> Card:
    text = path.read_text()
    syn, tags = re.search(r"^Synonyms: (.*)$", text, re.M), re.search(r"^Tags: (.*)$", text, re.M)
    body = re.sub(r"^(Synonyms|Tags): .*$", "", text.split("\n", 1)[1], flags=re.M)
    desc, _, rest = re.split(r"(^Parameters:|```js)", body, maxsplit=1, flags=re.M)[:3] if re.search(r"^Parameters:|```js", body, re.M) else (body, "", "")
    params = rest.split("```js", 1)[0] if _ == "Parameters:" else ""
    return Card(path.stem, [s.strip() for s in syn.group(1).split(",")] if syn else [], {t.strip() for t in tags.group(1).split(",")} if tags else set(),
                re.sub(r"\*\*", "", " ".join(desc.split())), "\n".join(line.strip() for line in params.splitlines() if line.strip()),
                [e.strip() for e in re.findall(r"```js\n(.*?)```", text, re.S)])


def cards(root: Path = CARDS) -> dict[str, Card]:
    return {p.stem: card(p) for p in sorted(root.glob("*.md"))}


def bare(code: str) -> str:
    """The code without its string literals and comments: a name counts only where it is called or passed."""
    return re.sub(r"//[^\n]*|/\*.*?\*/", "", re.sub(r"\"[^\"\n]*\"|'[^'\n]*'|`[^`]*`", '""', code), flags=re.S)


def uses(code: str, names: list[str]) -> bool:
    b = bare(code)
    return any(re.search(_WORD % re.escape(n), b) for n in names)


def blanked(c: Card) -> str:
    """The card's description with the function's own names blanked."""
    text = c.desc
    for n in sorted(c.names, key=len, reverse=True):
        text = re.sub(_WORD % re.escape(n), "___", text)
    return text


def questions(c: Card) -> dict[str, str]:
    return {"name": f"Write one short Strudel pattern that uses the function `{c.name}` and makes sound." + SHAPE,
            "desc": f"Write one short Strudel pattern that makes sound and does this: {blanked(c)}" + SHAPE}


def judged(engine: EngineClient, code: str, cycles: int = 2) -> dict[str, Any]:
    """What the engine says of one answer."""
    if not code.strip():
        return {"ok": False, "error": "no answer", "haps": 0, "unknown": [], "digest": None}
    try:
        ev = engine.events(code, cycles=cycles)
    except Exception as err:  # the engine's own failure, not the program's
        return {"ok": False, "error": f"engine: {err}"[:200], "haps": 0, "unknown": [], "digest": None}
    return {"ok": bool(ev.get("ok")), "error": None if ev.get("ok") else f"{ev.get('stage') or 'eval'}: {ev.get('error')}"[:200],
            "haps": len(ev.get("haps") or []), "unknown": (ev.get("unknownSounds") or [])[:5], "digest": ev.get("digest")}


def plays(r: dict[str, Any]) -> bool:
    return bool(r["ok"] and r["haps"])


def writer_of(spec: str, effort: str) -> Any:
    if spec.startswith("ollama:"):
        return Ollama(spec[7:], effort=effort, ctx=16384, max_output_tokens=3000 if effort != "none" else 400)
    if spec.split(":", 1)[0] == "llamacpp":
        return LlamaCpp(spec.partition(":")[2] or None, effort=effort, max_output_tokens=3000 if effort != "none" else 400)
    if spec == "astra":
        return J.Judge(effort="low" if effort == "none" else effort)
    raise ValueError(f"--writer is astra, ollama:MODEL or llamacpp[:URL], not {spec}")


def read(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


def run(out: Path, writer: Any, engine: EngineClient, arms: list[str], samples: int, only: list[str] | None = None, say=print,
        workers: int = 1) -> list[dict[str, Any]]:
    """Ask every eligible card `samples` times in each arm, `workers` at a time; goes on where the file stops."""
    rows = read(out)
    done = {(r["name"], r["arm"], r["sample"]) for r in rows}
    prefix = guide(engine.sounds())
    todo = [c for c in cards().values() if c.eligible and (not only or c.name in only)]
    left = [(c, arm, k) for c in todo for arm in arms for k in range(samples) if (c.name, arm, k) not in done]
    out.parent.mkdir(parents=True, exist_ok=True)
    lock, n, gone = threading.Lock(), [0], threading.Event()

    def one(item: tuple[Card, str, int]) -> None:
        c, arm, k = item
        if gone.is_set():
            return
        t0 = time.monotonic()
        try:
            res = writer.ask("probe", [J._text(questions(c)[arm.lstrip("g")])], SCHEMA, instructions=SYSTEM, prefix=prefix if arm.startswith("g") else None)
            code = str(res["answer"].get("code", ""))
        except Unreachable:  # not an answer that failed: the run stops and goes on where it stopped
            gone.set()
            return
        except J.JudgeError as err:
            code = ""
            say(f"   {c.name} {arm}: {err}"[:160])
        rec = {"name": c.name, "arm": arm, "sample": k, "code": code, **judged(engine, code), "uses": uses(code, c.names),
               "seconds": round(time.monotonic() - t0, 1), "writer": getattr(writer, "spec", "astra")}
        with lock:
            rows.append(rec)
            log.write(json.dumps(rec) + "\n")
            log.flush()
            n[0] += 1
            if n[0] % 200 == 0:
                say(f"  {n[0]} of {len(left)} answers")

    with out.open("a") as log, ThreadPoolExecutor(max(workers, 1)) as pool:
        list(pool.map(one, left))
    if gone.is_set():
        raise J.JudgeError(f"the writer's server is gone after {n[0]} of {len(left)} answers: start it and run this again")
    return rows


def status(rows: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    """For each function and arm, the share of samples that play and use it."""
    by: dict[tuple[str, str], list[bool]] = defaultdict(list)
    for r in rows:
        by[(r["name"], r["arm"])].append(plays(r) and r["uses"])
    out: dict[str, dict[str, float]] = defaultdict(dict)
    for (name, arm), hits in by.items():
        out[name][arm] = sum(hits) / len(hits)
    return dict(out)


def passed(st: dict[str, float], arm: str) -> bool | None:
    return None if arm not in st else st[arm] >= 0.5


def summary(rows: list[dict[str, Any]]) -> str:
    st = status(rows)
    lines = [f"{'arm':6s} {'functions':>9s} {'passed':>7s} {'answers':>8s} {'play':>6s} {'use':>6s} {'both':>6s}"]
    for arm in ARMS:
        rs = [r for r in rows if r["arm"] == arm]
        if not rs:
            continue
        n = [passed(s, arm) for s in st.values() if arm in s]
        lines.append(f"{arm:6s} {len(n):9d} {sum(n):7d} {len(rs):8d} {sum(map(plays, rs)):6d} {sum(r['uses'] for r in rs):6d} {sum(plays(r) and r['uses'] for r in rs):6d}")
    return "\n".join(lines)


def report(paths: list[Path]) -> str:
    runs = [read(p) for p in paths]
    text = "\n\n".join(f"{p}\n{summary(rows)}" for p, rows in zip(paths, runs))
    if len(runs) == 2:  # before and after: which functions were gained and which lost
        a, b = status(runs[0]), status(runs[1])
        for arm in ARMS:
            both = [n for n in a if n in b and arm in a[n] and arm in b[n]]
            if both:
                gained = sorted(n for n in both if not passed(a[n], arm) and passed(b[n], arm))
                lost = sorted(n for n in both if passed(a[n], arm) and not passed(b[n], arm))
                text += f"\n\n{arm}: {len(gained)} gained, {len(lost)} lost of {len(both)}\n  gained: {', '.join(gained)}\n  lost: {', '.join(lost)}"
    return text


def called(code: str, names: dict[str, str]) -> set[str]:
    """The documented functions a program names outside its strings, a synonym as its function."""
    return {names[w] for w in set(re.findall(r"[A-Za-z_$][A-Za-z0-9_$]*", bare(code))) if w in names}


def in_guide(c: Card) -> bool:
    """Whether the guide of `stream` names the function."""
    return any(re.search(_WORD % re.escape(name), GUIDE) for name in c.names)


def used(run: Path, lib: dict[str, Card] | None = None) -> dict[str, Any]:
    """What the edits of a logged session (`stream` or `evolve`) did with the documented functions:
    which they brought into the program, how many of them the engine rejected for good, and how many
    it rejected at first (`sent_back`: None for a session logged before 22 Dec, which did not say)."""
    lib = lib if lib is not None else cards()
    names = {n: c.name for c in lib.values() for n in c.names}
    recs = [r for r in read(run / "steps.jsonl" if run.is_dir() else run) if r.get("step") and "prev_code" in r]
    kept = [r for r in recs if r.get("accepted")]
    brought = Counter(n for r in kept for n in called(r["code"], names) - called(r["prev_code"], names))
    told = [r["sent_back"] for r in recs if "sent_back" in r]
    taken = Counter(n for r in kept for n in (called(r["code"], names) - called(r["prev_code"], names)) & set(r.get("cards") or []))
    row = longest = 0
    for r in recs:
        row = 0 if r.get("accepted") else row + 1
        longest = max(longest, row)
    tried = [r["tries"] for r in recs if r.get("tries")]  # logged since 22 Dec, step 1 of docs/kickoff-finetune-2.md
    return {"edits": len(recs), "rejected": len(recs) - len(kept), "in_a_row": longest, "first": sum(not t[0]["failed"] for t in tried) if tried else None,
            "outside": sorted(n for n in brought if n in lib and not in_guide(lib[n])), "sent_back": sum(map(bool, told)) if told else None, "brought": dict(brought.most_common()),
            "shown": len({n for r in recs for n in r.get("cards") or []}), "taken": dict(taken.most_common()),
            "in_all": len(set().union(*[called(r["code"], names) for r in kept])) if kept else 0}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.probe", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="ask a writer about every documented function")
    r.add_argument("--writer", required=True, help="ollama:MODEL or llamacpp[:URL] (free), or astra (paid)")
    r.add_argument("--name", required=True, help="the run is written to runs/probe/NAME.jsonl; an existing one is continued")
    r.add_argument("--samples", type=int, default=3)
    r.add_argument("--arms", default="gname,gdesc", help="of " + ",".join(ARMS))
    r.add_argument("--effort", default="none", help="the thinking level of a local writer")
    r.add_argument("--only", help="function names separated by commas")
    r.add_argument("--port", type=int, default=8771, help="engine port (started if not already running)")
    r.add_argument("--workers", type=int, default=1, help="questions at a time (the server's --slots)")
    p = sub.add_parser("report", help="the table of one run, or what changed between two")
    p.add_argument("runs", nargs="+", type=Path)
    u = sub.add_parser("used", help="the documented functions the edits of logged sessions brought in")
    u.add_argument("runs", nargs="+", type=Path)
    args = ap.parse_args(argv)
    if args.cmd == "report":
        print(report(args.runs))
        return 0
    if args.cmd == "used":
        for run_dir in args.runs:
            got = used(run_dir)
            per = 100 * len(got["brought"]) / got["edits"] if got["edits"] else 0.0
            print(f"{run_dir}: {got['edits']} edits, {got['rejected']} rejected (at most {got['in_a_row']} in a row), "
                  + (f"{got['first']} played as first written, " if got["first"] is not None else "")
                  + ("sent back not logged" if got["sent_back"] is None else f"{got['sent_back']} sent back to the writer") + f"; {got['in_all']} documented functions in its versions, "
                  f"{len(got['brought'])} brought in by an edit ({per:.0f} for 100 edits), {len(got['outside'])} of them not in the guide{' (' + ', '.join(got['outside']) + ')' if got['outside'] else ''}: {', '.join(got['brought'])}"
                  + (f"; of {got['shown']} cards shown, {len(got['taken'])} taken: {', '.join(got['taken'])}" if got["shown"] else ""))
        return 0
    arms = [a for a in args.arms.split(",") if a]
    if set(arms) - set(ARMS):
        ap.error(f"--arms are of {', '.join(ARMS)}")
    writer = writer_of(args.writer, args.effort)
    out = OUT / f"{args.name}.jsonl"
    with EngineProcess(port=args.port, pages=2) as engine:
        rows = run(out, writer, engine, arms, args.samples, args.only.split(",") if args.only else None, workers=args.workers)
    print(summary(rows))
    print(f"written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
