"""Sessions collected from artists: one JSON file of complete program states per piece
(docs/session-format-prompt.md).

`load` is tolerant on purpose. Files that went through a chat window arrive with the quotes inside
code strings unescaped and with links in markdown form; both are repaired line by line, which is
safe because the format puts one field on one line.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import wave
from pathlib import Path
from typing import Any

FORMAT = "evercycle-sessions/1"
_FIELD = re.compile(r'^(\s*)"([A-Za-z_]+)":\s*"(.*)"(,?)\s*$')
_ITEM = re.compile(r'^(\s*)"(.*)"(,?)\s*$')
_MD_LINK = re.compile(r"\[[^\]\[\n]*\]\((https?://[^)\s]+)\)")  # [text](url) on one line


def _escape(raw: str) -> str:
    """Make the inside of a JSON string valid: quotes escaped, stray backslashes doubled."""
    out, i = [], 0
    while i < len(raw):
        ch = raw[i]
        if ch == "\\":
            nxt = raw[i + 1 : i + 2]
            if nxt and nxt in '"\\/bfnrt':
                out.append(ch + nxt)
                i += 2
                continue
            if nxt == "u" and re.fullmatch(r"[0-9a-fA-F]{4}", raw[i + 2 : i + 6] or ""):
                out.append(raw[i : i + 6])
                i += 6
                continue
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\t":
            out.append("\\t")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


_STATE = re.compile(r'\{\s*"t":\s*(-?\d+)\s*,\s*"code":\s*"(.*?)"\s*,\s*"note":\s*"(.*?)"\s*\}(?=\s*[,\]])', re.S)


def _string(raw: str) -> str:
    """The text a damaged JSON string was meant to hold."""
    return json.loads('"' + _escape(raw).replace("\n", "\\n") + '"')


def repair(text: str) -> dict[str, Any]:
    """Read a session file that does not parse. States are found by their fixed key order
    (t, code, note), because a note may run over several lines; everything else is repaired line
    by line."""
    text = text.replace("\r\n", "\n")
    text = _MD_LINK.sub(lambda m: m.group(1), text)
    parts = re.split(r'("states":\s*\[)', text)
    states_per_session: list[list[dict[str, Any]]] = []
    rebuilt = [parts[0]]
    for i in range(1, len(parts), 2):
        body = parts[i + 1]
        found = list(_STATE.finditer(body))
        states_per_session.append([{"t": int(m.group(1)), "code": _string(m.group(2)), "note": _string(m.group(3))} for m in found])
        rest = body[found[-1].end():] if found else body
        rebuilt.append('"states": [' + rest.lstrip())
    lines = []
    for line in "".join(rebuilt).split("\n"):
        m = _FIELD.match(line)
        if m:
            line = f'{m.group(1)}"{m.group(2)}": "{_escape(m.group(3))}"{m.group(4)}'
        else:
            m = _ITEM.match(line)
            if m:
                line = f'{m.group(1)}"{_escape(m.group(2))}"{m.group(3)}'
        lines.append(line)
    doc = json.loads("\n".join(lines))
    for session, states in zip(doc.get("sessions", []), states_per_session):
        session["states"] = states
    return doc


def load(path: str | Path) -> tuple[dict[str, Any], bool]:
    """The file as a dict and whether it had to be repaired."""
    text = Path(path).read_text(encoding="utf-8")
    start, end = text.find("{"), text.rfind("}")
    text = text[start : end + 1] if start >= 0 and end > start else text  # drop anything around the object
    try:
        return json.loads(text), False
    except json.JSONDecodeError:
        return repair(text), True


def problems(doc: dict[str, Any]) -> list[str]:
    """What breaks the rules of the format, in words."""
    out = []
    if doc.get("format") != FORMAT:
        out.append(f"format is {doc.get('format')!r}, expected {FORMAT!r}")
    sessions = doc.get("sessions")
    if not isinstance(sessions, list) or not sessions:
        return out + ["no sessions"]
    seen = set()
    for s in sessions:
        sid = s.get("id")
        where = f"session {sid!r}"
        if not isinstance(sid, str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", sid):
            out.append(f"{where}: id must be lower-case letters, digits and hyphens")
        if sid in seen:
            out.append(f"{where}: id used twice")
        seen.add(sid)
        for key in ("artist", "title", "source", "language", "dialect", "setup", "sample_sources", "unknown_names", "transcription", "states"):
            if key not in s:
                out.append(f"{where}: field {key!r} is missing")
        key = s.get("key")
        if key is not None and not re.fullmatch(r"[A-G][#b]?:[a-z]+", str(key)):
            out.append(f"{where}: key {key!r} is not Tonic:mode")
        if s.get("bpm") is not None and not isinstance(s.get("bpm"), (int, float)):
            out.append(f"{where}: bpm is not a number")
        states = s.get("states") or []
        if not states:
            out.append(f"{where}: no states")
        last_t, last_code = None, None
        for i, st in enumerate(states):
            t, code = st.get("t"), st.get("code")
            if not isinstance(code, str) or not code.strip():
                out.append(f"{where}: state {i} has no code")
            if not isinstance(t, int):
                out.append(f"{where}: state {i}: t is not a whole number")
            elif last_t is not None and t <= last_t:
                out.append(f"{where}: state {i}: t does not increase ({last_t} -> {t})")
            if code == last_code:
                out.append(f"{where}: state {i} is identical to the one before")
            last_t, last_code = t if isinstance(t, int) else last_t, code
    return out


# --- putting a file right -----------------------------------------------------------------


def normalise(doc: dict[str, Any]) -> list[str]:
    """Mechanical fixes that change no code: key spelling, neighbouring duplicate states.
    Returns what was done."""
    done = []
    for s in doc.get("sessions", []):
        key = s.get("key")
        if isinstance(key, str) and ":" in key:
            tonic, mode = key.split(":", 1)
            fixed = tonic[:1].upper() + tonic[1:] + ":" + mode.lower()
            if fixed != key:
                s["key"] = fixed
                done.append(f"{s.get('id')}: key {key} -> {fixed}")
        kept, last = [], None
        for st in s.get("states", []):
            if st.get("code") == last:
                done.append(f"{s.get('id')}: dropped the state at t={st.get('t')}, identical to the one before")
                continue
            kept.append(st)
            last = st.get("code")
        s["states"] = kept
    return done


# --- running states ------------------------------------------------------------------------

# Stand-ins used only for listening, when a session names samples from the artist's own disk.
AUDITION_SOUNDS = {
    "wt_comp:sawtooth": "sawtooth",
    "tbd": "RolandTR909_bd", "dbd": "RolandTR909_bd", "cbd": "RolandTR909_bd",
    "csd": "RolandTR909_sd", "dsd": "RolandTR909_sd", "cch": "RolandTR909_hh",
}
_SOUND_ARG = re.compile(r"((?:\bs|\.s|\bsound|\.sound)\(\s*)([\"'`])(.*?)\2", re.S)
_MIDI = re.compile(r"\.midi\((?:[^()]|\([^()]*\))*\)")


def playable(session: dict[str, Any], code: str, sounds: dict[str, str] | None = None) -> str:
    """The program the engine is given for one state: the session's setup without the lines
    that load samples or define functions (the engine's prelude and packs stand for those), the
    state itself without MIDI output, and optionally stand-in sounds."""
    setup = "\n".join(l for l in (session.get("setup") or "").split("\n") if not re.match(r"\s*(samples|register)\(", l))
    code = _MIDI.sub("", (setup + "\n" if setup.strip() else "") + code)
    if sounds:
        def swap(m: re.Match) -> str:
            text = m.group(3)
            for old, new in sorted(sounds.items(), key=lambda kv: -len(kv[0])):
                text = re.sub(rf"(?<![\w]){re.escape(old)}(?![\w])", new, text)
            return m.group(1) + m.group(2) + text + m.group(2)

        code = _SOUND_ARG.sub(swap, code)
    return code


def check(engine, doc: dict[str, Any], sounds: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """Every state through the engine. One row per session: which states evaluate, the errors
    of the others, and the sounds the engine does not have."""
    rows = []
    for s in doc.get("sessions", []):
        row: dict[str, Any] = {"id": s.get("id"), "states": len(s.get("states", [])), "ok": [], "errors": {}, "unknown": set(), "invalid": set()}
        for i, st in enumerate(s.get("states", [])):
            r = engine.events(playable(s, st["code"], sounds), cycles=2)
            if r.get("ok"):
                row["ok"].append(i)
                row["unknown"].update(r.get("unknownSounds", []))
                row["invalid"].update(r.get("invalidEvents", []))
            else:
                row["errors"][i] = f"{r.get('stage')}: {str(r.get('error'))[:140]}"
        row["unknown"], row["invalid"] = sorted(row["unknown"]), sorted(row["invalid"])
        rows.append(row)
    return rows


def audition(engine, session: dict[str, Any], out: Path, cycles: int = 8, sounds: dict[str, str] | None = AUDITION_SOUNDS,
             sample_rate: int = 44100) -> dict[str, Any]:
    """Render the states that evaluate one after another into one WAV, each for `cycles` cycles,
    with a short gap of silence between them. Returns what was rendered and what was left out."""
    import numpy as np

    from . import audio as A

    parts, gains, rendered, skipped, dropped = [], [], [], {}, {}  # gains: the true peak of each state
    k = 0
    for i, st in enumerate(session.get("states", [])):
        r = engine.render(playable(session, st["code"], sounds), cycles=cycles, start=k * cycles, sample_rate=sample_rate, limit=True)
        if not r.get("ok"):
            skipped[i] = f"{r.get('stage')}: {str(r.get('error'))[:120]}"
            continue
        x, _ = A.decode_wav(r["wav"])
        parts += [x, np.zeros((int(0.4 * sample_rate), x.shape[1]), dtype=x.dtype)]
        gains.append(float(r.get("peak", 0.0)))
        rendered.append({"state": i, "t": st.get("t"), "starts_at_s": round(sum(len(p) for p in parts[:-2]) / sample_rate, 1), "note": st.get("note")})
        if r.get("failedEvents"):
            dropped[i] = f"{r['failedEvents']} of {r.get('events')} events silent: {'; '.join(r.get('failures', []))[:160]}"
        k += 1
    if parts:
        out.parent.mkdir(parents=True, exist_ok=True)
        pcm = (np.clip(np.concatenate(parts), -1, 1) * 32767).astype("<i2")
        with wave.open(str(out), "wb") as w:
            w.setnchannels(pcm.shape[1])
            w.setsampwidth(2)
            w.setframerate(sample_rate)
            w.writeframes(pcm.tobytes())
    return {"id": session.get("id"), "wav": str(out) if parts else None, "rendered": rendered, "skipped": skipped, "silent_events": dropped,
            "peak": round(max(gains), 2) if gains else None}


def main(argv: list[str] | None = None) -> int:
    from .engine import EngineProcess

    ap = argparse.ArgumentParser(prog="evercycle.sessions")
    ap.add_argument("cmd", choices=["normalise", "check", "audition"])
    ap.add_argument("path", help="a session file or a folder of them")
    ap.add_argument("--prelude", help="page code the sessions rely on, e.g. an artist's prebake file")
    ap.add_argument("--packs", nargs="*", default=[], help="folders with a strudel.json sample map")
    ap.add_argument("--out", help="audition: folder for the WAV files and the report")
    ap.add_argument("--cycles", type=int, default=8)
    ap.add_argument("--no-stand-ins", action="store_true", help="audition: do not replace samples that are missing")
    ap.add_argument("--port", type=int, default=8780)
    args = ap.parse_args(argv)
    root = Path(args.path)
    files = sorted(root.glob("*.json")) if root.is_dir() else [root]

    if args.cmd == "normalise":
        keep = root.parent / "_as-received" / root.name if root.is_dir() else root.parent / "_as-received"
        keep.mkdir(parents=True, exist_ok=True)
        for f in files:
            doc, repaired = load(f)
            done = normalise(doc)
            if not (keep / f.name).exists():
                shutil.copy2(f, keep / f.name)  # the file as it arrived
            f.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"{f.name}: {'repaired, ' if repaired else ''}{len(done)} fixes" + "".join(f"\n   {d}" for d in done))
            for p in problems(doc):
                print(f"   still: {p}")
        return 0

    sounds = None if args.no_stand_ins else AUDITION_SOUNDS
    with EngineProcess(port=args.port, pages=2, prelude=args.prelude, packs=args.packs, timeout_s=120) as engine:
        info = engine.health().get("engine") or {}
        print(f"engine: {info.get('sounds')} sounds, {info.get('scope')} names")
        if args.cmd == "check":
            for f in files:
                doc, _ = load(f)
                for row in check(engine, doc):
                    print(f"{f.name}: {len(row['ok'])}/{row['states']} states evaluate; unknown sounds: {' '.join(row['unknown']) or '-'}")
                    for i, err in row["errors"].items():
                        print(f"   state {i}: {err}")
                    for msg in row["invalid"]:
                        print(f"   refused events: {msg}")
            return 0
        out = Path(args.out or (root if root.is_dir() else root.parent) / "audition")
        lines = ["# Audition", "", f"Each state plays for {args.cycles} cycles, then 0.4 s of silence. Stand-in sounds: "
                 + (", ".join(f"`{k}` -> `{v}`" for k, v in AUDITION_SOUNDS.items()) if sounds else "none") + ".", ""]
        for f in files:
            doc, _ = load(f)
            for s in doc.get("sessions", []):
                res = audition(engine, s, out / f"{s.get('id')}.wav", cycles=args.cycles, sounds=sounds)
                lines += [f"## {s.get('title')} ({f.name})", "", f"Source: {(s.get('source') or {}).get('url')}", ""]
                lines.append(f"`{Path(res['wav']).name}`: {len(res['rendered'])} of {len(s.get('states', []))} states"
                             + (f". Its mix peaks at {res['peak']:g} times full scale; the file is soft-limited there, where a browser would clip."
                                if res["peak"] and res["peak"] > 1 else ".")
                             if res["wav"] else "Nothing could be rendered.")
                lines += [""] + [f"- {r['starts_at_s']:>6} s  state {r['state']} (t={r['t']}): {r['note']}" for r in res["rendered"]]
                lines += [f"- left out, state {i}: {why}" for i, why in res["skipped"].items()]
                lines += [f"- state {i}: {why}" for i, why in res["silent_events"].items()] + [""]
                print(f"{f.name}: {len(res['rendered'])}/{len(s.get('states', []))} states rendered" + (f" -> {res['wav']}" if res["wav"] else ""))
        (out / "README.md").write_text("\n".join(lines) + "\n")
        print(f"report: {out / 'README.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
