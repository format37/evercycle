"""GPT-6.3 Astra as a listening judge: it hears one clip or two and answers in a fixed JSON shape.

    python -m evercycle.judge rate CLIP... --style trance
    python -m evercycle.judge compare A B
    python -m evercycle.judge steps data/sessions/audition/switchangel --session cold
    python -m evercycle.judge runs runs/depth1/c0.5-fnone --pairs both          # kept steps, and opening against end
    python -m evercycle.judge runs runs/a/s0 runs/b/s0 --pairs versus           # where two runs of one seed ended
    python -m evercycle.judge usage

A CLIP is a 16-bit WAV file or a part of one, `file.wav@16.4-32.4` in seconds. `steps` takes a
folder written by `evercycle.sessions audition` and compares every state with the one after it.
`runs` takes logged sessions of either loop and renders the versions again from the log.
`--dry-run` shows the calls and what they should cost without making them.

Offline only: it judges iterations in place of a listener or beside one and can rank rollouts
(docs/kickoff.md, decision 10), and it does not belong in `critics.load(reward=...)`.

How the API is used (checked on 20 Dec 2026, docs/research.md): the Responses API takes audio as an
`input_audio` part holding a base64 data URL and returns the shape given as a strict JSON schema in
`text.format`. Clips are brought to one loudness first. A pair is asked about once in each order,
because a judge that favours a position would otherwise look like a judge with a preference.
The model hears the mono sum of a stereo clip: a signal that exists only as the difference of
the two channels comes back as silence, so panning and width are outside what it can judge.

Money: every call is appended to runs/judge/usage.jsonl with its tokens and cost. There is no
budget unless one is set (EC_JUDGE_BUDGET_USD, or --budget for one run): Alex watches the spend
with a limit watcher of their own (20 Dec 2026). With one set, the most a call can cost is held
against it before the call, so calls running side by side cannot pass it together. Rate-limit
headers are followed, and a billing error stops every later call.

`Judge.ask` is the one door to the API for the whole project (CLAUDE.md): evercycle.evolve sends
its writing calls through it too, with its own instructions. A long text that many calls share
goes in as `prefix` and is read from the prompt cache at a twentieth of the input price.
"""

from __future__ import annotations

import argparse
import base64
import contextlib
import io
import json
import math
import os
import random
import re
import statistics
import threading
import time
import urllib.error
import urllib.request
import wave
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import numpy as np

from .critics import TARGET_LUFS
from .engine import PROJECT_DIR

MODEL = "gpt-6.3-astra"
URL = "https://api.openai.com/v1/responses"
# USD per million tokens, from the model page on 20 Dec 2026. Reasoning tokens are output tokens.
PRICES = {"gpt-6.3-astra": {"input": 8.0, "cached": 0.40, "cache_write": 10.0, "output": 40.0},
          # text only, for writing in bulk (evercycle.qa); standard prices of 21 Dec 2026, a cache write at 1.25 times the input as above
          "gpt-6.1-terra": {"input": 1.0, "cached": 0.05, "cache_write": 1.25, "output": 5.0},
          "gpt-6-luna": {"input": 0.10, "cached": 0.01, "cache_write": 0.125, "output": 0.50}}
# Measured on usage.input_tokens (the guide says 1,200 a minute). Sample rate and channels do not change it.
AUDIO_TOKENS_PER_S = 20.5
OUTPUT_CAP = {"low": 1500, "medium": 4000, "high": 8000, "xhigh": 16000, "max": 32000}  # max_output_tokens for each effort
TYPICAL_OUTPUT = 350  # tokens of one answer, used until the ledger holds calls of the same kind
CACHE_MIN_TOKENS = 1024  # a shorter prefix is not cached
PREFIX_CHARS_PER_TOKEN = 2.6  # measured on the writer's guide of evercycle.evolve: code and sound names, not prose
DAILY_BUDGET_USD: float | None = None  # USD a day that calls may cost; None is no limit (it was 5 until 20 Dec 2026)
LEDGER = PROJECT_DIR / "runs" / "judge" / "usage.jsonl"
MIN_CLIP_S, MAX_CLIP_S = 1.0, 20 * 60.0  # the API takes 20 minutes a recording,
MAX_INLINE = 36 * 2**20  # 50 MiB for a data URL with its base64, which is 36 MiB of WAV,
MAX_REQUEST = 60 * 2**20  # and 64 MiB of decoded audio in one request
BILLING = {"insufficient_quota", "credit_balance_exhausted", "organization_spend_limit_exceeded", "project_spend_limit_exceeded",
           "api_key_spend_limit_exceeded", "organization_usage_limit_exceeded"}
AXES = ("groove", "sound_design", "musicality", "mix")
PARTS = ["kick", "snare_or_clap", "hats", "percussion", "breakbeat", "bass", "lead", "arp", "pad_or_chords", "stab", "vocal", "noise_or_fx"]
MARGIN = {"none": 0.0, "slight": 1 / 3, "clear": 2 / 3, "large": 1.0}
DECIDE = 0.2  # a pair is called for one clip when the mean lean of its runs is at least this far from zero

INSTRUCTIONS = """\
You are the listening judge of evercycle, a system that plays endless electronic dance music by editing a live-coded Strudel program over and over: drums, bass and synth parts written as pattern code and played by a browser synthesiser. Your answers decide which edits are kept and which model is trained further, so every statement has to come from what you hear in the recording, not from what such music usually contains. If you cannot hear something, say so.

What you are given
- Short loops, a few bars long, cut from a set that never stops. Judge each as a moment of a live set: a loop is not worse for having no intro, breakdown or ending.
- The clips were rendered offline and brought to the same loudness. Do not prefer a clip for sounding louder, and do not expect room sound or an audience.
- A set is built up layer by layer, so a clip can hold a single part. Judge what is there.

What to listen for
- groove: the rhythm. Do drums and bass lock into a pulse that drives the music? Syncopation, swing, ducking and movement count for it; a rhythm that drags, stumbles or stands still counts against it.
- sound_design: the sounds themselves. Shaped and moving (envelopes, filter sweeps, modulation, layering, effects used with a purpose) against static, thin or raw (a bare oscillator, an untreated stock sample).
- musicality: the notes. A recognisable bassline, melody or harmonic idea, parts that agree in key, tension and release, against aimless, clashing or stuck notes. Drums alone have nothing to offer here: mark them low.
- mix: balance and clarity. A controlled low end, parts that can be told apart, nothing harsh, muddy, buried or distorted by accident. Distortion that clearly is the sound, such as an overdriven bass, belongs to sound_design.
- style_fit, only when a target style is named: how well tempo, drum pattern and sounds match that style.
- overall: how much a listener who likes this kind of music would enjoy this moment of a live set.

Scores run from 1 to 10
1-2 broken or unpleasant: noise, silence, heavy accidental clipping, clashing notes.
3-4 it runs but sounds like a first patch: flat, thin, empty or aimless.
5-6 competent and ordinary.
7-8 good: what a skilled live coder plays on stage.
9-10 outstanding: it would stand in a released track.
Use the whole scale; do not settle in the middle to be safe."""

RATE_TASK = "Rate this clip."
COMPARE_TASK = """\
Compare clip A and clip B. They may be two versions of one loop that differ by a single edit (a part added or removed, a filter opened, a pattern changed), or two unrelated loops. Which of them is played first says nothing about which is better or which came first in the set.
Describe each, say what is audibly different, then choose on every criterion and overall. Answer "same" where you hear no difference that matters to a listener: a forced choice is worse than "same"."""


class JudgeError(RuntimeError):
    pass


class BudgetError(JudgeError):
    pass


def setting(name: str) -> str | None:
    """A value from the environment, else from the project's .env file."""
    if os.environ.get(name):
        return os.environ[name]
    env = PROJECT_DIR / ".env"
    for line in env.read_text().splitlines() if env.exists() else []:
        key, sep, value = line.partition("=")
        if sep and key.strip() == name:
            return value.strip().strip("\"'") or None
    return None


def today() -> str:
    return time.strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------------------- audio


@dataclass
class Clip:
    x: np.ndarray  # (frames, channels), float32 in [-1, 1]
    sr: int
    name: str = "clip"

    @property
    def seconds(self) -> float:
        return len(self.x) / self.sr


_SPAN = re.compile(r"^(.+)@(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)?$")


def load_clip(spec: str | Path) -> Clip:
    """`file.wav`, or `file.wav@START-END` in seconds; END may be left out."""
    spec = str(spec)
    m = None if Path(spec).exists() else _SPAN.match(spec)
    path, start, end = (m[1], float(m[2]), float(m[3]) if m[3] else None) if m else (spec, 0.0, None)
    with wave.open(path, "rb") as w:
        if w.getsampwidth() != 2:
            raise ValueError(f"{path}: expected 16-bit PCM")
        sr, ch = w.getframerate(), w.getnchannels()
        first = min(int(start * sr), w.getnframes())
        w.setpos(first)
        count = w.getnframes() - first if end is None else max(0, int(end * sr) - first)
        x = np.frombuffer(w.readframes(count), dtype="<i2").astype(np.float32) / 32768.0
    return Clip(x.reshape(-1, ch), sr, Path(path).name + spec[len(path):])


def wav_bytes(x: np.ndarray, sr: int) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(x, -1.0, 1.0) * 32767.0).astype("<i2").tobytes())
    return buf.getvalue()


def level_match(clips: list[Clip], target: float = TARGET_LUFS) -> list[Clip]:
    """The clips at one loudness (ITU-R BS.1770): `target`, or as far below it as the peakiest of
    them needs to stay under full scale. A listener who hears one clip louder tends to prefer it."""
    import pyloudnorm

    loud = []
    for c in clips:
        if not MIN_CLIP_S <= c.seconds <= MAX_CLIP_S:
            raise ValueError(f"{c.name}: {c.seconds:.1f} s; a clip must last between {MIN_CLIP_S:g} s and {MAX_CLIP_S / 60:g} minutes")
        peak = float(np.abs(c.x).max())
        lufs = pyloudnorm.Meter(c.sr).integrated_loudness(c.x.astype(np.float64)) if peak > 1e-6 else float("-inf")
        loud.append((lufs, peak))
    reach = [lufs + 20 * np.log10(0.99 / peak) for lufs, peak in loud if np.isfinite(lufs)]  # the loudest each can go
    level = min([target, *reach])
    return [Clip((c.x * 10 ** ((level - lufs) / 20)).astype(np.float32), c.sr, c.name) if np.isfinite(lufs) else c
            for c, (lufs, _) in zip(clips, loud)]


def encode(clips: list[Clip]) -> list[bytes]:
    """WAV bytes of each clip, in mono if that is what it takes to fit one request."""
    for mono in (False, True):
        wavs = [wav_bytes(c.x.mean(axis=1, keepdims=True) if mono else c.x, c.sr) for c in clips]
        if max(map(len, wavs)) <= MAX_INLINE and sum(map(len, wavs)) <= MAX_REQUEST:
            return wavs
    raise ValueError(f"{sum(c.seconds for c in clips) / 60:.1f} minutes of audio do not fit one request: cut shorter clips")


_FILE = re.compile(r"^`([^`]+\.wav)`: ")
_STATE = re.compile(r"^-\s+([\d.]+) s\s+state (\d+) \(t=-?\d+\): (.*)$")


def audition_clips(folder: str | Path) -> dict[str, list[tuple[Clip, dict[str, Any]]]]:
    """The WAV files of `evercycle.sessions audition` cut back into their states, with the note of
    each from the report beside them: {file name: [(clip, {"state", "start", "note"})]}."""
    folder = Path(folder)
    text = (folder / "README.md").read_text()
    m = re.search(r"then ([\d.]+) s of silence", text)
    gap_s = float(m[1]) if m else 0.4
    listed: dict[str, list[dict[str, Any]]] = {}
    rows = None
    for line in text.splitlines():
        if line.startswith("## "):
            rows = None
        elif m := _FILE.match(line):
            rows = listed.setdefault(m[1], [])
        elif rows is not None and (m := _STATE.match(line)):
            rows.append({"state": int(m[2]), "start": float(m[1]), "note": m[3].strip()})
    out = {}
    for name, rows in listed.items():
        if not rows or not (folder / name).exists():
            continue
        whole = load_clip(folder / name)
        sr, gap, starts = whole.sr, int(gap_s * whole.sr), []
        for r in rows:  # the report rounds to 0.1 s; a state begins exactly where the silence before it ends
            i = max(0, int((r["start"] - 0.1) * sr))
            sound = np.flatnonzero(np.abs(whole.x[i : i + int(0.3 * sr)]).max(axis=1) > 0)
            starts.append(i + int(sound[0]) if len(sound) and r["start"] > 0 else int(r["start"] * sr))
        ends = [s - gap for s in starts[1:]] + [len(whole.x) - gap]
        out[name] = [(Clip(whole.x[s:e], sr, f"{Path(name).stem}#{r['state']}"), r) for s, e, r in zip(starts, ends, rows)]
    return out


# ---------------------------------------------------------------------------------- answer shapes


def _object(props: dict[str, Any]) -> dict[str, Any]:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def rating_schema(style: str | None = None) -> dict[str, Any]:
    axes = AXES + (("style_fit",) if style else ())
    return _object({
        "heard": {"type": "string", "description": "What is audible, in one or two sentences: the parts and how each of them sounds."},
        "parts": {"type": "array", "items": {"type": "string", "enum": PARTS}, "description": "The parts you can hear."},
        "tempo_bpm": {"type": "integer", "description": "Tempo in beats per minute."},
        "genre": {"type": "string", "description": "The closest genre, in one to three words."},
        "problems": {"type": "array", "items": {"type": "string"}, "description": "Audible faults, a few words each. Empty when there are none."},
        **{a: {"type": "integer", "minimum": 1, "maximum": 10} for a in axes},
        "overall": {"type": "integer", "minimum": 1, "maximum": 10},
    })


def comparison_schema(style: str | None = None) -> dict[str, Any]:
    axes = AXES + (("style_fit",) if style else ())
    choice = {"type": "string", "enum": ["A", "B", "same"]}
    return _object({
        "a": {"type": "string", "description": "Clip A in one sentence: the parts and how they sound."},
        "b": {"type": "string", "description": "Clip B in one sentence."},
        "difference": {"type": "string", "description": "What is audibly different between the two, in one or two sentences."},
        "audible": {"type": "string", "enum": ["none", "subtle", "clear", "large"], "description": "How large the audible difference is."},
        **{a: {**choice, "description": f"The better clip on {a}."} for a in axes},
        "better": {**choice, "description": "The better clip overall."},
        "margin": {"type": "string", "enum": list(MARGIN), "description": 'By how much it is better; "none" when better is "same".'},
        "reason": {"type": "string", "description": "Why, in one or two sentences."},
    })


def _task(text: str, style: str | None) -> str:
    return text + (f"\nTarget style: {style}." if style else "")


def _audio(wav: bytes) -> dict[str, str]:
    return {"type": "input_audio", "audio_url": "data:audio/wav;base64," + base64.b64encode(wav).decode("ascii")}


def _text(text: str) -> dict[str, str]:
    return {"type": "input_text", "text": text}


# ------------------------------------------------------------------------------ money and limits


def cost(model: str, usage: dict[str, Any]) -> float:
    """USD for one response's `usage`. Cached and cache-written tokens are parts of input_tokens."""
    p, d = PRICES[model], usage.get("input_tokens_details") or {}
    cached, written = d.get("cached_tokens", 0), d.get("cache_write_tokens", 0)
    fresh = usage.get("input_tokens", 0) - cached - written
    return (fresh * p["input"] + cached * p["cached"] + written * p["cache_write"] + usage.get("output_tokens", 0) * p["output"]) / 1e6


class Ledger:
    """Every call as a line of a JSONL file, and the day's budget they count against when one is set."""

    def __init__(self, path: str | Path = LEDGER, budget: float | None = None):
        self.path = Path(path)
        asked = budget if budget is not None else setting("EC_JUDGE_BUDGET_USD") or DAILY_BUDGET_USD
        self.budget = float(asked) if asked is not None else math.inf  # no limit: nothing is ever refused
        self._lock, self._held = threading.Lock(), 0.0

    def spent(self) -> float:
        return sum(r["usd"] for r in self.rows(today()))

    def standing(self) -> str:
        """Where today's spend stands, for the line a command prints before and after its calls."""
        if math.isinf(self.budget):
            return f"{self.spent():.2f} USD spent today, no budget set"
        return f"{max(self.left(), 0):.2f} of today's {self.budget:.2f} USD are left"

    def rows(self, day: str | None = None) -> list[dict[str, Any]]:
        lines = self.path.read_text().splitlines() if self.path.exists() else []
        return [r for r in (json.loads(line) for line in lines if line.strip()) if day is None or r["ts"].startswith(day)]

    def left(self) -> float:
        """Today's budget minus what was spent today and what calls in flight may still cost."""
        return self.budget - self.spent() - self._held

    def reserve(self, usd: float) -> None:
        with self._lock:
            left = self.left()
            if usd > left:
                raise BudgetError(f"today's budget of {self.budget:.2f} USD has {max(left, 0):.2f} left and this call can cost up to {usd:.2f}: "
                                  "raise it with --budget or EC_JUDGE_BUDGET_USD")
            self._held += usd

    def settle(self, held: float, row: dict[str, Any]) -> None:
        with self._lock:
            self._held -= held
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a") as f:
                f.write(json.dumps(row) + "\n")


def _seconds(text: str | None) -> float | None:
    """A header's duration in seconds: '56', '4ms', '6m0s'."""
    if text is None:
        return None
    try:
        return float(text)
    except ValueError:
        parts = re.findall(r"([\d.]+)(ms|h|m|s)", text)
        return sum(float(n) * {"ms": 0.001, "s": 1.0, "m": 60.0, "h": 3600.0}[u] for n, u in parts) if parts else None


def _post(body: dict[str, Any], key: str, timeout: float) -> tuple[int, dict[str, Any], dict[str, str]]:
    """One HTTP request: status, JSON body and lower-cased headers, for errors the API answers with too."""
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.status, json.loads(res.read()), {k.lower(): v for k, v in res.headers.items()}
    except urllib.error.HTTPError as err:
        raw = err.read()
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = {"error": {"message": raw[:300].decode("utf-8", "replace")}}
        return err.code, payload, {k.lower(): v for k, v in err.headers.items()}


# ---------------------------------------------------------------------------------------- judge


class Judge:
    def __init__(self, model: str = MODEL, effort: str = "low", max_output_tokens: int | None = None, key: str | None = None,
                 ledger: Ledger | None = None, post: Callable = _post, timeout: float = 300.0, tries: int = 4):
        if model not in PRICES:
            raise JudgeError(f"no price known for {model}: add it to PRICES, the budget cannot be kept without one")
        self.model, self.effort = model, effort
        self.max_output_tokens = max_output_tokens or OUTPUT_CAP[effort]
        self.key = key or setting("OPENAI_KEY") or setting("OPENAI_API_KEY")
        self.ledger = ledger or Ledger()
        self.post, self.timeout, self.tries, self.sleep = post, timeout, tries, time.sleep
        self.limits: dict[str, str] = {}  # the x-ratelimit-* headers of the last response
        self.halted: str | None = None  # set by a billing error: nothing is sent after it
        self._resume = 0.0

    # -- one request

    def _input_tokens(self, audio_s: float, schema: dict[str, Any], task: str, instructions: str | None = INSTRUCTIONS) -> float:
        return audio_s * AUDIO_TOKENS_PER_S + (len(instructions or "") + len(json.dumps(schema)) + len(task)) / 4

    def expect(self, kind: str, audio_s: float, style: str | None = None) -> float:
        """What one call should cost in USD, with the answer length this kind of call had so far."""
        schema, task = (rating_schema(style), RATE_TASK) if kind == "rating" else (comparison_schema(style), COMPARE_TASK)
        return self.expect_call(kind, self._input_tokens(audio_s, schema, task))

    def expect_call(self, kind: str, input_tokens: float, cached_tokens: float = 0.0, typical_output: float = TYPICAL_OUTPUT) -> float:
        """What a call of any kind should cost: `input_tokens` at the full price, `cached_tokens` read
        from the prompt cache, and the answer as long as calls of this kind were so far."""
        past = [r["output_tokens"] for r in self.ledger.rows() if r.get("kind") == kind and r.get("effort") == self.effort and r.get("output_tokens")]
        p = PRICES[self.model]
        return (input_tokens * p["input"] + cached_tokens * p["cached"] + (statistics.fmean(past[-50:]) if past else typical_output) * p["output"]) / 1e6

    def _note_limits(self, headers: dict[str, str]) -> None:
        lim = {k[len("x-ratelimit-"):]: v for k, v in headers.items() if k.startswith("x-ratelimit-")}
        if not lim:
            return
        self.limits, wait = lim, 0.0
        for unit in ("requests", "tokens"):  # nearly out for this minute: wait for the window to reset
            try:
                if float(lim[f"remaining-{unit}"]) < 0.02 * float(lim[f"limit-{unit}"]):
                    wait = max(wait, _seconds(lim.get(f"reset-{unit}")) or 1.0)
            except (KeyError, ValueError):
                pass
        if wait:
            self._resume = time.monotonic() + min(wait, 120.0)

    def _send(self, body: dict[str, Any]) -> dict[str, Any]:
        """POST, waiting out rate limits and overload. Errors that waiting cannot cure are raised."""
        for attempt in range(self.tries):
            if (pause := self._resume - time.monotonic()) > 0:
                self.sleep(pause)
            status, payload, headers = self.post(body, self.key, self.timeout)
            self._note_limits(headers)
            if status == 200:
                return payload
            err = payload.get("error") or {}
            message = f"HTTP {status} {err.get('code') or err.get('type') or ''}: {err.get('message', '')}".strip()
            if status == 429 and (err.get("code") in BILLING or err.get("type") in BILLING):
                self.halted = message  # credits or a spend limit: every later call would fail the same way
                raise JudgeError(message)
            if status not in (429, 500, 502, 503, 504) or attempt == self.tries - 1:
                raise JudgeError(message)
            wait = _seconds(headers.get("retry-after"))
            wait = min(2.0 * 2**attempt if wait is None else wait, 120.0)
            self.sleep(wait + random.random() * 0.25 * wait)
        raise JudgeError("no attempt was made")

    def ask(self, kind: str, content: list[dict[str, Any]], schema: dict[str, Any], audio_s: float = 0.0,
            instructions: str | None = INSTRUCTIONS, prefix: str | None = None, max_output_tokens: int | None = None) -> dict[str, Any]:
        """One question, about the audio in `content` if there is some. Returns {"answer": the JSON,
        "usage": the ledger row}.

        `instructions` are the listening rubric unless given (None sends none). `prefix` is a long
        text that many calls begin with, such as a language reference: it is sent as a developer
        message with a cache breakpoint, so the first call writes it to the prompt cache (1.25
        times the input price) and the calls of the next half hour read it at a twentieth. The
        top-level instructions cannot be cached: on this model they are placed after the input."""
        if self.halted:
            raise JudgeError(self.halted)
        if not self.key:
            raise JudgeError("no API key: put OPENAI_KEY in .env")
        p = PRICES[self.model]
        cap = max_output_tokens or self.max_output_tokens
        task = "".join(part.get("text", "") for part in content)
        asked = self._input_tokens(audio_s, schema, task, instructions)
        cached = len(prefix) / PREFIX_CHARS_PER_TOKEN if prefix else 0.0
        most = (1.2 * asked * p["input"] + 1.2 * cached * max(p["cache_write"], p["input"]) + cap * p["output"]) / 1e6
        self.ledger.reserve(most)
        messages: list[dict[str, Any]] = [{"role": "user", "content": content}]
        if prefix:
            messages.insert(0, {"role": "developer", "content": [{**_text(prefix), "prompt_cache_breakpoint": {"mode": "explicit"}}]})
        body = {
            "model": self.model, "input": messages,
            "text": {"format": {"type": "json_schema", "name": kind, "strict": True, "schema": schema}},
            "reasoning": {"effort": self.effort}, "max_output_tokens": cap,
            "store": False,  # no later turn refers to this response
            # Explicit mode caches up to a breakpoint and nothing else. Without a prefix there is no
            # breakpoint and nothing is cached: a prompt of 1,024 tokens or more would otherwise be
            # written to the cache at 1.25 times the input price, and audio is not sent a second time.
            "prompt_cache_options": {"mode": "explicit"},
        }
        if instructions:
            body["instructions"] = instructions
        row: dict[str, Any] = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": kind, "model": self.model, "effort": self.effort,
                               "audio_s": round(audio_s, 2), "usd": 0.0}
        t0 = time.monotonic()
        try:
            res = self._send(body)
        except JudgeError as err:  # the API refused: nothing was billed
            self.ledger.settle(most, {**row, "error": str(err)[:300]})
            raise
        except (OSError, ValueError) as err:  # no answer arrived, and the request may have been served: count the most
            self.ledger.settle(most, {**row, "usd": round(most, 6), "error": f"no response: {err}"[:300]})
            raise JudgeError(f"no response: {err}") from err
        usage = res.get("usage") or {}
        details = usage.get("input_tokens_details") or {}
        row.update({
            "input_tokens": usage.get("input_tokens", 0), "cached_tokens": details.get("cached_tokens", 0),
            "cache_write_tokens": details.get("cache_write_tokens", 0), "output_tokens": usage.get("output_tokens", 0),
            "reasoning_tokens": (usage.get("output_tokens_details") or {}).get("reasoning_tokens", 0),
            "usd": round(cost(self.model, usage), 6), "seconds": round(time.monotonic() - t0, 1), "limits": self.limits,
        })
        text = None
        for item in res.get("output", []):
            for part in (item.get("content") or []) if item.get("type") == "message" else []:
                if part.get("type") == "refusal":
                    row["error"] = "refused: " + str(part.get("refusal"))[:200]
                elif part.get("type") == "output_text":
                    text = part.get("text")
        if res.get("status") != "completed":  # cut off at max_output_tokens, and billed all the same
            row["error"] = f"{res.get('status')}: {json.dumps(res.get('incomplete_details') or res.get('error'))}"
        self.ledger.settle(most, row)
        if "error" in row or text is None:
            raise JudgeError(row.get("error") or "the response holds no text")
        return {"answer": json.loads(text), "usage": row}

    # -- the two questions

    def rate(self, clip: Clip, style: str | None = None) -> dict[str, Any]:
        """One clip described and scored: {"clip", "style", "answer": the rating_schema shape, "usd"}."""
        (wav,) = encode(level_match([clip]))
        out = self.ask("rating", [_audio(wav), _text(_task(RATE_TASK, style))], rating_schema(style), clip.seconds)
        return {"clip": clip.name, "seconds": round(clip.seconds, 2), "style": style, "answer": out["answer"], "usd": out["usage"]["usd"]}

    def compare(self, a: Clip, b: Clip, style: str | None = None, swap: bool = True) -> dict[str, Any]:
        """Which of two clips is better. With `swap` the pair is asked about once in each order.

        `preference` runs from -1 (a is much better) to +1 (b is much better), `axes` likewise for
        each criterion, and `better` is "a", "b" or "same". `consistent` is false when one run chose
        a and another b. `runs` holds the answers as given, in which A is the clip played first."""
        wavs = dict(zip("ab", encode(level_match([a, b]))))
        schema, task = comparison_schema(style), _task(COMPARE_TASK, style)

        def run(order: str) -> dict[str, Any]:
            content = [_text("Clip A:"), _audio(wavs[order[0]]), _text("Clip B:"), _audio(wavs[order[1]]), _text(task)]
            out = self.ask("comparison", content, schema, a.seconds + b.seconds)
            return {"order": order, "answer": out["answer"], "usd": out["usage"]["usd"]}

        orders = ["ab", "ba"] if swap else ["ab"]
        with ThreadPoolExecutor(len(orders)) as pool:
            runs = list(pool.map(run, orders))

        def lean(r: dict[str, Any], field: str) -> float:  # -1 for clip a, +1 for clip b
            pick = r["answer"][field]
            return 0.0 if pick == "same" else (1.0 if r["order"]["AB".index(pick)] == "b" else -1.0)

        overall = [lean(r, "better") * MARGIN[r["answer"]["margin"]] for r in runs]
        votes = ["same" if r["answer"]["better"] == "same" else r["order"]["AB".index(r["answer"]["better"])] for r in runs]
        preference = statistics.fmean(overall)
        return {
            "a": a.name, "b": b.name, "style": style,
            "better": "b" if preference >= DECIDE else "a" if preference <= -DECIDE else "same",
            "preference": round(preference, 3), "consistent": not {"a", "b"} <= set(votes), "votes": votes,
            "axes": {k: round(statistics.fmean(lean(r, k) for r in runs), 2) for k in schema["properties"] if k in AXES + ("style_fit",)},
            "difference": runs[0]["answer"]["difference"], "runs": runs, "usd": round(sum(r["usd"] for r in runs), 6),
        }


# ------------------------------------------------------------------------------------------ CLI


def usage_report(ledger: Ledger) -> str:
    lines = []
    for label, rows in (("today", ledger.rows(today())), ("all time", ledger.rows())):
        billed = [r for r in rows if r.get("usd")]
        lines.append(f"{label:<9}{len(billed):>5} calls  {sum(r['audio_s'] for r in billed) / 60:>6.1f} min of audio  "
                     f"{sum(r.get('input_tokens', 0) for r in billed):>9,} in  {sum(r.get('output_tokens', 0) for r in billed):>8,} out  "
                     f"{sum(r['usd'] for r in billed):>7.2f} USD  {sum('error' in r for r in rows)} failed")
    rows = ledger.rows()
    for kind in sorted({r["kind"] for r in rows if r.get("usd")}):
        usd = [r["usd"] for r in rows if r["kind"] == kind and r.get("usd")]
        lines.append(f"  {kind}: {statistics.fmean(usd):.4f} USD a call over {len(usd)}")
    lines.append("budget    none set" if math.isinf(ledger.budget) else f"budget    {ledger.budget:.2f} USD a day, {max(ledger.left(), 0):.2f} left today")
    lim = next((r["limits"] for r in reversed(rows) if r.get("limits")), None)
    if lim:
        lines.append(f"limits    {lim.get('remaining-requests')} of {lim.get('limit-requests')} requests and "
                     f"{lim.get('remaining-tokens')} of {lim.get('limit-tokens')} tokens a minute were left after the last call")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.judge", description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=["rate", "compare", "steps", "runs", "usage"])
    ap.add_argument("paths", nargs="*", help="rate: clips; compare: two clips; steps: a folder written by `sessions audition`; "
                                             "runs: run directories of either loop, or folders of them")
    ap.add_argument("--pairs", default="steps", choices=["steps", "span", "both", "versus"],
                    help="runs: each kept step (the version before against the one after), the opening against the last version, both, "
                         "or the last versions of two runs against each other (paths taken two at a time)")
    ap.add_argument("--every", type=int, default=1, help="runs: every Nth kept step")
    ap.add_argument("--cycles", type=int, default=8, help="runs: length of each clip")
    ap.add_argument("--port", type=int, default=8774, help="runs: engine port (started if not already running)")
    ap.add_argument("--style", help="the target style, which adds the style_fit criterion")
    ap.add_argument("--effort", default="low", choices=list(OUTPUT_CAP), help="reasoning effort; above low the answers cost more")
    ap.add_argument("--no-swap", action="store_true", help="ask about a pair once, not once in each order")
    ap.add_argument("--session", help="steps: only the files whose name contains this")
    ap.add_argument("--limit", type=int, help="steps: at most this many pairs")
    ap.add_argument("--jobs", type=int, default=4, help="pairs or clips judged at the same time")
    ap.add_argument("--budget", type=float, help="USD a day that calls may cost (EC_JUDGE_BUDGET_USD; no limit when neither is set)")
    ap.add_argument("--dry-run", action="store_true", help="show the calls and their expected cost, and make none")
    ap.add_argument("--out", help="JSONL file for the results (runs/judge/<command>-<time>.jsonl)")
    args = ap.parse_args(argv)
    ledger = Ledger(budget=args.budget)
    if args.cmd == "usage":
        print(usage_report(ledger))
        return 0
    with contextlib.ExitStack() as stack:  # holds the engine that `runs` renders with
        return _judge(ap, args, ledger, stack)


def _judge(ap: argparse.ArgumentParser, args: argparse.Namespace, ledger: Ledger, stack: contextlib.ExitStack) -> int:
    judge = Judge(effort=args.effort, ledger=ledger)
    orders = 1 if args.no_swap else 2
    work: list[tuple[dict[str, Any], Callable[[], dict[str, Any]], int, str, float]] = []  # what, how, calls, kind, seconds of audio a call

    def pair(a: Clip, b: Clip, what: dict[str, Any]) -> None:
        work.append((what, lambda: judge.compare(a, b, args.style, swap=not args.no_swap), orders, "comparison", a.seconds + b.seconds))

    if args.cmd == "rate":
        for c in map(load_clip, args.paths):
            work.append(({}, lambda c=c: judge.rate(c, args.style), 1, "rating", c.seconds))
    elif args.cmd == "compare":
        if len(args.paths) != 2:
            ap.error("compare takes two clips")
        pair(load_clip(args.paths[0]), load_clip(args.paths[1]), {})
    elif args.cmd == "runs":
        # Pairs from logged sessions (docs/kickoff.md, step 1): the log holds code, so each version
        # is rendered again, by an engine whose renders are the same twice.
        from . import audio as A
        from . import travel as T
        from .engine import EngineProcess
        from .reward import RENDER_SR

        engine = stack.enter_context(EngineProcess(port=args.port, pages=max(2, args.jobs), timeout_s=120))
        rendered: dict[str, Clip] = {}
        guard = threading.Lock()

        def clip(code: str, name: str) -> Clip:
            with guard:
                done = rendered.get(code)
            if done is None:
                au = engine.render(code, cycles=args.cycles, sample_rate=RENDER_SR)
                if not au.get("ok"):
                    raise ValueError(f"{name} does not render: {au.get('error')}")
                x, sr = A.decode_wav(au["wav"])
                done = Clip(x, sr, name)
                with guard:
                    rendered[code] = done
            return done

        def versions(run: Path) -> tuple[list[Any], str | None, float]:
            """The versions of a run, its style, and how long a clip of it lasts."""
            cfg = json.loads((run / "config.json").read_text()) if (run / "config.json").exists() else {}
            first = json.loads((run / "steps.jsonl").read_text().splitlines()[0])
            tags = first.get("tags") or {}
            return T.read_run(run), args.style or cfg.get("style") or tags.get("style"), args.cycles * 60.0 / float(tags.get("cpm") or 31.5)

        def code_pair(a: str, b: str, style: str | None, seconds: float, what: dict[str, Any]) -> None:
            work.append((what, lambda: judge.compare(clip(a, what["a_name"]), clip(b, what["b_name"]), style, swap=not args.no_swap),
                         orders, "comparison", 2 * seconds))

        runs = [r for p in args.paths for r in T.find_runs(Path(p))]
        if args.pairs == "versus":
            if len(runs) % 2:
                ap.error("versus takes the runs two at a time")
            for one, two in zip(runs[::2], runs[1::2]):
                (sa, style, secs), (sb, _, _) = versions(one), versions(two)
                code_pair(sa[-1].code, sb[-1].code, style, secs, {"pair": "versus", "a_run": str(one), "b_run": str(two), "a_name": f"{one.parent.name}/{one.name} end",
                                                                  "b_name": f"{two.parent.name}/{two.name} end"})
        else:
            for run in runs:
                states, style, secs = versions(run)
                name = f"{run.parent.name}/{run.name}"
                if args.pairs in ("steps", "both"):
                    for n in range(1, len(states), max(1, args.every)):
                        code_pair(states[n - 1].code, states[n].code, style, secs, {
                            "pair": "step", "run": str(run), "step": n, "note": states[n].note, "change": states[n].change,
                            "moved": states[n].moved[0] if states[n].moved else None, "a_name": f"{name}#{n - 1}", "b_name": f"{name}#{n}"})
                if args.pairs in ("span", "both") and len(states) > 1:
                    code_pair(states[0].code, states[-1].code, style, secs, {"pair": "span", "run": str(run), "steps": len(states) - 1,
                                                                             "a_name": f"{name} opening", "b_name": f"{name} end"})
        work = work[: args.limit]
    else:
        if len(args.paths) != 1:
            ap.error("steps takes one audition folder")
        for name, states in audition_clips(args.paths[0]).items():
            if args.session and args.session not in name:
                continue
            for (before, _), (after, row) in zip(states, states[1:]):
                pair(before, after, {"file": name, "state": row["state"], "note": row["note"]})
        work = work[: args.limit]
    if not work:
        ap.error("nothing to judge")

    calls = sum(w[2] for w in work)
    expected = sum(w[2] * judge.expect(w[3], w[4], args.style) for w in work)
    print(f"{calls} calls with {sum(w[2] * w[4] for w in work) / 60:.1f} min of audio: about {expected:.2f} USD; {ledger.standing()}")
    if args.dry_run:
        return 0
    if expected > ledger.left():
        print("over budget: nothing was sent (--budget USD raises it for this run)")
        return 2

    def do(w) -> dict[str, Any]:
        try:
            return {**w[0], **w[1]()}
        except (JudgeError, ValueError) as err:
            return {**w[0], "error": str(err)}

    out = Path(args.out) if args.out else LEDGER.parent / f"{args.cmd}-{time.strftime('%Y%m%d-%H%M%S')}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    results = []
    with ThreadPoolExecutor(max(1, args.jobs)) as pool, out.open("a") as f:
        for res in pool.map(do, work):
            results.append(res)
            f.write(json.dumps(res) + "\n")
            f.flush()
            if args.cmd == "runs":
                where = res.get("b_name") or ""
                if "error" in res:
                    print(f"{where}  failed: {res['error']}", flush=True)
                else:
                    heard = "/".join(r["answer"]["audible"] for r in res["runs"])
                    verdict = {"a": "the first", "b": "the second", "same": "same"}[res["better"]] if res["pair"] == "versus" else {"a": "worse", "b": "better", "same": "same"}[res["better"]]
                    print(f"{where:<28} {verdict:<10} {res['preference']:+.2f}  audible {heard:<13} {res.get('note') or ''}"[:200], flush=True)
            elif args.cmd != "steps":
                print(json.dumps(res, indent=1, ensure_ascii=False))
            elif "error" in res:
                print(f"state {res['state']:>2}  failed: {res['error']}")
            else:
                verdict = {"a": "worse", "b": "better", "same": "same"}[res["better"]] + ("" if res["consistent"] else " (orders disagree)")
                print(f"state {res['state']:>2}  {verdict:<24}{res['preference']:+.2f}  {res['note']}\n{'':10}heard: {res['difference']}")
    failed = sum("error" in r for r in results)
    print(f"{len(results) - failed} of {len(results)} judged for {sum(r.get('usd', 0) for r in results):.2f} USD -> {out}\n{ledger.standing()}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
