"""The dataset of the second fine-tune (docs/kickoff-finetune-2.md, step 3), in data/qa2/.

    python -m evercycle.qa2 notes --harvest NAME     # notes for the edits that are turned round, by the untuned local model
    python -m evercycle.qa2 follows --harvest NAME   # which edits did what their instruction asked, by the same model
    python -m evercycle.qa2 build --harvest NAME     # the rows; needs the engine, no model
    python -m evercycle.qa2 show --n 20              # rows to read before training

Rows (train.jsonl, val.jsonl), all as chat messages; each kind is also in a file of its own:
  questions  what a function does and how it is called: the rows of the first dataset (questions by
             an OpenAI model, answers from the documentation). The only text of OpenAI's in here.
  edits      a request of `stream` as it was in a session of evercycle.harvest, but without the function
             cards the writer saw, and the edit it made, as calls (evercycle.calls)
  recovery   the same request with the refused edit and the reason under it, and the edit that played

The requests are built again from the log, because a row must not do what its own request forbids:
the size asked for is the size the edit had, and an edit that breaks another line of its request
(it adds to a layer that is full, or to a program that is) is left out. Edits that only add calls at
the end of a layer are at most a fifth. An added layer turned round is a removed one.
"""

from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from . import calls as C
from . import harvest as H
from . import judge as J
from .engine import EngineClient, EngineProcess
from .evolve import Direction, apply, parts, tidy
from .ollama import tokens
from .probe import judged, read
from .qa import DIR as FIRST
from .qa import jsonl
from .stream import CALLS_FORM, GOAL_CHARS, LONG_CHAIN, Stream, chain, touched

DIR = J.PROJECT_DIR / "data" / "qa2"
MAX_SEQ, MARKS = 2048, 24  # what the trainer takes (--max-seq), less the marks of the chat template
TOKENIZER = J.PROJECT_DIR / "models" / "qwen4-strudel" / "adapter" / "tokenizer.json"  # of Qwen4, saved with the first adapter
APPENDS, TURNED = 0.2, 0.12  # the largest share of edits that only append, and of added layers turned round

NOTE_ASK = """\
A live coder removes one layer from the running program, and logs every edit in a few words. The last notes of the log: {notes}.

The layer that is taken out:

{layer}

Write the note for its removal: what goes, by its name, and what that does to the music, in at most twelve words."""


# The harvest's notes often say what the engine said ("drop delay to fit 12 calls", "fix chain to 12"). The log of a set
# names what is heard.
_REFUSAL = re.compile(r"\bfix(ed|es|ing)?\b|\bto (fit|stay)\b|\bfits?\b[^,;]*\d|\b\d+[- ]?(call|chain)s?\b|\b(call|chain) (limit|count)\b|\bless critical\b|\bleast critical\b", re.I)


def heard(note: str) -> str:
    """A note without its clauses about a refusal; empty when nothing else is in it."""
    note = re.sub(r"\s*\([^()]*\)", lambda m: "" if _REFUSAL.search(m[0]) else m[0], note)
    bits = re.split(r"(,\s+|;\s+|\.\s+|\s+[—–-]\s+)", note)
    out = ""
    for i in range(0, len(bits), 2):
        if not _REFUSAL.search(bits[i]):
            out += (bits[i - 1] if out else "") + bits[i]
    return out.strip()


def counter() -> Any:
    """How many tokens a text is for Qwen4; the estimate of ollama.tokens (a sixth too many) where its tokenizer is not at hand."""
    if not TOKENIZER.exists():
        return tokens
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(TOKENIZER))
    return lambda text: len(tok.encode(text, add_special_tokens=False).ids)

FOLLOWS_ASK = """\
Someone who steers a live-coded set called out: "{instruction}"

The program that played (Strudel code, one part in each `$:` layer):

{program}

The next edit replaced this:

{was}

with this:

{now}

Does the edit do what was called out, so that the person hears it as the answer to their words? An edit of another part, or in another \
direction, does not, however good it is. Say why in one short sentence, then decide."""


# ----------------------------------------------------------------------------------------- the log


def sessions(folder: Path) -> dict[str, list[dict[str, Any]]]:
    """Every step of every session, with the notes, the last failure and the key its request had."""
    out = {}
    for log in sorted(folder.glob("*/steps.jsonl")):
        notes, failure, key, steps = [], None, None, []
        for r in read(log):
            if not r.get("step"):
                key = r.get("key") or key
                continue
            steps.append({**r, "session": log.parent.name, "notes": list(notes), "last_failure": failure, "key": key})
            if r["accepted"]:
                notes.append(heard(r["note"]) or r["note"])
                failure = None
            else:
                failure = f"{r['note']}: {'; '.join(r['failed']) or 'no change'}"[:300]
        out[log.parent.name] = steps
    return out


def asked_for(before: str, after: str) -> float:
    """The value of Change whose line of the request (`Direction.edit_size`) describes the edit."""
    kind, pairs = H.move(before, after), touched(before, after)
    if kind == "several":
        n = len(pairs) + max(0, len(parts(before)[1]) - (len(parts(after)[1]) - sum(w is None for _, _, w in pairs)))
        return 0.8 if n == 2 else 1.0
    if kind in ("add", "remove", "header") or not pairs or pairs[0][2] is None:
        return 0.5
    a, b = C.split(pairs[0][2]), C.split(pairs[0][1])
    if a is None or b is None:
        return 0.5
    x, y = ([(c["fn"], " ".join(c["args"].split())) for c in s["calls"]] for s in (a, b))
    gone, come = sum((Counter(x) - Counter(y)).values()), sum((Counter(y) - Counter(x)).values())
    return 0.2 if max(gone, come) <= 1 else 0.5


def request(code: str, notes: list[str], failure: str | None, key: str | None, d: Direction) -> str:
    return Stream._request(SimpleNamespace(code=code, notes=notes, last_failure=failure, key=key, shown=[]), d, form="calls")


def forbidden(before: str, after: str, complexity: int | None) -> str | None:
    """Which line of its own request about the size of the program (`stream.room`) an edit breaks."""
    if len(before) > GOAL_CHARS and len(after) >= len(before):
        return "a program that is too long gets no shorter"
    if len(before) > GOAL_CHARS - 300 and len(after) > len(before) + 40:
        return "a full program gets longer"
    for _, text, was in touched(before, after):
        if complexity is None and was and chain(was) >= LONG_CHAIN and chain(text) > chain(was):
            return "a long layer gets longer"
    return None


# ------------------------------------------------------------------------------------------ the rows


def answer(note: str, changes: list[dict[str, Any]]) -> str:
    return json.dumps({"edits": [{"note": note, "changes": changes}]}, ensure_ascii=False)


def row(kind: str, step: dict[str, Any], before: str, after: str, ask: str, note: str, code_changes: list[dict[str, Any]], move: str) -> dict[str, Any] | None:
    """A row whose answer gives `after`, or None when a layer of the edit does not split."""
    changes = C.to_calls(code_changes)
    if not note or changes is None:
        return None
    return {"kind": kind, "session": step["session"], "step": step["step"], "move": move, "question": ask, "answer": answer(note, changes), "before": before, "after": after,
            "changes": changes}


def edit_rows(step: dict[str, Any], follows: bool | None = None) -> tuple[list[dict[str, Any]], str | None]:
    """The rows of one good edit: the edit as the answer to its plain request, and when it came after a
    refusal that `stream` gives as well, the recovery. An edit that does not do what its instruction
    asked (`follows` is not True) answers the request without the instruction."""
    before, after, tries = step["prev_code"], step["code"], step["tries"]
    d = Direction(**{**step["direction"], "change": asked_for(before, after), **({} if follows else {"instruction": None})})
    if why := forbidden(before, after, d.complexity):
        return [], why
    ask, move, last = request(before, step["notes"], step["last_failure"], step["key"], d), H.move(before, after), tries[-1]
    if last["kind"] != "edit":
        return [], "repaired as a whole program"
    note = heard(last["note"])
    if not note:
        return [], "the note is about a refusal"
    first = row("edit", step, before, after, ask, note, last["changes"], move)
    if first is None:
        return [], "a layer does not split"
    out = [first]
    if last.get("again") and not any(r in " ".join(tries[-2]["failed"]) for r in H.OWN):
        out += [row("recovery", step, before, after, ask + last["again"], note, last["changes"], move)]
    return out, None


def turned(step: dict[str, Any], note: str) -> dict[str, Any] | None:
    """An edit that added one layer, turned round: the program with it, and its removal."""
    before, after = step["code"], step["prev_code"]
    k = next(i for i, _, was in touched(after, before) if was is None)
    d = Direction(**{**step["direction"], "change": 0.5, "instruction": None})  # the instruction asked for the opposite, or for something else
    if forbidden(before, after, d.complexity):
        return None
    return row("edit", step, before, after, request(before, step["notes"] + [heard(step["note"]) or step["note"]], None, step["key"], d), note, [{"layer": k, "code": ""}], "remove")


def balanced(rows: list[dict[str, Any]], rng: random.Random) -> list[dict[str, Any]]:
    """The edits with those that only append cut down to APPENDS of all."""
    ends = [r for r in rows if r["move"] == "append"]
    rest = [r for r in rows if r["move"] != "append"]
    most = int(APPENDS / (1 - APPENDS) * len(rest))
    return rest + (rng.sample(ends, most) if len(ends) > most else ends)


def same(engine: EngineClient, r: dict[str, Any]) -> bool:
    """Whether the answer, applied to the program of its request, plays what the session played."""
    try:
        code = apply(r["before"], C.to_changes(r["changes"], parts(r["before"])[0]))
    except (ValueError, KeyError, TypeError):
        return False
    if code == tidy(r["after"]):  # most often to the letter
        return True
    x, y = judged(engine, code, cycles=4), judged(engine, tidy(r["after"]), cycles=4)
    return bool(x["ok"]) and x["digest"] == y["digest"]


def messages(r: dict[str, Any]) -> dict[str, Any]:
    return {"messages": [{"role": "user", "content": r["question"]}, {"role": "assistant", "content": r["answer"]}],
            **{k: r[k] for k in ("kind", "session", "step", "move", "function") if k in r}}


def usable(folder: Path) -> list[dict[str, Any]]:
    """Good edits of the harvest (heard, kept) with what their request held."""
    fine = {(e["session"], e["step"]) for e in H.good(folder)}
    return [s for steps in sessions(folder).values() for s in steps if (s["session"], s["step"]) in fine]


def build(engine: EngineClient, folder: Path, held: list[str], rng: random.Random, workers: int = 4, max_seq: int = MAX_SEQ, say=print) -> dict[str, list[dict[str, Any]]]:
    notes = {(n["session"], n["step"]): n["note"] for n in read(folder / "removals.jsonl")}
    follows = {(f["session"], f["step"]): f["follows"] for f in read(folder / "follows.jsonl")}
    left_out: Counter[str] = Counter()
    count = counter()
    out: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for s in usable(folder):
        rows, why = edit_rows(s, follows.get((s["session"], s["step"])))
        if why:
            left_out[why] += 1
        if (s["session"], s["step"]) in notes and (r := turned(s, notes[(s["session"], s["step"])])):
            rows = rows + [r]
        for r in rows:
            r["tokens"] = count(r["question"] + r["answer"])
            if r["tokens"] > max_seq - MARKS:
                left_out["longer than the trainer takes"] += 1
            else:
                out["held" if s["session"] in held else r["kind"]].append(r)
    every = [r for rows in out.values() for r in rows]
    pair = lambda r: (r["before"], r["after"], json.dumps(r["changes"]))
    once = {pair(r): r for r in every}  # an edit and its recovery have one answer
    with ThreadPoolExecutor(workers) as pool:
        good = dict(zip(once, pool.map(lambda r: same(engine, r), once.values())))
    plays = {id(r): good[pair(r)] for r in every}
    left_out["the calls play something else"] = sum(not ok for ok in plays.values())
    out = defaultdict(list, {k: [r for r in rows if plays[id(r)]] for k, rows in out.items()})
    n = len(out["edit"])
    out["edit"] = balanced(out["edit"], rng)
    left_out["only append, over the share"] = n - len(out["edit"])
    say("left out: " + ", ".join(f"{k} {v}" for k, v in left_out.most_common() if v))
    return out


def write(out: dict[str, list[dict[str, Any]]], d: Path, first: Path, rng: random.Random, say=print) -> None:
    old = [json.loads(line) for f in ("train", "val") for line in (first / f"{f}.jsonl").read_text().splitlines()]
    n_val = len((first / "val.jsonl").read_text().splitlines())
    asked, val = [r for r in old[: len(old) - n_val] if r["kind"] in ("effect", "named")], old[len(old) - n_val:]
    jsonl(d / "questions.jsonl", asked)
    for kind in ("edit", "recovery"):
        jsonl(d / f"{kind}s.jsonl".replace("recoverys", "recovery"), [messages(r) for r in out[kind]])
    train = asked + [messages(r) for r in out["edit"] + out["recovery"]]
    rng.shuffle(train)
    jsonl(d / "train.jsonl", train)
    jsonl(d / "val.jsonl", val + [messages(r) for r in out["held"]])
    say(f"train {len(train)}: questions {len(asked)}, edits {len(out['edit'])} ({', '.join(f'{k} {v}' for k, v in Counter(r['move'] for r in out['edit']).most_common())}), "
        f"recovery {len(out['recovery'])}; val: {len(val)} questions, {len(out['held'])} rows of held-out sessions. Written to {d}")


def write_follows(writer: Any, folder: Path, say=print) -> None:
    """Whether each good edit that had an instruction does what it asked, by the untuned model. It only
    sorts: nothing it says here goes into a row."""
    done = {(f["session"], f["step"]) for f in read(folder / "follows.jsonl")}
    todo = [s for s in usable(folder) if s["direction"].get("instruction") and (s["session"], s["step"]) not in done]
    for s in todo:
        pairs = touched(s["prev_code"], s["code"])
        was = [w for _, _, w in pairs if w] + [t for t in parts(s["prev_code"])[1] if t not in parts(s["code"])[1] and t not in [w for _, _, w in pairs]]
        ask = FOLLOWS_ASK.format(instruction=s["direction"]["instruction"], program=s["prev_code"].strip(), was="\n\n".join(was) or "(nothing: a layer was added)",
                                 now="\n\n".join(t for _, t, _ in pairs) or "(nothing: the layer was removed)")
        got = writer.ask("follows", [J._text(ask)], J._object({"why": {"type": "string"}, "follows": {"type": "boolean"}}), strength=0.0)["answer"]
        with (folder / "follows.jsonl").open("a") as log:
            log.write(json.dumps({"session": s["session"], "step": s["step"], "instruction": s["direction"]["instruction"], "note": s["note"], **got}, ensure_ascii=False) + "\n")
    rows = read(folder / "follows.jsonl")
    say(f"{len(rows)} good edits had an instruction, {sum(f['follows'] for f in rows)} follow it")


def write_notes(writer: Any, folder: Path, rng: random.Random, say=print) -> None:
    """Notes for so many added layers turned round as the dataset may hold (TURNED of all)."""
    fine = usable(folder)
    adds = [s for s in fine if H.move(s["prev_code"], s["code"]) == "add"]
    done = read(folder / "removals.jsonl")
    todo = rng.sample(adds, min(len(adds), int(TURNED * len(fine))))
    todo = [s for s in todo if (s["session"], s["step"]) not in {(r["session"], r["step"]) for r in done}]
    for s in todo:
        layer = next(text for _, text, was in touched(s["prev_code"], s["code"]) if was is None)
        ask = NOTE_ASK.format(notes="; ".join((s["notes"] + [s["note"]])[-4:]), layer=layer)
        note = writer.ask("note", [J._text(ask)], J._object({"note": {"type": "string"}}))["answer"]["note"].strip()[:200]
        with (folder / "removals.jsonl").open("a") as log:
            log.write(json.dumps({"session": s["session"], "step": s["step"], "note": note}, ensure_ascii=False) + "\n")
    say(f"{len(adds)} edits added one layer; notes for the removal of {len(done) + len(todo)} of them")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.qa2", description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["notes", "follows", "build", "show"])
    ap.add_argument("--harvest", help="folder under runs/harvest/")
    ap.add_argument("--held-out", default="", help="build: sessions that are never trained on, separated by commas")
    ap.add_argument("--max-seq", type=int, default=MAX_SEQ, help="build: longer rows are left out (the trainer's --max-seq)")
    ap.add_argument("--dir", type=Path, default=DIR)
    ap.add_argument("--first", type=Path, default=FIRST, help="the first dataset, for its questions")
    ap.add_argument("--n", type=int, default=20, help="show: rows of each kind")
    ap.add_argument("--kinds", default="questions,edits,recovery", help="show: of these files")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--port", type=int, default=8776)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    rng = random.Random(a.seed)
    if a.cmd == "show":
        for kind in a.kinds.split(","):
            for r in rng.sample(rows := read(a.dir / f"{kind}.jsonl"), min(a.n, len(rows))):
                print(f"=== {kind} {r.get('session') or r.get('function')} {r.get('step') or ''}\n{r['messages'][0]['content']}\n--- answer\n{r['messages'][1]['content']}\n")
        return 0
    if not a.harvest:
        ap.error("--harvest names the folder under runs/harvest/")
    folder = H.RUNS / a.harvest
    if a.cmd in ("notes", "follows"):
        writer = H.LlamaCpp(effort="none")
        writer.about()
        if a.cmd == "follows":  # the adapter, if there is one, is left out of these requests
            write_follows(writer, folder)
            return 0
        if writer.strength:
            ap.error("the server applies an adapter: the notes are the untuned model's (serve without --lora)")
        write_notes(writer, folder, rng)
        return 0
    held = [h for h in a.held_out.split(",") if h]
    if missing := set(held) - {p.parent.name for p in folder.glob("*/steps.jsonl")}:
        ap.error(f"no session {', '.join(sorted(missing))} in {folder}")
    with EngineProcess(port=a.port, pages=a.workers) as engine:
        out = build(engine, folder, held, rng, a.workers, a.max_seq)
    write(out, a.dir, a.first, rng)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
