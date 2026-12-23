"""Edits that the local model writes itself, for its own fine-tune (docs/kickoff-finetune-2.md, step 2).

The untuned model brings in functions that its guide leaves out when it is shown their cards. Here it
plays whole sessions that way, from an opening of its own, and its good edits become training rows in
which no card is shown: the adapter learns to do without them. Everything that ends up in a row is
the model's own text (openings, edits, notes, moods, instructions) or fixed text of `stream`.

    python -m evercycle.llamacpp serve                          # the untuned model, in another terminal
    python -m evercycle.harvest briefs --name NAME --n 40       # what the sessions are about, written by the model
    python -m evercycle.harvest write --name NAME               # the sessions; goes on where it stopped
    python -m evercycle.harvest measure --name NAME --watch     # how far each edit moved the sound; may run beside `write`
    python -m evercycle.harvest report --name NAME

A session is a run of `stream` without players and without waiting (runs/harvest/NAME/<session>/, the
same log). An edit is refused, and asked for again with the reason, on everything `stream` refuses and
on what a row must not teach: a layer it touched plays nothing, or every event is as it was; a layer
without a name, or one that is not a plain chain of calls (evercycle.calls), or one that packs several
parts into a `stack`, where Complexity does not count them. An opening is held to the same, and to a
tempo of 50 to 200 bpm (the writer takes setcpm for beats now and then). `measure` renders
both versions of each kept edit: under the floor of `travel` nobody hears the edit and it makes no row.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from . import calls as C
from . import judge as J
from . import reward as R
from .engine import EngineClient, EngineProcess
from .evolve import PROGRAM_SCHEMA, STYLES, Direction, parts, tidy
from .llamacpp import LlamaCpp
from .probe import read
from .stream import Deck, Stream, chain, checked, heard, touched

RUNS = J.PROJECT_DIR / "runs" / "harvest"
MOVES = ("append", "rewrite", "shorten", "add", "remove", "several", "header")
FLOOR = R.BANDS["step_floor"][0]  # of travel: a step that moves the sound by less is no step

OWN = ("plays nothing", "changes nothing: every event", "has no name", "one plain chain", "several parts")  # refusals that `stream` itself never gives
TEMPO = (50 / 240, 200 / 240)  # cycles a second

_STRINGS = {"type": "array", "items": {"type": "string"}}
STYLE_ASK = """\
Name {n} kinds of electronic music for live-coded sets: sub-genres and blends of two genres, each in two to four words, all different \
from each other and from these: {known}. Three of them are kinds of jungle or breakbeat."""
BRIEF_ASK = """\
Someone plays an endless set of {style} with a co-performer who edits the music's code while it runs. Write

- moods: 3 moods such a set could have, each in two to five words;
- instructions: 8 short orders the person calls out during the set, as they would type them in a hurry, each about what should be heard: \
some name a part, some a feeling, some ask for more, some for less, two of them ask to take something out. No code and no function names."""


def briefs(writer: Any, n: int, steps: int, rng: random.Random) -> list[dict[str, Any]]:
    """The sessions to play: a style and a mood each, and a direction for every step. The words are the
    model's (moods, instructions, the styles the project has no name for); the numbers are drawn."""
    def ask(text: str, schema: dict[str, Any]) -> dict[str, Any]:
        return writer.ask("brief", [J._text(text)], schema)["answer"]

    known = list(STYLES)
    own = ask(STYLE_ASK.format(n=12, known=", ".join(known)), J._object({"styles": _STRINGS}))["styles"]
    own = [s.strip().lower() for s in own if s.strip() and s.strip().lower() not in known]
    styles = ["dnb jungle ambient"] + known * 3 + own  # the first is the style of Alex's set of 22 Dec 2026
    styles = (styles + known * n)[:n]
    out, said = [], {}
    for i, style in enumerate(styles):
        if style not in said:
            said[style] = ask(BRIEF_ASK.format(style=style), J._object({"moods": _STRINGS, "instructions": _STRINGS}))
        moods, orders = ([t.strip() for t in said[style][k] if t.strip()] for k in ("moods", "instructions"))
        out.append({"id": f"s{i:02d}-" + re.sub(r"[^a-z0-9]+", "-", style.lower()).strip("-"), "style": style, "seed": rng.randrange(1 << 30),
                    "directions": plan(style, rng.choice([None, *moods[:3]]), orders, steps, rng)})
    return out


def plan(style: str, mood: str | None, orders: list[str], steps: int, rng: random.Random) -> list[dict[str, Any]]:
    """A direction for every step, as a listener moves the controls: Change every 5 steps, Complexity
    and Energy now and then, an instruction for three steps out of twelve."""
    out, change, energy, order = [], 0.5, None, None
    complexity = rng.choice([None, 8, 10, 12, 12, 15, 18, 20, 25])
    orders = rng.sample(orders, len(orders))
    for i in range(steps):
        if i % 5 == 0:
            change = rng.choices([0.2, 0.5, 0.8, 1.0], [25, 40, 20, 15])[0]
        if i and i % 12 == 0:
            energy = rng.choice([None, None, round(rng.uniform(0.1, 0.9), 1)])
            complexity = rng.choice([complexity, complexity, None, 8, 10, 12, 15, 20])
        if i % 12 == 5:
            order = orders.pop() if orders else None
        elif i % 12 == 8:
            order = None
        out.append(dict(style=style, mood=mood, change=change, energy=energy, complexity=complexity, instruction=order, updates=1.0))
    return out


class Harvest(Stream):
    """A session of `stream` that nobody hears: no waiting, no repair of the whole program (it leaves
    no edit), and an edit that does nothing goes back to the writer."""

    def __init__(self, engine: EngineClient, writer: Any, out: Path, brief: dict[str, Any], sounds: list[dict[str, Any]], cards: int = 3, say=print):
        self.plan = [Direction(**d) for d in brief["directions"]]
        super().__init__(engine, writer, out, self.plan[0], live=False, sounds=sounds, say=lambda line: None, sleep=lambda s: None, audible=False,  # `_made` asks after the shape of the layers
                         deck=Deck(engine, cards, rng=random.Random(brief["seed"])))
        self.tell, self.again = say, True

    def open(self, code: str | None = None) -> None:
        """An opening that later edits can stand on: `shapeless` finds nothing, every layer is heard."""
        for _ in range(3):
            answer = self._write("program", self._opening(self.plan[0]), PROGRAM_SCHEMA)
            code = tidy(answer["code"])
            for left in range(4, -1, -1):
                if not (failed := self._unfit(code)) or not left:
                    break
                self.tell(f"  {self.out.name} opening: {'; '.join(failed)}"[:160])
                code = self._repaired(code, failed)
            if not failed:
                break
        if failed:
            raise ValueError(f"no opening: {'; '.join(failed)}")
        self.key = answer["key"] if re.fullmatch(r"[A-G][#b]?:[a-z]+", answer.get("key", "")) else None
        super().open(code)

    def _unfit(self, code: str) -> list[str]:
        """Why a program is no opening for a harvest."""
        failed, cps = checked(self.engine, code)
        if failed := failed or shapeless(code, range(1, 99)):
            return failed
        if not TEMPO[0] <= (cps or 0) <= TEMPO[1]:
            return [f"the tempo is {(cps or 0) * 240:.0f} bpm: setcpm takes the beats a minute divided by 4, as in setcpm(128/4)"]
        head, layers = parts(code)
        return [f"layer {i} plays nothing" for i, text in enumerate(layers, 1) if not heard(self._events(f"{head}\n\n{text}\n"))]

    def _asked(self, d: Direction, again: str, untuned: bool) -> dict[str, Any]:
        """The writer leaves out the comment of a layer it rewrites about every second time: the layer keeps its name."""
        edit, layers = super()._asked(d, again, untuned), parts(self.code)[1]
        for ch in edit.get("changes") or []:
            text, k = str(ch.get("code") or "").strip(), ch.get("layer")
            if text.startswith("$:") and isinstance(k, int) and 0 < k <= len(layers) and layers[k - 1].startswith("//"):
                ch["code"] = layers[k - 1].splitlines()[0] + "\n" + text
        return edit

    def _made(self, edit: dict[str, Any], d: Direction) -> tuple[str | None, list[str], str, float | None]:
        code, failed, stage, cps = super()._made(edit, d)
        if failed or code is None:
            return code, failed, "refused" if stage == "engine" else stage, cps  # "engine" would send the program to the repair
        if odd := shapeless(code, [i for i, _, _ in touched(self.code, code)]):
            return code, odd, "shape", cps
        if idle := self.idle(self.code, code):
            return code, idle, "silent", cps
        return code, [], "", cps

    def play(self) -> int:
        """All steps of the brief, from where the log stops. Returns how many edits were kept."""
        n = self.resume() if (self.out / "state-00.js").exists() else 0
        if not n and not self.code:
            self.open()
        misses = 0
        while n < len(self.plan) and misses < 8:
            n += 1
            try:
                misses = 0 if self.step(n, self.plan[n - 1])["accepted"] else misses + 1
            except J.JudgeError as err:
                misses += 1
                self.tell(f"  {self.out.name} {n}: {err}"[:200])
        (self.out / "final.js").write_text(self.code)
        self.log.close()
        return len(self.notes)


def shapeless(code: str, which: Any) -> list[str]:
    """Why the layers of these numbers do not make good rows: no name, not one chain, several parts in one."""
    out = []
    for i, text in enumerate(parts(code)[1], 1):
        if i in which:
            got = C.split(text)
            if got is None:
                out.append(f"layer {i} is not one plain chain of calls under one line of comment")
            elif not got["name"]:
                out.append(f"layer {i} has no name: one line of comment above it says what it is")
            elif got["calls"][0]["fn"] in ("stack", "cat", "arrange") and ("(" in C.masked(got["calls"][0]["args"])):
                out.append(f"layer {i} holds several parts in a {got['calls'][0]['fn']}: a layer is one part, and another part is another layer")
    return out


def write(engine: EngineClient, writer: Any, folder: Path, workers: int, only: list[str] | None = None, say=print) -> None:
    todo = [b for b in json.loads((folder / "briefs.json").read_text()) if not (folder / b["id"] / "final.js").exists() and (not only or b["id"] in only)]
    sounds, t0 = engine.sounds(), time.monotonic()

    def one(b: dict[str, Any]) -> None:
        try:
            kept = Harvest(engine, writer, folder / b["id"], b, sounds, say=say).play()
            say(f"{b['id']}: {kept} edits kept of {len(b['directions'])} ({(time.monotonic() - t0) / 60:.0f} min)")
        except Exception as err:  # one session that cannot start is not the end of the others
            say(f"{b['id']}: {type(err).__name__}: {err}"[:300])

    with ThreadPoolExecutor(max(workers, 1)) as pool:
        list(pool.map(one, todo))


# --------------------------------------------------------------------------------- what the edits did


def move(before: str, after: str) -> str:
    """What kind of edit it is: one of MOVES. `append` only adds calls at the end of one layer."""
    (head_a, a), (head_b, b) = parts(before), parts(after)
    changed = touched(before, after)
    gone = len(a) - (len(b) - sum(was is None for _, _, was in changed))
    if not changed and not gone:
        return "header"
    if len(changed) + gone > 1:
        return "several"
    if gone:
        return "remove"
    _, text, was = changed[0]
    if was is None:
        return "add"
    x, y = (" ".join(t.rstrip("; \n").split()) for t in (was, text))
    return "append" if y.startswith(x) else "shorten" if chain(text) < chain(was) else "rewrite"


def edits(folder: Path) -> list[dict[str, Any]]:
    """Every edit the sessions of a harvest kept, with its session and its kind."""
    out = []
    for log in sorted(folder.glob("*/steps.jsonl")):
        for r in read(log):
            if r.get("step") and r.get("accepted"):
                out.append({"session": log.parent.name, "move": move(r["prev_code"], r["code"]), **r})
    return out


def measure(engine: EngineClient, folder: Path, workers: int, batch: int = 10, say=print) -> int:
    """Render both versions of every kept edit that moved.jsonl does not have yet. Returns how many were done."""
    from . import audio as A
    from .travel import describe_all

    out = folder / "moved.jsonl"
    done = {(r["session"], r["step"]) for r in read(out)}
    todo = [e for e in edits(folder) if (e["session"], e["step"]) not in done]
    maps: dict[str, Any] = {}
    for i in range(0, len(todo), batch):
        part = todo[i:i + batch]
        need = [c for e in part for c in (e["prev_code"], e["code"])]
        maps = {c: m for c, m in maps.items() if c in need}  # the last version of a batch is the first of the next
        maps |= describe_all(engine, [c for c in need if c not in maps], workers=workers)
        with out.open("a") as log:
            for e in part:
                a, b = maps.get(e["prev_code"]), maps.get(e["code"])
                log.write(json.dumps({"session": e["session"], "step": e["step"], "distance": None if a is None or b is None else round(A.distance(a, b), 5)}) + "\n")
        say(f"  measured {i + len(part)} of {len(todo)}")
    return len(todo)


def good(folder: Path) -> list[dict[str, Any]]:
    """The edits that may become rows: kept in their session and heard as a change."""
    far = {(r["session"], r["step"]): r["distance"] for r in read(folder / "moved.jsonl")}
    return [{**e, "distance": d} for e in edits(folder) if (d := far.get((e["session"], e["step"]))) is not None and d >= FLOOR]


def report(folder: Path) -> str:
    logs = {p.parent.name: [r for r in read(p) if r.get("step")] for p in sorted(folder.glob("*/steps.jsonl"))}
    steps = [r for rs in logs.values() for r in rs]
    kept, fine, moved = edits(folder), good(folder), read(folder / "moved.jsonl")
    ds = [r["distance"] for r in moved if r["distance"] is not None]
    second = [r for r in steps if r["accepted"] and len(r.get("tries") or []) > 1]
    lines = [f"{len(logs)} sessions, {len(steps)} steps, {len(kept)} edits kept by their session ({len(second)} of them after a refusal), {sum(r.get('seconds', 0) for r in steps) / max(len(steps), 1):.1f} s of the writer a step",
             f"measured {len(moved)}: {sum(r['distance'] is None for r in moved)} did not render, {sum(d < FLOOR for d in ds)} under the floor of {FLOOR}; {len(fine)} may become rows",
             "moves, all kept: " + ", ".join(f"{k} {v}" for k, v in Counter(e["move"] for e in kept).most_common()),
             "moves, usable:   " + ", ".join(f"{k} {v}" for k, v in Counter(e["move"] for e in fine).most_common()),
             "refusals: " + ", ".join(f"{k} {v}" for k, v in Counter(why(t["failed"][0]) for r in steps for t in r.get("tries") or [] if t["failed"]).most_common(12))]
    return "\n".join(lines)


def why(failed: str) -> str:
    """A refusal without its particulars, for counting."""
    for words, name in (("plays nothing", "plays nothing"), ("has no name", "no name"), ("one plain chain", "not one chain"), ("several parts", "several parts"), ("changes nothing", "no effect"), ("would chain", "too many calls"), ("characters", "too long"),
                        ("layers, more", "too many layers"), ("events a cycle", "too many events"), ("unknown sounds", "unknown sound"), ("unknown name", "unknown name"),
                        ("is not a function", "not a function"), ("mini]", "mini-notation"), ("syntax", "syntax"), ("chained", "too many calls"), ("edit:", "malformed edit")):
        if words in failed:
            return name
    return failed[:40]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.harvest", description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["briefs", "write", "measure", "report"])
    ap.add_argument("--name", required=True, help="folder under runs/harvest/")
    ap.add_argument("--writer", help="llamacpp:URL, when the server is not on the usual port")
    ap.add_argument("--n", type=int, default=40, help="briefs: sessions")
    ap.add_argument("--steps", type=int, default=36, help="briefs: edits asked for in a session")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=1, help="write: sessions at a time (the server's -np); measure: renders at a time")
    ap.add_argument("--only", help="write: session names separated by commas")
    ap.add_argument("--watch", action="store_true", help="measure: go on until every session is written")
    ap.add_argument("--port", type=int, help="engine port (8774 to write, 8775 to measure)")
    a = ap.parse_args(argv)
    folder = RUNS / a.name
    if a.cmd == "report":
        print(report(folder))
        return 0
    if a.cmd == "measure":
        with EngineProcess(port=a.port or 8775, pages=a.workers, timeout_s=120) as engine:
            while True:
                left = [b for b in json.loads((folder / "briefs.json").read_text()) if not (folder / b["id"] / "final.js").exists()]
                measure(engine, folder, a.workers)
                if not a.watch or not left:
                    break
                time.sleep(30)
        print(report(folder))
        return 0
    writer = LlamaCpp((a.writer or "").partition(":")[2] or None, effort="none")
    writer.about()
    if writer.strength:
        ap.error("the server applies an adapter: these edits have to be the untuned model's (serve without --lora)")
    if a.cmd == "briefs":
        if (folder / "briefs.json").exists():
            ap.error(f"{folder}/briefs.json is there already")
        got = briefs(writer, a.n, a.steps, random.Random(a.seed))
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "briefs.json").write_text(json.dumps(got, indent=1, ensure_ascii=False))
        print("\n".join(f"{b['id']}: {b['directions'][0]['mood']}" for b in got))
        return 0
    with EngineProcess(port=a.port or 8774, pages=max(a.workers, 1), timeout_s=60) as engine:
        write(engine, writer, folder, a.workers, a.only.split(",") if a.only else None)
    print(report(folder))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
