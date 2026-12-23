"""A layer as a list of calls, and back (docs/kickoff-finetune-2.md, step 3).

    // sub bass                                   {"layer": 2, "name": "sub bass", "calls": [
    $: note("d1 ~ a0 ~").s("sine")                   {"fn": "note", "args": "\"d1 ~ a0 ~\""}, {"fn": "s", "args": "\"sine\""},
      .lpf(400)                                      {"fn": "lpf", "args": "400"}]}

The order of the list is the order of the calls; the first one makes the pattern. A JSON schema
can cap the length of a list, so a server that holds an answer to its schema cannot write a layer
of more calls than Complexity allows, and can take `fn` only from the documented names. `args` is
the text between the brackets, with whatever calls it holds. The text of a layer is not kept as it
was typed: comments between calls are lost and the lines are broken anew. What it plays is.

    python -m evercycle.calls check runs/stream runs/evolve      # split, join, same digest, over logged programs
"""

from __future__ import annotations

import argparse
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from . import judge as J
from .probe import cards

WIDTH = 96  # characters of a line of a joined layer
_CALL = re.compile(r"\s*(\.?)\s*([A-Za-z_$][\w$]*)\s*\(")


def masked(code: str) -> str:
    """The code with its strings and comments blanked at the same length: what is left has only the
    brackets of the code itself."""
    return re.sub(r"\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`|//[^\n]*|/\*.*?\*/",
                  lambda m: " " * len(m[0]) if m[0][0] == "/" else m[0][0] + "_" * (len(m[0]) - 2) + m[0][-1], code, flags=re.S)


def closing(m: str, start: int) -> int:
    """Where the bracket that opens at `start` of a masked text closes; -1 when it does not."""
    depth = 0
    for j in range(start, len(m)):
        depth += (m[j] in "([{") - (m[j] in ")]}")
        if depth == 0:
            return j
    return -1


def split(layer: str) -> dict[str, Any] | None:
    """{"name", "calls"} of a layer's text, or None when it is not one plain chain of calls under at
    most one line of comment (a muted or named layer, a pattern that starts with a string)."""
    lines = layer.strip().splitlines()
    n = next((i for i, line in enumerate(lines) if not line.lstrip().startswith("//")), len(lines))
    body = "\n".join(lines[n:])
    m = masked(body)
    label = re.match(r"\$\s*:", m)
    if n > 1 or not label:
        return None
    at, out = label.end(), []
    while hit := _CALL.match(m, at):
        end = closing(m, hit.end() - 1)
        if end < 0 or bool(hit[1]) != bool(out):  # the first call stands alone, every other hangs on a point
            return None
        out.append({"fn": hit[2], "args": body[hit.end(): end].strip()})
        at = end + 1
    if not out or m[at:].strip(" \n\t;"):
        return None
    return {"name": lines[0].lstrip().lstrip("/").strip() if n else "", "calls": out}


def unwrapped(args: str) -> str:
    """The arguments without the brackets that a writer sometimes puts around all of them."""
    args = args.strip()
    while args.startswith("(") and closing(masked(args), 0) == len(args) - 1:
        args = args[1:-1].strip()
    return args


def call(c: dict[str, Any]) -> str:
    fn = str(c.get("fn") or "").strip().lstrip(".")
    if not re.fullmatch(r"[A-Za-z_$][\w$]*", fn):
        raise ValueError(f"not the name of a function: {fn[:40]!r}")
    return f"{fn}({unwrapped(str(c.get('args') or ''))})"


def join(name: str, calls: list[dict[str, Any]]) -> str:
    """The text of a layer: its name as a comment, the calls in lines of at most WIDTH characters."""
    texts = [call(c) for c in calls]
    lines = ["$: " + texts[0]]
    for text in texts[1:]:
        if "\n" not in lines[-1] and len(lines[-1]) + len(text) < WIDTH:
            lines[-1] += "." + text
        else:
            lines.append("  ." + text)
    name = " ".join(name.split()).lstrip("/ ")
    return "\n".join(([f"// {name}"] if name else []) + lines)


def header(head: str, calls: list[dict[str, Any]]) -> str:
    """The header with the calls of an edit of [0] in the place of those of the same name (the tempo);
    shared values stay as they are."""
    for c in calls:
        text, line = call(c), re.compile(r"^%s\s*\(.*$" % re.escape(str(c["fn"]).strip()), re.M)
        head = line.sub(lambda m: text, head, count=1) if line.search(head) else f"{text}\n{head}"
    return head


def to_changes(changes: list[dict[str, Any]], head: str) -> list[dict[str, Any]]:
    """The changes of an edit in calls as `evolve.apply` takes them, in code."""
    out = []
    for ch in changes:
        k, calls = int(ch["layer"]), ch.get("calls") or []
        out.append({"layer": k, "code": header(head, calls) if k == 0 and calls else join(str(ch.get("name") or ""), calls) if calls else ""})
    return out


def to_calls(changes: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    """The changes of an edit in code as calls; None when one does not split (the header never does)."""
    out = []
    for ch in changes:
        text = str(ch.get("code") or "").strip()
        got = split(text) if text else {"name": "", "calls": []}
        if int(ch["layer"]) == 0 or got is None:
            return None
        out.append({"layer": int(ch["layer"]), **got})
    return out


def names() -> list[str]:
    """Every documented name a call may have, synonyms included."""
    return sorted({n for c in cards().values() for n in c.names if re.fullmatch(r"[A-Za-z_$][\w$]*", n)})


def schema(most: int, fns: list[str]) -> dict[str, Any]:
    """The schema of an edit in calls, with at most `most` of them in a layer."""
    return J._object({"edits": {"type": "array", "items": J._object({
        "note": {"type": "string", "description": "What the edit does, in a few words, as a live coder would log it."},
        "changes": {"type": "array", "items": J._object({
            "layer": {"type": "integer", "description": "The number of the layer. A number past the last layer adds a layer; 0 is the header (setcpm only)."},
            "name": {"type": "string", "description": "What the layer is called: the comment above it."},
            "calls": {"type": "array", "maxItems": most, "description": "The whole new chain of the layer, in order; empty removes the layer.", "items": J._object({
                "fn": {"type": "string", "enum": fns},
                "args": {"type": "string", "description": "What stands between the brackets of the call."},
            })},
        })},
    })}})


# ------------------------------------------------------------------------------------------- check


def again(code: str) -> tuple[str, int, int]:
    """A program with every layer that splits joined again: (the program, layers that split, layers)."""
    from .evolve import parts, tidy

    head, layers = parts(tidy(code))
    got = [split(t) for t in layers]
    text = "\n\n".join([head] + [join(g["name"], g["calls"]) if g else t for g, t in zip(got, layers)])
    return tidy(text), sum(g is not None for g in got), len(layers)


def main(argv: list[str] | None = None) -> int:
    from .engine import EngineProcess
    from .evolve import parts, tidy
    from .probe import judged

    ap = argparse.ArgumentParser(prog="evercycle.calls", description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["check"])
    ap.add_argument("paths", nargs="+", type=Path, help="folders with state-NN.js files somewhere below")
    ap.add_argument("--pages", type=int, default=4)
    ap.add_argument("--port", type=int, default=8776)
    a = ap.parse_args(argv)
    codes = list(dict.fromkeys(tidy(f.read_text()) for p in a.paths for f in sorted(p.rglob("state-*.js"))))
    layers = list(dict.fromkeys(t for c in codes for t in parts(c)[1]))
    odd = [t for t in layers if split(t) is None]
    known = set(names())
    unnamed = {c["fn"] for t in layers for c in (split(t) or {"calls": []})["calls"]} - known
    print(f"{len(codes)} programs, {len(layers)} different layers, {len(odd)} do not split; calls without a documented name: {', '.join(sorted(unnamed)) or 'none'}")
    for t in odd[:5]:
        print("  does not split: " + " ".join(t.split())[:140])
    with EngineProcess(port=a.port, pages=a.pages) as engine, ThreadPoolExecutor(a.pages) as pool:
        def same(code: str) -> tuple[str, bool | None]:
            x, y = judged(engine, code, cycles=4), judged(engine, again(code)[0], cycles=4)
            return code, None if not x["ok"] else y["ok"] and x["digest"] == y["digest"]
        got = list(pool.map(same, codes))
    bad = [c for c, ok in got if ok is False]
    print(f"split and joined again: {sum(ok is True for _, ok in got)} play the same events, {len(bad)} do not, {sum(ok is None for _, ok in got)} did not play before")
    for c in bad[:3]:
        print("---\n" + c + "--- joined\n" + again(c)[0])
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
