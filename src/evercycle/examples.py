"""Training examples for the editor: a program with one region cut out.

Structured masks (docs/design.md, stage A): a whole layer, one pattern string, a method chain.
Random-token masking over the whole program is done at token level in train.py. Everything here
is plain text, so it is tested without a GPU.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from . import blocks as B
from . import data as D
from .features import EPS_DECILES, density_for, energy_tag  # noqa: F401 - re-exported

@dataclass(frozen=True)
class Example:
    prefix: str  # tag header + code before the hole
    target: str  # what belongs in the hole
    suffix: str
    kind: str  # layer | string | chain

    @property
    def text(self) -> str:
        return self.prefix + self.target + self.suffix


def tags_for(rec: dict[str, Any], rng: random.Random, intent: str | None = None, drop: float = 0.15) -> dict[str, Any]:
    """Header tags of a corpus record. Each tag is dropped now and then so the model also
    works when the session does not know a value."""
    tags = D.tags_of(rec["sym"], rec["cps"], energy_tag(rec["sym"]["events_per_second"]))
    style = rec.get("style") or D.style_of(rec["code"])
    if style:
        tags["style"] = style
    if intent:
        tags["intent"] = intent
    return {k: v for k, v in tags.items() if rng.random() >= drop}


def _hole(text: str, start: int, end: int, head: str, kind: str) -> Example:
    return Example(head + text[:start], text[start:end], text[end:], kind)


def layer_example(code: str, head: str, rng: random.Random, index: int | None = None, keep_comment: float = 0.85) -> Example | None:
    """Cut out one layer. Its comment usually stays as the hint; sometimes it goes too, so the
    model can also add a layer nobody described."""
    blocks = B.split(code)
    idx = [i for i in B.layers(blocks) if blocks[i].body.strip()]
    if len(idx) < 2:
        return None
    i = rng.choice(idx) if index is None else index
    before = B.join(blocks[:i])
    block = blocks[i]
    body = block.body
    lead = block.text[: len(block.text) - len(body)]
    cut = body.rstrip("\n") + "\n"
    rest = body[len(cut):] + B.join(blocks[i + 1 :])
    if block.comment and rng.random() >= keep_comment:
        lead = ""  # the comment is dropped from the context and is not part of the target either
    return Example(head + before + lead, cut, rest, "layer")


def _layer_span(code: str, rng: random.Random) -> tuple[int, int] | None:
    """Character span of one layer's statement (without its comment lines)."""
    blocks = B.split(code)
    idx = [i for i in B.layers(blocks) if blocks[i].body.strip()]
    if not idx:
        return None
    i = rng.choice(idx)
    start = len(B.join(blocks[:i])) + len(blocks[i].text) - len(blocks[i].body)
    return start, start + len(blocks[i].body.rstrip("\n"))


def string_example(code: str, head: str, rng: random.Random) -> Example | None:
    """Cut out the contents of one string in a layer: a rhythm, a melody, a sound name."""
    span = _layer_span(code, rng)
    if not span:
        return None
    lo, hi = span
    _, kind = D.scan(code)
    strings = []
    j = lo
    while j < hi:
        if kind[j] == "s":
            k = j
            while k < hi and kind[k] == "s":
                k += 1
            if k - j >= 5:
                strings.append((j + 1, k - 1))
            j = k
        else:
            j += 1
    if not strings:
        return None
    a, b = rng.choice(strings)
    return _hole(code, a, b, head, "string")


def chain_example(code: str, head: str, rng: random.Random) -> Example | None:
    """Cut out the method chain of a layer from some `.call(` to the end: the sound design."""
    span = _layer_span(code, rng)
    if not span:
        return None
    lo, hi = span
    depth, kind = D.scan(code)
    base = depth[lo]
    dots = [j for j in range(lo + 1, hi) if code[j] == "." and kind[j] == "c" and depth[j] == base and code[j + 1 : j + 2].isalpha()]
    if not dots:
        return None
    a = rng.choice(dots)
    # Take leading whitespace with the chain, so the hole starts where a line would be added.
    while a > lo and code[a - 1] in " \t":
        a -= 1
    if a > lo and code[a - 1] == "\n":
        a -= 1
    return _hole(code, a, hi, head, "chain")


MAKERS = {"layer": layer_example, "string": string_example, "chain": chain_example}


def sample(rec: dict[str, Any], rng: random.Random, mix: dict[str, float] | None = None) -> Example | None:
    """One example from a corpus record, with the kind drawn from `mix`."""
    mix = mix or {"layer": 0.6, "string": 0.2, "chain": 0.2}
    kinds = list(mix)
    kind = rng.choices(kinds, weights=[mix[k] for k in kinds])[0]
    for k in [kind] + [x for x in kinds if x != kind]:
        intent = "grow" if k == "layer" else "vary"
        ex = MAKERS[k](rec["code"], D.header(tags_for(rec, rng, intent)), rng)
        if ex and ex.target.strip():
            return ex
    return None
