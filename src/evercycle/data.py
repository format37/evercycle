"""Corpus preparation: normalise programs to `$:` layers, check and tag them with the engine,
split them by program, and build the infill benchmark.

Strudel-Synth, the user's own patterns and self-generated code go through here, and since
20 Dec 2026 community tunes and artists' sessions as well (permission recorded in CLAUDE.md).
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Iterable, Iterator

from . import blocks as B
from .features import energy_tag, symbolic

# --- source scanning ----------------------------------------------------------------------


def scan(code: str) -> tuple[list[int], list[str]]:
    """For every character: bracket depth before it, and its kind: "c" code, "s" string,
    "/" comment. Template strings may span lines; `${}` interpolation is not handled because
    the engine's guard rejects it anyway."""
    depth: list[int] = []
    kind: list[str] = []
    d, i, n = 0, 0, len(code)
    while i < n:
        ch = code[i]
        if ch in "\"'`":
            j = i + 1
            while j < n and code[j] != ch and not (ch != "`" and code[j] == "\n"):
                j += 2 if code[j] == "\\" else 1
            j = min(n, j + 1)
            depth.extend([d] * (j - i))
            kind.extend("s" * (j - i))
            i = j
            continue
        if ch == "/" and code[i : i + 2] in ("//", "/*"):
            j = code.find("\n", i) if code[i + 1] == "/" else code.find("*/", i + 2)
            j = n if j < 0 else (j if code[i + 1] == "/" else j + 2)
            depth.extend([d] * (j - i))
            kind.extend("/" * (j - i))
            i = j
            continue
        depth.append(d)
        kind.append("c")
        if ch in "([{":
            d += 1
        elif ch in ")]}":
            d = max(0, d - 1)
        i += 1
    return depth, kind


_STACK = re.compile(r"^(?:\$\s*:\s*)?stack\s*\(", re.M)


def _dedent(text: str, cols: int) -> str:
    lines = text.split("\n")
    out = [lines[0]]
    for line in lines[1:]:
        lead = len(line) - len(line.lstrip(" \t"))
        out.append(line[min(lead, cols) :])
    return "\n".join(out)


def _comments(code: str, kind: list[str], lo: int, hi: int) -> list[tuple[int, str]]:
    """Line comments inside code[lo:hi] as (position, text)."""
    out, j = [], lo
    while j < hi:
        if kind[j] == "/":
            k = j
            while k < hi and kind[k] == "/":
                k += 1
            if code[j : j + 2] == "//":
                out.append((j, code[j:k].strip()))
            j = k
        else:
            j += 1
    return out


def normalise(code: str) -> str | None:
    """Rewrite top-level `stack(a, b, ...)` statements as one `$:` layer per argument, so every
    voice becomes a block the editor can mask. A method chain after the stack is appended to
    each layer. Returns None when there is nothing to rewrite. The result must be checked
    against the original with `same_events`: this is a textual transformation."""
    depth, kind = scan(code)
    n = len(code)
    out: list[str] = []
    pos = 0
    for m in _STACK.finditer(code):
        if m.start() < pos or depth[m.start()] != 0 or kind[m.start()] != "c":
            continue
        open_ = m.end() - 1
        close = next((j for j in range(open_ + 1, n) if kind[j] == "c" and code[j] == ")" and depth[j] == 1), None)
        if close is None:
            return None
        # The statement runs on through continuation lines: a method chain after the stack.
        end = code.find("\n", close)
        end = n if end < 0 else end
        while end < n:
            nxt = code.find("\n", end + 1)
            nxt = n if nxt < 0 else nxt
            if depth[end] > 0 or code[end + 1 : nxt].lstrip(" \t").startswith("."):
                end = nxt
            else:
                break
        chain = "".join(code[j] for j in range(close + 1, end) if kind[j] != "/")
        chain = re.sub(r"\s*\n\s*", "", chain).strip().rstrip(";").strip()
        if chain and not chain.startswith("."):
            return None
        seps = [j for j in range(open_ + 1, close) if kind[j] == "c" and code[j] == "," and depth[j] == 1]
        bounds = [open_] + seps + [close]
        layers: list[tuple[list[str], str]] = []
        for a, b in zip(bounds, bounds[1:]):
            lo, hi = a + 1, b
            code_idx = [j for j in range(lo, hi) if kind[j] != "/" and not code[j].isspace()]
            notes = _comments(code, kind, lo, hi)
            # A comment on the same line as the separating comma describes the previous argument.
            line_end = code.find("\n", lo, hi)
            if notes and layers and (line_end < 0 or notes[0][0] < line_end) and not (code_idx and code_idx[0] < notes[0][0]):
                trailing = notes.pop(0)[1]
                if not layers[-1][0]:
                    layers[-1][0].append(trailing)
            if not code_idx:
                continue  # trailing comma or a commented-out argument
            first, last = code_idx[0], code_idx[-1]
            above = [text for at, text in notes if at < first]
            col = first - (code.rfind("\n", 0, first) + 1)
            expr = "".join(code[j] for j in range(first, last + 1) if kind[j] != "/")
            expr = "\n".join(l.rstrip() for l in _dedent(expr, col).split("\n") if l.strip())
            layers.append((above, expr))
        if len(layers) < 2:
            continue
        before = code[pos : m.start()]
        if before.strip() and not before.endswith("\n\n"):
            before += "\n"  # keep a title comment in the header instead of gluing it to the first layer
        out.append(before)
        out.append("".join("".join(c + "\n" for c in cm) + f"$: {expr}{chain}\n\n" for cm, expr in layers))
        pos = end
        while pos < n and code[pos] == "\n":
            pos += 1
    if not out:
        return None
    out.append(code[pos:])
    return "".join(out).rstrip("\n") + "\n"


def event_signature(haps: list[dict[str, Any]]) -> list[tuple]:
    """Order-independent description of an event list, ignoring which layer an event came from."""
    sig = []
    for h in haps:
        items = tuple(sorted((k, round(v, 5) if isinstance(v, float) else v) for k, v in h.items() if k not in ("b", "e", "id")))
        sig.append((round(h["b"], 5), round(h["e"], 5), repr(items)))
    return sorted(sig)


def same_events(a: dict[str, Any], b: dict[str, Any]) -> bool:
    return bool(a.get("ok") and b.get("ok")) and abs(a["cps"] - b["cps"]) < 1e-9 and event_signature(a["haps"]) == event_signature(b["haps"])


# --- header tags --------------------------------------------------------------------------

TAG = re.compile(r"^// @(\w+) (.*)$")
TAG_ORDER = ("style", "key", "cpm", "energy", "intent", "last")


def header(tags: dict[str, Any]) -> str:
    """Comment header the model reads before the program: `// @key C:minor` and so on."""
    lines = []
    for k in TAG_ORDER:
        v = tags.get(k)
        if v is None or v == "" or v == "none":
            continue
        if k == "energy":
            v = f"{float(v):.1f}"
        elif k == "cpm":
            v = f"{float(v):g}"
        elif k == "last":  # the edits before this one, newest last: the session's memory (a list of notes, or one line)
            v = "; ".join(" ".join(str(x).split()).rstrip(".;") for x in ([v] if isinstance(v, str) else v) if str(x).strip())[:240]
            if not v:
                continue
        lines.append(f"// @{k} {v}\n")
    return "".join(lines)


def strip_header(code: str) -> str:
    lines = code.splitlines(keepends=True)
    i = 0
    while i < len(lines) and TAG.match(lines[i].rstrip("\n")):
        i += 1
    return "".join(lines[i:])


_STYLE_CUT = re.compile(r"\s+[—–-]\s+|\s+in\s+[A-G][b#]?m?\b|\s*[,(]|\bkey of\b", re.I)
_NOT_STYLE = re.compile(r"\b(chords?|progression|drums?|kick|bass|melody|pattern|section|intro|verse|loop|piece|track|bpm|piano|pads?|constants?|harmony|hats?|lead|setup|tempo|variables?)\b", re.I)


def style_of(code: str) -> str | None:
    """A style tag from the program's own title comment ("// Dance Pop"), when it has one that
    reads like a genre. About a quarter of Strudel-Synth programs do."""
    for b in B.split(code):
        if b.kind != "header":
            break
        for line in b.text.splitlines():
            t = line.strip()
            if not t.startswith("//"):
                continue
            t = _STYLE_CUT.split(t.lstrip("/").strip())[0].strip().lower()
            t = re.sub(r"[^a-z0-9&' /-]", "", t).strip()
            return t if 3 <= len(t) <= 40 and not _NOT_STYLE.search(t) else None
    return None


def tags_of(sym: dict[str, Any], cps: float, energy: float | None = None) -> dict[str, Any]:
    tags: dict[str, Any] = {"cpm": round(cps * 60, 2)}
    if sym.get("key") not in (None, "none") and sym.get("key_strength", 0) >= 0.5:
        tags["key"] = sym["key"]
    if energy is not None:
        tags["energy"] = round(energy, 2)
    return tags


# --- corpus pass --------------------------------------------------------------------------


def code_hash(code: str) -> str:
    return hashlib.sha1(re.sub(r"\s+", " ", code).strip().encode()).hexdigest()


def assign_split(h: str, bench: float = 0.03, val: float = 0.03) -> str:
    """Split by content hash, so identical programs can never sit on both sides."""
    x = int(h[:8], 16) / 0xFFFFFFFF
    return "bench" if x < bench else "val" if x < bench + val else "train"


def process(engine, pid: str, code: str, cycles: int = 4) -> dict[str, Any]:
    """Check one program, normalise it if that preserves its events, and measure it."""
    rec: dict[str, Any] = {"id": pid, "ok": False}
    ev = engine.events(code, cycles=cycles)
    if not ev.get("ok"):
        rec.update(stage=ev.get("stage"), error=str(ev.get("error"))[:200])
        return rec
    form = "layers" if any(b.kind == "layer" for b in B.split(code)) else "other"
    norm = normalise(code)
    if norm is not None:
        ev2 = engine.events(norm, cycles=cycles)
        if same_events(ev, ev2):
            code, ev, form = norm, ev2, "normalised"
    sym = symbolic(ev["haps"], ev["cps"], cycles)
    blocks = B.split(code)
    layer_blocks = [b for b in blocks if b.kind == "layer" and not b.muted]
    dens = energy_tag(sym.get("events_per_second", 0.0))
    h = code_hash(code)
    rec.update(
        ok=True, code=code, form=form, hash=h, split=assign_split(h), cps=ev["cps"], unknown=ev["unknownSounds"],
        invalid=ev.get("invalidEvents", []),
        layers=len(layer_blocks), commented=sum(1 for b in layer_blocks if b.comment), chars=len(code),
        sym={k: v for k, v in sym.items() if k != "density_by_voice"}, density=round(dens, 3),
    )
    return rec


def build_corpus(engine, items: Iterable[tuple[str, str]], out: Path, workers: int = 4, done: set[str] | None = None) -> dict[str, int]:
    """Run `process` over (id, code) pairs and append one JSON line each to `out`."""
    out.parent.mkdir(parents=True, exist_ok=True)
    tally = {"total": 0, "ok": 0, "normalised": 0, "unknown": 0}
    todo = [(i, c) for i, c in items if not done or i not in done]
    with out.open("a") as f, ThreadPoolExecutor(workers) as pool:
        for rec in pool.map(lambda t: process(engine, *t), todo):
            tally["total"] += 1
            tally["ok"] += rec["ok"]
            tally["normalised"] += rec.get("form") == "normalised"
            tally["unknown"] += bool(rec.get("unknown"))
            tally["invalid"] = tally.get("invalid", 0) + bool(rec.get("invalid"))
            f.write(json.dumps(rec, default=float) + "\n")
    return tally


def read_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    with Path(path).open() as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def usable(rec: dict[str, Any], min_layers: int = 0) -> bool:
    """Programs fit to train on: they evaluate, every sound exists, and they make sound events."""
    return (bool(rec.get("ok")) and not rec.get("unknown") and not rec.get("invalid") and rec["sym"]["events"] > 0
            and rec["layers"] >= min_layers and rec["chars"] <= 4000)


# --- benchmark ----------------------------------------------------------------------------


def infill_example(rec: dict[str, Any], rng: random.Random, energy: float | None = None) -> dict[str, Any] | None:
    """One held-out program with one layer removed. The layer's own comment stays in the prefix."""
    blocks = B.split(rec["code"])
    idx = [i for i in B.layers(blocks) if not blocks[i].muted]
    if len(idx) < 3:
        return None
    commented = [i for i in idx if blocks[i].comment]
    i = rng.choice(commented or idx)
    prefix, suffix = B.infill_context(blocks, i)
    return {
        "id": rec["id"], "index": i, "n_layers": len(idx), "comment": blocks[i].comment,
        "prefix": prefix, "suffix": suffix, "target": blocks[i].body,
        "ablated": B.join(B.remove(blocks, i)), "code": rec["code"],
        "tags": tags_of(rec["sym"], rec["cps"], energy if energy is not None else rec.get("energy")),
    }


def build_bench(records: Iterable[dict[str, Any]], n: int = 300, seed: int = 0, accept=None) -> list[dict[str, Any]]:
    """Held-out infill items. `accept(example)` can veto an item; the CLI uses it to keep only
    programs whose own layer passes every gate of the reward, so that a pass rate on the bench
    is a statement about the fill and not about the program around it."""
    rng = random.Random(seed)
    pool = sorted((r for r in records if r.get("split") == "bench" and usable(r, 3) and r["form"] in ("layers", "normalised")), key=lambda r: r["id"])
    rng.shuffle(pool)
    out = []
    for rec in pool:
        ex = infill_example(rec, rng)
        if ex and len(ex["target"].strip()) >= 8 and (accept is None or accept(ex)):
            out.append(ex)
        if len(out) >= n:
            break
    return out
