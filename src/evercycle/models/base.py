"""Shared pieces of the model adapters."""

from __future__ import annotations

import re

from .. import blocks as B


class Infiller:
    """A model that writes the text missing between a prefix and a suffix.

    `kind` says what the hole is: a whole "layer", the inside of a "string", a method "chain",
    or one "number". Adapters use it to size the hole and to trim what comes back."""

    name = "?"
    # Set by whoever owns an engine: check(code) -> the engine's result for the program
    # ({ok, error, stage, unknownSounds}). Adapters that can re-mask use it to repair a fill that
    # does not parse: only the part from the reported error on is masked and written again.
    check = None
    repairs = 2

    def infill(self, prefix: str, suffix: str, n: int, kind: str = "layer") -> list[str]:
        raise NotImplementedError

    def vary(self, prefix: str, old: str, suffix: str, n: int, strength: float = 0.5, kind: str = "layer") -> list[str]:
        """Variations of `old`: a share `strength` of it is rewritten, the rest kept. Models that
        cannot keep part of a block write a new one."""
        return self.infill(prefix, suffix, n, kind)

    # True for an adapter that denoises rows with different contexts in one pass: then an edit of
    # several windows costs a call per window, not per candidate (propose.InfillProposer).
    batches_rows = False

    def fill_many(self, jobs: list[dict], kind: str = "layer") -> list[str]:
        """One fill for each job {"prefix", "suffix", "old", "strength"}, an empty text where the
        model gave none. A job with `old` re-masks that share of it (`vary`), one without writes
        the hole anew (`infill`)."""
        out = []
        for j in jobs:
            if j.get("old"):
                got = self.vary(j["prefix"], j["old"], j["suffix"], 1, j.get("strength") or 0.5, kind)
            else:
                got = self.infill(j["prefix"], j["suffix"], 1, kind)
            out.append((got or [""])[0])
        return out

    def infill_many(self, jobs: list[tuple[str, str]], kind: str = "layer") -> list[str]:
        """One fill for each (prefix, suffix)."""
        return self.fill_many([{"prefix": prefix, "suffix": suffix} for prefix, suffix in jobs], kind)

    def __call__(self, prefix: str, suffix: str, n: int) -> list[str]:
        return self.infill(prefix, suffix, n)

    def vram_peak_gb(self) -> float:
        try:
            import torch

            return torch.cuda.max_memory_allocated() / 2**30 if torch.cuda.is_available() else 0.0
        except ImportError:
            return 0.0

    def close(self) -> None:
        pass


_AT = (re.compile(r"\((\d+):\d+\)"), re.compile(r"\bline (\d+)"))


def error_line(result: dict, code: str, fill: str, first_line: int) -> int | None:
    """Which line of `fill` (0-based) a failed check points at, or None when it gives no place.
    `result` is what the engine returned for `code`; the fill starts on line `first_line` (1-based)
    of the code. A syntax error after the end of the fill means the fill left something open, so
    it is blamed on the fill's last line."""
    lines = fill.rstrip("\n").split("\n")
    if result.get("ok"):
        for msg in result.get("invalidEvents") or []:  # e.g. not a note: "Gm7"
            m = re.search(r'"([^"]+)"', msg)
            for i, line in enumerate(lines):
                if m and m.group(1) in line:
                    return i
        for name in result.get("unknownSounds") or []:  # e.g. rolandtr909_perc: look for "perc"
            word = name.split("_")[-1]
            for i, line in enumerate(lines):
                if word in line.lower():
                    return i
        return None
    msg = str(result.get("error") or "")
    m = re.search(r"\.(\w+) is not a function", msg)
    if m:
        for i, line in enumerate(lines):
            if f".{m.group(1)}(" in line:
                return i
    for pattern in _AT:
        m = pattern.search(msg)
        if m:
            at = int(m.group(1)) - first_line
            return None if at < 0 else min(at, len(lines) - 1)
    return None


def error_word(result: dict) -> str | None:
    """The piece of text a failed check blames, when it names one: an unknown sound, a note that
    is not a note, a method that does not exist. Re-masking starts just before it."""
    if result.get("ok"):
        for msg in result.get("invalidEvents") or []:
            m = re.search(r'"([^"]+)"', msg)
            if m:
                return m.group(1)
        for name in result.get("unknownSounds") or []:
            return name.split("_")[-1]
        return None
    m = re.search(r"\.(\w+) is not a function", str(result.get("error") or ""))
    return f".{m.group(1)}" if m else None


_NUMBER = re.compile(r"\s*(-?(?:\d+\.?\d*|\.\d+))")


def trim(text: str, kind: str = "layer", prefix: str = "") -> str:
    """Cut a raw fill down to the hole it was written for."""
    if kind == "number":  # the first number written; anything else is not a fill of this hole
        m = _NUMBER.match(text)
        return m.group(1) if m else ""
    if kind == "string":
        quote = prefix[-1:] if prefix[-1:] in ("\"", "'", "`") else "\""
        out = []
        for ch in text:
            if ch == quote or (ch == "\n" and quote != "`"):
                break
            out.append(ch)
        return "".join(out)
    if kind == "chain":
        # Read the chain as the continuation of a statement, then cut at the statement's end.
        body = first_block("$: x" + text.rstrip())
        return body[len("$: x") :].rstrip("\n") if body.startswith("$: x") else ""
    return first_block(text)


def first_block(text: str) -> str:
    """Cut a raw fill down to its first statement: one layer, or one bare expression. Models tend
    to keep writing past the hole (a second layer, a copy of the suffix); the hole holds one block."""
    text = text.replace("\r", "").strip("\n")
    if not text.strip():
        return ""
    blocks = B.split(text + "\n")
    out = []
    for b in blocks:
        out.append(b.text)
        if b.kind == "layer" or b.body.strip():
            break
    kept = "".join(out)
    # Inside one block, a blank line followed by a new top-level line starts something else.
    lines = kept.split("\n")
    for i in range(1, len(lines)):
        if not lines[i - 1].strip() and lines[i][:1] not in ("", " ", "\t", ".", ")", "]", "}"):
            head = "\n".join(lines[: i - 1])
            if B.split(head + "\n") and any(x.body.strip() for x in B.split(head + "\n")):
                kept = head
                break
    return kept.rstrip() + "\n"
