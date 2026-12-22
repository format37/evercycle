"""Rows that teach a writer the documented Strudel functions (docs/kickoff-finetune.md).

The answer of a row is never written by a model: it is a function's documentation card with one
of its examples, or an edit that adds the call of such an example to a layer of a logged program.
Every answer is evaluated in the engine before it is kept. Only the questions are written, by a
cheap model of the paid API, several for one answer, through `judge.Judge.ask` (the ledger).

    python -m evercycle.qa answers                  # cards and pages -> examples that play (engine)
    python -m evercycle.qa edits                    # the same calls added to layers of logged programs (engine)
    python -m evercycle.qa questions --dry-run      # what the questions cost; without --dry-run it asks
    python -m evercycle.qa orders --dry-run         # the same for the instructions of the edit rows
    python -m evercycle.qa build [--probe runs/probe/NAME.jsonl]   # parquet tables, train.jsonl, val.jsonl

Rows, all as chat messages (data/qa/train.jsonl):
  effect   someone wants what the function does and does not name it   -> the card and an example
  named    someone names the function and asks how it is used           -> the card and an example
  edit     the request of `stream` for a small program, with an instruction -> the edit, as JSON
           (the instruction is written for the very call the edit adds: `orders`)
One `effect` question of every function is kept out of training (val.jsonl): a function cannot be
held out, it would stay unknown, so what is held out is a wording.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import glob
import json
import random
import re
import threading
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from . import judge as J
from .engine import EngineClient, EngineProcess
from .evolve import Direction, apply, parts, tidy
from .ollama import tokens
from .probe import Card, _WORD, cards, judged, plays, read, status, uses
from .stream import Stream

DIR = J.PROJECT_DIR / "data" / "qa"
CHUNKS = J.PROJECT_DIR / "data" / "docs" / "strudel" / "chunks.jsonl"
MODEL = "gpt-6.1-terra"  # cheap and fast: a card in, a handful of sentences out
PAGE_EXAMPLES = 3  # examples of the website's pages kept for one function, the shortest that play
PAGE_CHARS = 500
BASE_LAYERS, BASE_CHARS = 2, 1000  # a base program of an edit row: small, so that the row fits 1,024 tokens
EDITS = 2  # edit rows for one function, each on another program
EFFECT, NAMED = 4, 2  # questions asked for; the last `effect` one that names nothing is the held-out wording
ROW_TOKENS = 1500  # by the estimate of ollama.tokens; the trainer measures with the tokenizer and has its own limit

QUESTIONS = """\
You write the questions of a training set that teaches a language model the functions of Strudel
(strudel.cc), the JavaScript live-coding language for music. You are given one function as its
documentation card. The answer to every question you write is that card with one of its examples.

Write, as different people would ask (a beginner and an experienced live coder, short and long,
a question and a request, in musical words and in technical ones):

- effect: %d questions from someone who wants what this function does and does not know that it
  exists. They describe the result they are after, in sound or in pattern terms. They never
  contain the function's name, its synonyms, or code.
- named: %d questions from someone who has seen the name and asks how to use it. The name is
  written in backticks.

Every question must be specific enough that this function, not a neighbouring one, is the natural
answer. English. No numbering.""" % (EFFECT, NAMED)
ORDERS = """\
You write the instructions of a training set that teaches a language model to edit live music
code in Strudel (strudel.cc), the JavaScript live-coding language. You are given one function as
its documentation card, and one edit: a call of that function that is added to the end of one
part of a running program.

Write, for exactly that edit:

- instructions: 2 short orders from the person steering a live set to the co-performer who types,
  each another way of asking for what this call does to the part: what should be heard, with its
  particulars where the call has them (which way a sweep goes, how often something happens, how
  strong it is). Each contains {part} exactly once, where the name of the part goes. No function
  name, no code, no parameter names. At most 16 words.
- note: how a live coder would log the edit in a few words, with {part} once, such as
  "{part}: low-pass sweep downwards".

English."""
_STRINGS = {"type": "array", "items": {"type": "string"}}
SCHEMA = J._object({"effect": _STRINGS, "named": _STRINGS})
ORDERS_SCHEMA = J._object({"instructions": _STRINGS, "note": {"type": "string"}})


def jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


# ----------------------------------------------------------------------------------------- answers


def page_examples() -> list[str]:
    """The interactive examples of the website's pages, shortest first; the pages on developing Strudel left out."""
    seen: dict[str, None] = {}
    for line in CHUNKS.read_text().splitlines():
        ch = json.loads(line)
        if ch["kind"] == "page" and ch.get("section") != "technical-manual":
            for code in re.findall(r"```js\n(.*?)```", ch["text"], re.S):
                if 0 < len(code.strip()) <= PAGE_CHARS:
                    seen.setdefault(code.strip())
    return sorted(seen, key=len)


def answers(engine: EngineClient, say=print) -> list[dict[str, Any]]:
    """Every example of every eligible card and up to PAGE_EXAMPLES page examples that use the
    function, each with what the engine says of it."""
    pages, rows = page_examples(), []
    checked: dict[str, dict[str, Any]] = {}

    def check(code: str) -> dict[str, Any]:
        if code not in checked:
            checked[code] = judged(engine, code)
        return checked[code]

    for c in [c for c in cards().values() if c.eligible]:
        own = set(c.examples)
        for i, code in enumerate(c.examples):
            rows.append({"function": c.name, "source": "card", "n": i, "code": code, **check(code)})
        kept = 0
        for code in pages:
            if kept == PAGE_EXAMPLES:
                break
            if code not in own and uses(code, c.names):
                res = check(code)
                if good(res):
                    rows.append({"function": c.name, "source": "page", "n": kept, "code": code, **res})
                    kept += 1
    say(f"{len(rows)} examples of {len({r['function'] for r in rows})} functions; {sum(good(r) for r in rows)} play, "
        f"{len({r['function'] for r in rows if good(r)})} functions have one that does")
    return rows


def good(r: dict[str, Any]) -> bool:
    return plays(r) and not r["unknown"]


# ------------------------------------------------------------------------------------------- edits


def masked(code: str) -> str:
    """The code with the inside of its string literals blanked, at the same length: brackets of
    mini-notation do not count as brackets of the code."""
    return re.sub(r"\"[^\"\n]*\"|'[^'\n]*'|`[^`]*`", lambda m: m.group(0)[0] + "_" * (len(m.group(0)) - 2) + m.group(0)[-1], code)


def call_of(code: str, names: list[str]) -> str | None:
    """`.name(arguments)` as the example calls the function on a pattern; None when it is not
    called as a method, or with a line break, a comment or a name the example defines itself."""
    m = masked(code)
    for name in names:
        for hit in re.finditer(r"\.\s*%s\s*\(" % re.escape(name), m):
            depth = 0
            for j in range(hit.end() - 1, len(m)):
                depth += (m[j] == "(") - (m[j] == ")")
                if depth == 0:
                    call = "." + code[hit.start(): j + 1].lstrip(". \n\t")
                    return None if "\n" in call or "//" in call else call
            return None
    return None


def style_of(path: Path) -> str | None:
    log = path.parent / "steps.jsonl"
    for line in log.read_text().splitlines() if log.exists() else []:
        style = (json.loads(line).get("direction") or {}).get("style")
        if style:
            return style
    return None


def bases(engine: EngineClient, rng: random.Random, say=print) -> list[dict[str, Any]]:
    """Small programs for the edit rows: the header and BASE_LAYERS layers of a version that a
    session of `evolve` or `stream` kept, when that still plays."""
    out, seen = [], set()
    files = sorted(glob.glob(str(J.PROJECT_DIR / "runs/evolve/*/*/state-*.js")) + glob.glob(str(J.PROJECT_DIR / "runs/stream/*/state-*.js")))
    for f in files:
        head, layers = parts(tidy(Path(f).read_text()))
        if len(layers) < BASE_LAYERS:
            continue
        pick = sorted(rng.sample(range(len(layers)), BASE_LAYERS))
        code = tidy("\n\n".join([head] + [layers[i] for i in pick]))
        if code in seen or len(code) > BASE_CHARS:
            continue
        seen.add(code)
        res = judged(engine, code, cycles=4)
        if good(res):
            out.append({"code": code, "digest": res["digest"], "style": style_of(Path(f)), "source": str(Path(f).relative_to(J.PROJECT_DIR))})
    say(f"{len(out)} base programs of {len(files)} logged versions")
    return out


def label(layer: str) -> str:
    """What a person calls a layer: the first word of its comment line."""
    m = re.match(r"\s*//\s*([A-Za-z][A-Za-z0-9 _-]*?)\s*(?:[—–:(-]|$)", layer.splitlines()[0])
    return m.group(1).strip().lower() if m else "layer"


def edits(engine: EngineClient, examples: list[dict[str, Any]], base: list[dict[str, Any]], rng: random.Random, tries: int = 12, say=print) -> list[dict[str, Any]]:
    """For every function an example calls as a method: that call added to one layer of up to EDITS
    base programs, kept when the program still plays and no longer plays the same events."""
    lib, out = cards(), []
    for name in sorted({r["function"] for r in examples}):
        c, call = lib[name], None
        for r in [r for r in examples if r["function"] == name and good(r)]:
            call = call_of(r["code"], c.names)
            if call:
                break
        kept = 0
        for b in rng.sample(base, min(tries, len(base))) if call else []:
            if kept == EDITS:
                break
            head, layers = parts(b["code"])
            free = [i for i, text in enumerate(layers) if not uses(text, c.names)]
            if not free:
                continue
            k = rng.choice(free)
            new_layer = layers[k].rstrip().rstrip(";") + "\n  " + call
            try:
                code = apply(b["code"], [{"layer": k + 1, "code": new_layer}])
            except ValueError:
                continue
            res = judged(engine, code, cycles=4)
            if good(res) and res["digest"] != b["digest"]:
                out.append({"function": name, "call": call, "base": b["code"], "style": b["style"], "layer": k + 1, "part": label(layers[k]),
                            "layer_code": new_layer, "code": code, "n": kept})
                kept += 1
    say(f"{len(out)} edits for {len({r['function'] for r in out})} functions")
    return out


# --------------------------------------------------------------------------------------- questions


def card_text(c: Card, examples: list[str]) -> str:
    lines = [f"Function: {c.name}"] + ([f"Synonyms: {', '.join(c.synonyms)}"] if c.synonyms else []) + [f"Tags: {', '.join(sorted(c.tags))}", "", c.desc]
    if c.params:
        lines += ["", "Parameters:", c.params]
    return "\n".join(lines + ["", "Examples:"] + [f"```js\n{e}\n```" for e in examples[:3]])


def names_it(text: str, c: Card) -> bool:
    return any(re.search(_WORD % re.escape(n), text) for n in c.names)


def ask_all(writer: Any, kind: str, todo: list[tuple[str, str]], instructions: str, schema: dict[str, Any], out: Path, dry: bool = False,
            workers: int = 4, typical: int = 450, say=print) -> None:
    """One call for every (function, text) that `out` does not hold yet, a few at a time. The file
    is written as the answers arrive, so a run that stops goes on where it stopped."""
    done = {r["function"] for r in read(out)}
    todo = [(name, text) for name, text in todo if name not in done]
    each = [writer.expect_call(kind, writer._input_tokens(0.0, schema, text, instructions), typical_output=typical) for _, text in todo]
    say(f"{len(todo)} calls of {writer.model} at {writer.effort} effort, about {sum(each):.2f} USD ({len(done)} functions are done)")
    if dry or not todo:
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    lock, spent, n = threading.Lock(), [0.0], [0]

    def one(item: tuple[str, str]) -> None:
        name, text = item
        if writer.halted:
            return
        try:
            res = writer.ask(kind, [J._text(text)], schema, instructions=instructions)
        except J.JudgeError as err:
            say(f"  {name}: {err}"[:200])
            return
        with lock:
            spent[0] += res["usage"]["usd"]
            n[0] += 1
            with out.open("a") as log:
                log.write(json.dumps({"function": name, **res["answer"], "model": writer.model, "usd": res["usage"]["usd"]}, ensure_ascii=False) + "\n")
            if n[0] % 50 == 0:
                say(f"  {n[0]} of {len(todo)}, {spent[0]:.3f} USD")

    with concurrent.futures.ThreadPoolExecutor(max(workers, 1)) as pool:
        list(pool.map(one, todo))
    say(f"{n[0]} answers, {spent[0]:.3f} USD spent; `python -m evercycle.judge usage` has the ledger")


# ------------------------------------------------------------------------------------------- build


def answer_text(c: Card, code: str) -> str:
    """The card as an answer: the name, what it does, its parameters, one example."""
    also = f" (also {', '.join(f'`{s}`' for s in c.synonyms)})" if c.synonyms else ""
    lines = [f"`{c.name}`{also}: {c.desc}"] + (["", "Parameters:", c.params] if c.params else [])
    return "\n".join(lines + ["", f"```js\n{code}\n```"])


def request_text(e: dict[str, Any], instruction: str) -> str:
    """What `stream` would ask for this program and instruction: its own text, so that training and use agree."""
    d = Direction(style=e.get("style"), instruction=instruction, change=0.2)
    return Stream._request(SimpleNamespace(code=e["base"], notes=[], last_failure=None, key=None, shown=[]), d)


def rows(examples: list[dict[str, Any]], edit_rows: list[dict[str, Any]], asked: list[dict[str, Any]], ordered: list[dict[str, Any]],
         probe: dict[str, dict[str, float]] | None = None) -> list[dict[str, Any]]:
    lib, out = cards(), []
    orders_of = {o["function"]: o for o in ordered}
    for q in asked:
        c = lib[q["function"]]
        ex = [r["code"] for r in examples if r["function"] == c.name and good(r)]
        if not ex:
            continue
        known = {f"probe_{arm}": share for arm, share in (probe or {}).get(c.name, {}).items()}
        clean = [t.strip() for t in q.get("effect", []) if t.strip() and not names_it(t, c)]
        named = [t.strip() for t in q.get("named", []) if t.strip()] + [t.strip() for t in q.get("effect", []) if t.strip() and names_it(t, c)]
        held = clean[-1:] if len(clean) > 1 else []  # one wording that names nothing is kept out of training
        n = 0
        for kind, texts, split in (("effect", clean[: len(clean) - len(held)], "train"), ("effect", held, "val"), ("named", named, "train")):
            for t in texts:
                code = ex[n % len(ex)]
                n += 1
                out.append({"function": c.name, "kind": kind, "split": split, "question": t, "answer": answer_text(c, code), "answer_code": code,
                            "question_writer": q.get("model"), **known})
        mine, o = [e for e in edit_rows if e["function"] == c.name], orders_of.get(c.name, {})
        orders = [t.strip() for t in o.get("instructions", []) if t.count("{part}") == 1 and not names_it(t, c)]
        for e, order in zip(mine, orders):
            note = (o.get("note") or "{part}: " + c.name).replace("{part}", e["part"])
            answer = json.dumps({"edits": [{"note": note, "changes": [{"layer": e["layer"], "code": e["layer_code"]}]}]}, ensure_ascii=False)
            out.append({"function": c.name, "kind": "edit", "split": "train", "question": request_text(e, order.replace("{part}", e["part"])), "answer": answer,
                        "answer_code": e["code"], "question_writer": o.get("model"), **known})
    for r in out:
        r["tokens"] = tokens(r["question"] + r["answer"]) + 20  # about: the trainer measures with the tokenizer
    return out


def messages(r: dict[str, Any]) -> dict[str, Any]:
    return {"messages": [{"role": "user", "content": r["question"]}, {"role": "assistant", "content": r["answer"]}], "function": r["function"], "kind": r["kind"]}


def write_tables(examples: list[dict[str, Any]], edit_rows: list[dict[str, Any]], asked: list[dict[str, Any]], ordered: list[dict[str, Any]],
                 out: list[dict[str, Any]], folder: Path) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    lib = cards()
    tables = {
        "cards": [{"function": c.name, "synonyms": c.synonyms, "tags": sorted(c.tags), "description": c.desc, "parameters": c.params} for c in lib.values() if c.eligible],
        "answers": [{**{k: r[k] for k in ("function", "source", "n", "code", "ok", "error", "haps", "digest")}, "plays": good(r)} for r in examples],
        "edits": edit_rows,
        "questions": [{"function": q["function"], "kind": k, "text": t, "model": q.get("model")} for q in asked for k in ("effect", "named") for t in q.get(k, [])]
        + [{"function": o["function"], "kind": k, "text": t, "model": o.get("model")} for o in ordered for k, ts in (("instruction", o.get("instructions", [])), ("note", [o.get("note", "")])) for t in ts],
        "rows": out,
    }
    for name, table in tables.items():
        if table:
            pq.write_table(pa.Table.from_pylist(table), folder / f"{name}.parquet")
    for split in ("train", "val"):
        jsonl(folder / f"{split}.jsonl", [messages(r) for r in out if r["split"] == split and r["tokens"] <= ROW_TOKENS])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.qa", description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["answers", "edits", "questions", "orders", "build"])
    ap.add_argument("--dir", type=Path, default=DIR)
    ap.add_argument("--port", type=int, default=8772, help="engine port (started if not already running)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--model", default=MODEL, help="the model of the paid API that writes the questions")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--dry-run", action="store_true", help="questions: say what the calls cost and make none")
    ap.add_argument("--limit", type=int, help="questions, orders: only so many functions")
    ap.add_argument("--workers", type=int, default=4, help="questions, orders: calls at a time")
    ap.add_argument("--probe", type=Path, help="build: a run of evercycle.probe, its results go into the rows")
    args = ap.parse_args(argv)
    d, rng = args.dir, random.Random(args.seed)
    if args.cmd == "answers":
        with EngineProcess(port=args.port, pages=2) as engine:
            jsonl(d / "answers.jsonl", answers(engine))
    elif args.cmd == "edits":
        with EngineProcess(port=args.port, pages=2) as engine:
            base = bases(engine, rng)
            jsonl(d / "bases.jsonl", base)
            jsonl(d / "edits.jsonl", edits(engine, read(d / "answers.jsonl"), base, rng))
    elif args.cmd == "questions":
        examples, lib = read(d / "answers.jsonl"), cards()
        todo = [(lib[n], [r["code"] for r in examples if r["function"] == n and good(r)]) for n in sorted({r["function"] for r in examples if good(r)})]
        ask_all(J.Judge(model=args.model, effort=args.effort), "qa", [(c.name, card_text(c, ex)) for c, ex in todo][: args.limit], QUESTIONS, SCHEMA,
                d / "questions.jsonl", args.dry_run, args.workers)
    elif args.cmd == "orders":
        examples, lib, calls = read(d / "answers.jsonl"), cards(), {}
        for e in read(d / "edits.jsonl"):
            calls.setdefault(e["function"], e["call"])
        todo = [(n, card_text(lib[n], [r["code"] for r in examples if r["function"] == n and good(r)]) + f"\n\nThe edit: this call is added to the part:\n```js\n{call}\n```")
                for n, call in sorted(calls.items())]
        ask_all(J.Judge(model=args.model, effort=args.effort), "qa-orders", todo[: args.limit], ORDERS, ORDERS_SCHEMA, d / "orders.jsonl", args.dry_run,
                args.workers, typical=200)
    else:
        examples, edit_rows, asked, ordered = read(d / "answers.jsonl"), read(d / "edits.jsonl"), read(d / "questions.jsonl"), read(d / "orders.jsonl")
        out = rows(examples, edit_rows, asked, ordered, status(read(args.probe)) if args.probe else None)
        write_tables(examples, edit_rows, asked, ordered, out, d)
        kinds = {k: sum(r["kind"] == k and r["split"] == "train" for r in out) for k in ("effect", "named", "edit")}
        print(f"{len(out)} rows of {len({r['function'] for r in out})} functions: train {kinds}, val {sum(r['split'] == 'val' for r in out)}; "
              f"{sum(r['tokens'] > ROW_TOKENS for r in out)} longer than {ROW_TOKENS} tokens left out of the jsonl files")
        print(f"written to {d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
