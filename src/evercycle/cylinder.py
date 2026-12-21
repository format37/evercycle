"""A logged session as one Strudel program (a music box cylinder), and as one WAV file.

    python -m evercycle.cylinder runs/stream/20261221-013150                    # -> cylinder.js
    python -m evercycle.cylinder runs/stream/20261221-013150 --from 16 --to 30 --wav
    python -m evercycle.cylinder runs/stream/20261221-013150 --bars 16 --wav --out rain.js

Every kept version of the session (runs/stream/ or runs/evolve/, the folder or its steps.jsonl)
becomes one section of `arrange(...)`, as long as it played: the time between its edit and the
next one, in cycles and on the 4-cycle lines the player swaps code on, or `--bars` cycles each.
Each section is shifted with `.early(start)` so it plays from the cycle it was at in the session,
as the player did. Paste the file into https://strudel.cc and press play: it plays the session
once in about its own time, then from the top. It loads the public sample packs the session used
(`samples('github:...')`, pinned to the engine's commit). There a pack may replace a strudel.cc
sound of the same name, which our engine never lets it do (packs.mjs).

`--wav` renders every version over its own cycles with the engine and joins the pieces with a
10 ms crossfade. Reverb and delay tails that ran over an edit in the player are cut there.
"""

from __future__ import annotations

import argparse
import re
from fractions import Fraction
from pathlib import Path
from typing import Any

import numpy as np

from . import audio as A
from . import blocks as B
from . import judge as J
from .engine import PROJECT_DIR, EngineClient, EngineProcess
from .stream import read_log

TEMPO = re.compile(r"^\s*set(cpm|cps)\(\s*([0-9.\s/*+-]+)\s*\)\s*;?\s*$", re.M)
LABEL = re.compile(r"^\s*[A-Za-z_$][\w$]*\s*:\s*")
QUANTIZE = 4  # cycles: the player swaps code on these lines (stream.py pushes with quantize 4)


def cpm(code: str) -> float | None:
    """The tempo the program sets, in cycles a minute."""
    m = TEMPO.search(code)
    if not m or not re.fullmatch(r"[0-9.\s/*+-]+", m.group(2)):
        return None
    try:
        v = float(eval(m.group(2), {"__builtins__": {}}, {}))  # digits and arithmetic only, checked above
    except (SyntaxError, ZeroDivisionError, TypeError):
        return None
    return v if m.group(1) == "cpm" else v * 60


def versions(path: Path, start: int = 0, end: int | None = None) -> list[dict[str, Any]]:
    kept = [r for r in read_log(path) if r.get("accepted") and r.get("code")]
    out = []
    for i, r in enumerate(kept):  # evolve logs a step that kept nothing as accepted=False: no new version
        if out and r["code"] == out[-1]["code"]:
            continue
        out.append({**r, "version": len(out)})
    return out[start: None if end is None else end + 1]


def lengths(vs: list[dict[str, Any]], bars: int | None = None, tail: int = 16) -> list[int]:
    """Cycles each version played: the time to the next edit on the player's 4-cycle lines, or `bars`."""
    out = []
    for i, v in enumerate(vs):
        if bars:
            out.append(bars)
        elif i + 1 < len(vs) and vs[i + 1].get("t") is not None and v.get("t") is not None:
            c = (vs[i + 1]["t"] - v["t"]) * (cpm(v["code"]) or 120 / 4) / 60
            out.append(max(QUANTIZE, round(c / QUANTIZE) * QUANTIZE))
        else:
            out.append(tail)
    return out


def section(code: str) -> str:
    """One program as one expression: its declarations kept in a scope of their own, its layers stacked."""
    decls, layers = [], []
    for b in B.split(code):
        if b.kind == "header":
            text = TEMPO.sub("", b.text).strip()
            if text:
                decls.append(text)
        elif not b.muted:
            body = LABEL.sub("", b.body.strip(), count=1).rstrip().rstrip(";")
            comment = " ".join((b.comment or "").split())
            layers.append((f"// {comment}\n" if comment else "") + body)
    inner = "stack(\n" + ",\n".join(_indent(x, 2) for x in layers) + "\n)"
    if not decls:
        return inner
    return "(() => {\n" + _indent("\n".join(decls), 2) + "\n  return " + inner.replace("\n", "\n  ") + "\n})()"


def _indent(text: str, n: int) -> str:
    return "\n".join((" " * n + line) if line.strip() else line for line in text.splitlines())


def public_packs() -> list[dict[str, str]]:
    """id, repo and pinned commit of each public pack, as engine/src/packs.mjs lists them."""
    text = (PROJECT_DIR / "engine" / "src" / "packs.mjs").read_text()
    return [{"id": m[0], "repo": m[1], "ref": m[2]} for m in re.findall(r"id: '([\w.-]+)', repo: '([\w./-]+)', ref: '([0-9a-f]+)'", text)]


def packs_used(engine: EngineClient, vs: list[dict[str, Any]], lens: list[int]) -> list[str]:
    """Ids of the public packs whose sounds the versions play."""
    tags = {s["name"]: s.get("tag", "") for s in engine.sounds()}
    used: set[str] = set()
    at = 0
    for v, n in zip(vs, lens):
        ev = engine.events(v["code"], cycles=min(n, 16), start=at)
        at += n
        for h in ev.get("haps") or []:
            s, bank = h.get("s"), h.get("bank")
            for name in ([f"{bank}_{s}"] if bank else []) + [s]:
                if isinstance(name, str) and tags.get(name, "").startswith("pack:"):
                    used.add(tags[name][5:])
                    break
    return sorted(used)


def cylinder(vs: list[dict[str, Any]], lens: list[int], source: str = "", packs: list[dict[str, str]] | None = None) -> str:
    tempos = [cpm(v["code"]) for v in vs]
    base = next((t for t in tempos if t), 30.0)
    starts = [sum(lens[:i]) for i in range(len(vs))]
    # A section starts at its own cycle of the session: positions are counted from the first version
    # chosen, so a cylinder cut from the middle starts where that version did in the session.
    offset = vs[0].get("at_cycle", 0)
    head = [f"// {source}: {len(vs)} versions, {sum(lens)} cycles, {base * 4:g} bpm, about {sum(lens) / base:.1f} minutes.",
            "// Made by evercycle.cylinder. Paste into https://strudel.cc and press play: each section plays one version",
            "// for as long as it played in the session, then the whole set repeats."]
    if any(t and abs(t - base) > 1e-6 for t in tempos):
        head.append(f"// The session changed tempo ({', '.join(sorted({f'{t * 4:g}' for t in tempos if t}))} bpm): here all of it plays at {base * 4:g}.")
    lines = head + [""]
    for p in packs or []:
        lines.append(f"samples('github:{p['repo']}/{p['ref']}')  // {p['id']}")
    lines += [f"setcpm({Fraction(base * 4).limit_denominator(1000)}/4)", ""]
    for v, n, s in zip(vs, lens, starts):
        note = (v.get("note") or "").replace("\n", " ")[:150]
        lines += [f"// version {v['version']}, cycle {s} for {n}: {note}", f"const v{v['version']:02d} = {section(v['code'])}", ""]
    lines.append("arrange(")
    lines += [f"  [{n}, v{v['version']:02d}.early({s + offset})]," for v, n, s in zip(vs, lens, starts)]
    lines.append(")")
    return "\n".join(lines) + "\n"


def render(engine: EngineClient, vs: list[dict[str, Any]], lens: list[int], sr: int = 44100, fade_s: float = 0.01,
           say=print) -> np.ndarray:
    """Every version over its own cycles of the session, joined with a short crossfade."""
    out: np.ndarray | None = None
    at = vs[0].get("at_cycle", 0)
    fade = int(fade_s * sr)
    for v, n in zip(vs, lens):
        pieces = []
        for c0 in range(0, n, 64):  # a long section in parts, so that one offline render stays small
            res = engine.render(v["code"], cycles=min(64, n - c0), start=at + c0, sample_rate=sr)
            if not res.get("ok"):
                raise ValueError(f"version {v['version']} does not render: {res.get('error')}")
            x, rate = A.decode_wav(res["wav"])
            if rate != sr:
                raise ValueError(f"the engine rendered at {rate} Hz, not {sr}")
            pieces.append(x)
        x = np.concatenate(pieces)
        at += n
        if out is None or len(out) < fade or len(x) < fade:
            out = x if out is None else np.concatenate([out, x])
        else:
            ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]
            out[-fade:] = out[-fade:] * (1 - ramp) + x[:fade] * ramp
            out = np.concatenate([out, x[fade:]])
        say(f"  version {v['version']:3d}: {n} cycles, {len(out) / sr:.0f} s so far")
    assert out is not None
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.cylinder", description=__doc__.split("\n\n")[0])
    ap.add_argument("session", type=Path, help="a run folder of runs/stream/ or runs/evolve/, or its steps.jsonl")
    ap.add_argument("--from", dest="start", type=int, default=0, help="the first version (0 the opening)")
    ap.add_argument("--to", dest="end", type=int, help="the last version (the last of the session when left out)")
    ap.add_argument("--bars", type=int, help="cycles each version plays (as it played in the session when left out)")
    ap.add_argument("--tail", type=int, default=16, help="cycles the last version plays")
    ap.add_argument("--out", type=Path, help="the .js file (cylinder.js in the run folder when left out); the .wav goes next to it")
    ap.add_argument("--wav", action="store_true", help="also render the session to a WAV file with the engine")
    ap.add_argument("--port", type=int, default=8770, help="engine port (started if not already running)")
    a = ap.parse_args(argv)

    folder = a.session if a.session.is_dir() else a.session.parent
    every = versions(a.session)
    if not every:
        ap.error(f"no version in {a.session}")
    all_lens = lengths(every, a.bars, a.tail)
    for v, s in zip(every, [sum(all_lens[:i]) for i in range(len(every))]):
        v["at_cycle"] = s  # the cycle the version came in at, in the whole session
    end = a.end if a.end is not None else len(every) - 1
    vs, lens = every[a.start: end + 1], all_lens[a.start: end + 1]
    if not vs:
        ap.error(f"no version between {a.start} and {end} (the session has 0 to {len(every) - 1})")
    if a.end is not None and a.end < len(every) - 1 and not a.bars:
        lens[-1] = all_lens[a.end]  # cut from the middle: the last version plays as long as it did
    out = a.out or folder / ("cylinder.js" if a.start == 0 and a.end is None else f"cylinder-{a.start}-{end}.js")
    with EngineProcess(port=a.port, pages=2, timeout_s=600) as engine:
        known = {p["id"]: p for p in public_packs()}
        ids = packs_used(engine, vs, lens)
        text = cylinder(vs, lens, f"{folder.name}, versions {vs[0]['version']} to {vs[-1]['version']}", [known[i] for i in ids if i in known])
        out.write_text(text)
        print(f"{out}: {len(vs)} versions, {sum(lens)} cycles, {len(text)} characters" + (f"; packs: {', '.join(ids)}" if ids else ""))
        if a.wav:
            x = render(engine, vs, lens)
            peak = float(np.abs(x).max()) if len(x) else 0.0
            if peak > 0.999:  # the player would clip too; the file is turned down instead
                x = x * (0.999 / peak)
                print(f"turned down by {20 * np.log10(peak / 0.999):.1f} dB: the render went over full scale")
            wav = out.with_suffix(".wav")
            wav.write_bytes(J.wav_bytes(x, 44100))
            print(f"{wav}: {len(x) / 44100 / 60:.1f} minutes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
