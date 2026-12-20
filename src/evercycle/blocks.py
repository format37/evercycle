"""Split a Strudel program into editable blocks and put it back together.

A program is a header (tempo, shared constants) followed by layers: top-level statements
labelled `$:` or `name:`. A block is the unit the editor masks and rewrites, so the split is
purely textual and lossless: `"".join(b.text for b in blocks) == code`.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Any

LABEL = re.compile(r"^(_?[A-Za-z$][\w$]*_?)\s*:(?!:)")
_OPENERS = {"(": ")", "[": "]", "{": "}"}


@dataclass(frozen=True)
class Block:
    kind: str  # "header" or "layer"
    text: str  # exact source, including leading comments and the trailing newline(s)
    label: str | None = None  # "$", "bass", ...
    comment: str | None = None  # text of the comment line(s) directly above the layer

    @property
    def muted(self) -> bool:
        return bool(self.label) and (self.label.startswith("_") or self.label.endswith("_"))

    @property
    def body(self) -> str:
        """The statement without its leading comment lines."""
        lines = self.text.splitlines(keepends=True)
        i = 0
        while i < len(lines) and (lines[i].lstrip().startswith("//") or not lines[i].strip()):
            i += 1
        return "".join(lines[i:])


def _depth_after(line: str, depth: int, quote: str | None) -> tuple[int, str | None]:
    """Track bracket depth and open string across a line (backtick strings may span lines)."""
    i = 0
    while i < len(line):
        ch = line[i]
        if quote:
            if ch == "\\":
                i += 1
            elif ch == quote:
                quote = None
        elif ch in "\"'`":
            quote = ch
        elif ch == "/" and line[i : i + 2] == "//":
            break
        elif ch in _OPENERS:
            depth += 1
        elif ch in ")]}":
            depth = max(0, depth - 1)
        i += 1
    if quote in ("'", '"'):
        quote = None  # ordinary strings end with the line
    return depth, quote


def split(code: str) -> list[Block]:
    """Split into blocks. Statement starts are lines at column 0 outside any bracket or string
    that are not continuation lines (`.method()` chains)."""
    lines = code.splitlines(keepends=True)
    starts: list[int] = []
    depth, quote = 0, None
    for i, line in enumerate(lines):
        stripped = line.strip()
        top = depth == 0 and quote is None
        if top and stripped and not line[0].isspace() and not stripped.startswith((".", ")", "]", "}", "//")):
            starts.append(i)
        depth, quote = _depth_after(line, depth, quote)

    # Comment lines directly above a statement belong to it.
    owned_from: dict[int, int] = {}
    for s in starts:
        j = s
        while j > 0 and lines[j - 1].lstrip().startswith("//"):
            j -= 1
        owned_from[s] = j

    blocks: list[Block] = []
    header: list[str] = []
    bounds = [owned_from[s] for s in starts] + [len(lines)]
    header.extend(lines[: bounds[0]] if starts else lines)
    seen_layer = False
    for k, s in enumerate(starts):
        chunk = lines[bounds[k] : bounds[k + 1]]
        m = LABEL.match(lines[s])
        if m:
            if header:
                blocks.append(Block("header", "".join(header)))
                header = []
            seen_layer = True
            comment = " ".join(l.strip().lstrip("/").strip() for l in lines[bounds[k] : s]) or None
            blocks.append(Block("layer", "".join(chunk), label=m.group(1), comment=comment))
        elif seen_layer:
            # A plain statement between layers (rare): keep it attached as its own header block.
            blocks.append(Block("header", "".join(chunk)))
        else:
            header.extend(chunk)
    if header:
        blocks.append(Block("header", "".join(header)))
    return blocks


def join(blocks: list[Block]) -> str:
    return "".join(b.text for b in blocks)


def layers(blocks: list[Block]) -> list[int]:
    """Indices of layer blocks."""
    return [i for i, b in enumerate(blocks) if b.kind == "layer"]


def replace(blocks: list[Block], index: int, text: str) -> list[Block]:
    """Replace one block's text (re-splitting it, so a rewrite may become several layers)."""
    if text and not text.endswith("\n"):
        text += "\n"
    return blocks[:index] + split(text) + blocks[index + 1 :]


def remove(blocks: list[Block], index: int) -> list[Block]:
    return blocks[:index] + blocks[index + 1 :]


def insert(blocks: list[Block], index: int, text: str) -> list[Block]:
    if not text.endswith("\n"):
        text += "\n"
    if index > 0 and not blocks[index - 1].text.endswith("\n"):
        text = "\n" + text
    return blocks[:index] + split(text) + blocks[index:]


def infill_context(blocks: list[Block], index: int, keep_comment: bool = True) -> tuple[str, str]:
    """Prefix and suffix around a layer for a fill-in-the-middle model. With keep_comment the
    layer's own comment line stays in the prefix as a natural-language hint for the fill."""
    prefix = join(blocks[:index])
    target = blocks[index]
    if keep_comment and target.comment:
        head = target.text[: len(target.text) - len(target.body)]
        prefix += head
    return prefix, join(blocks[index + 1 :])


# --- what an edit did ----------------------------------------------------------------------


def fold(text: str) -> str:
    """A layer's statement as a comparable text: whitespace folded."""
    return re.sub(r"\s+", " ", text).strip()


def bodies(code: str) -> list[str]:
    """The layers of a program as comparable texts (statement only, without comment lines)."""
    return [fold(b.body) for b in split(code) if b.kind == "layer"]


def edit(old: str, new: str) -> dict[str, Any]:
    """What one step did to the layers: which texts went, which came, and what kind of edit
    that is: add | drop | rewrite (one layer) | several | header (tempo, comments) | none."""
    a, b = Counter(bodies(old)), Counter(bodies(new))
    removed, added = sorted((a - b).elements()), sorted((b - a).elements())
    if not removed and not added:
        kind = "header" if old != new else "none"
    elif len(removed) + len(added) == 1:
        kind = "add" if added else "drop"
    else:
        kind = "rewrite" if len(removed) == len(added) == 1 else "several"
    return {"kind": kind, "layers": max(len(removed), len(added)), "removed": removed, "added": added}


def stays(before: dict[str, Any], now: dict[str, Any]) -> bool:
    """True when an edit works on a layer that the edit before it wrote."""
    return bool(set(now["removed"]) & set(before["added"]))
