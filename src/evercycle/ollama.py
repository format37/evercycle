"""A model served by Ollama on this machine as the writer, in place of Astra: no key and no cost.

    python -m evercycle.stream --writer ollama:orcarouter/Qwen4-35B-A3B-abliterated --style techno

`Ollama.ask` takes what `judge.Judge.ask` takes and answers in the same form, so a loop does not
care who writes. It reads text only: a model that writes is not a listener, and the listening
judge stays Astra (judge.py). Nothing goes to the ledger of runs/judge/, which counts money.

How the API is used (Ollama 0.40.21, checked on 21 Dec 2026): POST /api/chat with `stream` false.
`format` takes the JSON schema and holds the answer to it, but the model is not shown the schema,
so the request ends with it as well. `think` takes one of the levels that /api/show lists for the
model (false, low, medium, high, xhigh and max for Qwen4, which thinks at high when nothing is
said) and the thinking arrives apart from the answer; its tokens count against `num_predict`.
The shared `prefix` goes in as the system message: the server keeps the prompt of its last call
and reads only what differs (`prompt_eval_cached_count`).

Context: `num_ctx` is sent with every call. A call of evercycle.stream is 3,600 to 5,500 tokens
in, however long the session is, and 100 to 500 out, or up to 2,500 with low thinking: 16,384
holds that, and it is what a model is loaded with unless --ctx names more or the effort is high
or above (32,768). More context is slower, not better. Measured on 21 Dec 2026 with Qwen4 35B
(Q4_K_M, a 33 GB file) on the RTX 4090: at 16,384 the model takes 21 GB and runs on the GPU alone,
an edit takes 1 to 2 s without thinking and 7 to 16 s with low; at 32,768 it takes 32 GB, a third
of it on the CPU, and the same edits take 2 to 4 s and 6 to 24 s. A call that asks for another
context than the model is loaded with reloads it (10 to 30 s), so two sessions that use one model
at two sizes reload it on every turn: give them the same --ctx.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any, Callable

from .judge import JudgeError, setting

URL = "http://127.0.0.1:11434"  # EC_OLLAMA_URL (environment or .env) names another server
CTX = 16384  # the least context a model is loaded with; twice that when request and answer may not fit
REQUEST = 6000  # tokens of the longest request of evercycle.stream: the guide, a program of 4,000 characters, the direction
# num_predict for each effort: thinking and answer together. A whole program is about 600 tokens.
OUTPUT_CAP = {"none": 3000, "low": 6000, "medium": 10000, "high": 16000, "xhigh": 20000, "max": 24000}
KEEP_ALIVE = "10m"  # a tick at a low Updates value lasts minutes: the model stays loaded between calls (Ollama keeps it 5 minutes otherwise)
CHARS_PER_TOKEN = 2.6  # of the writer's guide and a program, measured on prompt_eval_count of Qwen4
SHAPE = "\n\nAnswer with one JSON object of this shape (a JSON Schema), and nothing else:\n"


def tokens(text: str) -> int:
    """About how many tokens a text of code and sound names is."""
    return int(len(text) / CHARS_PER_TOKEN)


def shape(schema: dict[str, Any]) -> str:
    """The schema as the request ends with it. A list of allowed names is left out when it is long: the
    server holds the answer to it, and 600 function names would be 3,000 tokens and a crib."""
    def short(x: Any) -> Any:
        if isinstance(x, dict):
            return {k: short(v) for k, v in x.items() if not (k == "enum" and isinstance(v, list) and len(v) > 40)}
        return [short(v) for v in x] if isinstance(x, list) else x

    return SHAPE + json.dumps(short(schema))


def _post(url: str, body: dict[str, Any], timeout: float) -> tuple[int, dict[str, Any]]:
    """One HTTP request: status and JSON body, for errors the server answers with too."""
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.status, json.loads(res.read())
    except urllib.error.HTTPError as err:
        raw = err.read()
        try:
            return err.code, json.loads(raw)
        except ValueError:
            return err.code, {"error": raw[:300].decode("utf-8", "replace")}


class Ollama:
    free = True  # nothing is billed

    def __init__(self, model: str, effort: str = "low", ctx: int | None = None, max_output_tokens: int | None = None, url: str | None = None,
                 post: Callable = _post, timeout: float = 600.0):
        if effort not in OUTPUT_CAP:
            raise JudgeError(f"effort is one of {', '.join(OUTPUT_CAP)}, not {effort}")
        self.model, self.effort, self.spec = model, effort, f"ollama:{model}"
        self.max_output_tokens = max_output_tokens or OUTPUT_CAP[effort]
        self.ctx = ctx or (CTX if REQUEST + self.max_output_tokens <= CTX else 2 * CTX)
        self.url = (url or setting("EC_OLLAMA_URL") or URL).rstrip("/")
        self.post, self.timeout = post, timeout
        self.halted: str | None = None  # set when the server has no such model: every later call would fail the same way
        self._about: dict[str, Any] | None = None

    def _call(self, path: str, body: dict[str, Any], timeout: float) -> dict[str, Any]:
        try:
            status, payload = self.post(self.url + path, body, timeout)
        except (OSError, ValueError) as err:  # nobody listens, or no answer in time
            raise JudgeError(f"Ollama at {self.url} does not answer ({err}): is `ollama serve` running?") from err
        if status != 200:
            message = f"Ollama HTTP {status}: {str(payload.get('error'))[:300]}"
            if status == 404:
                self.halted = message = f"Ollama has no model {self.model} (`ollama list` names those it has)"
            raise JudgeError(message)
        return payload

    def about(self) -> dict[str, Any]:
        """What the server says about the model (/api/show). Raises when either is missing."""
        if self._about is None:
            self._about = self._call("/api/show", {"model": self.model}, 30.0)
        return self._about

    def think(self) -> Any:
        """What `think` is sent as for this effort; None leaves it out, for a model that cannot think."""
        about = self.about()
        if "thinking" not in (about.get("capabilities") or []):
            return None
        if self.effort == "none":
            return False
        return self.effort if self.effort in ((about.get("thinking") or {}).get("values") or []) else True

    def ask(self, kind: str, content: list[dict[str, Any]], schema: dict[str, Any], audio_s: float = 0.0,
            instructions: str | None = None, prefix: str | None = None, max_output_tokens: int | None = None) -> dict[str, Any]:
        """One question in text. Returns {"answer": the JSON, "usage": tokens and seconds, with "usd" 0}."""
        if self.halted:
            raise JudgeError(self.halted)
        if audio_s or any(part.get("type") != "input_text" for part in content):
            raise JudgeError(f"{self.spec} reads text only: listening is for judge.Judge")
        cap = max_output_tokens or self.max_output_tokens
        system = "\n\n".join(t for t in (prefix, instructions) if t)
        task = "".join(part["text"] for part in content) + shape(schema)
        if (need := tokens(system + task) + cap) > self.ctx:  # the server would cut the start of the prompt off without a word
            raise JudgeError(f"the request is about {tokens(system + task)} tokens and the answer up to {cap}: {need} do not fit the context of {self.ctx} (--ctx)")
        body: dict[str, Any] = {
            "model": self.model, "stream": False, "format": schema, "keep_alive": KEEP_ALIVE,
            "messages": ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": task}],
            "options": {"num_ctx": self.ctx, "num_predict": cap},
        }
        if (think := self.think()) is not None:
            body["think"] = think
        t0 = time.monotonic()
        res = self._call("/api/chat", body, self.timeout)
        message = res.get("message") or {}
        row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": kind, "model": self.spec, "effort": self.effort, "usd": 0.0,
               "input_tokens": res.get("prompt_eval_count", 0), "cached_tokens": res.get("prompt_eval_cached_count", 0),
               "output_tokens": res.get("eval_count", 0), "thinking_chars": len(message.get("thinking") or ""),
               "seconds": round(time.monotonic() - t0, 1), "load_seconds": round(res.get("load_duration", 0) / 1e9, 1)}
        if res.get("done_reason") == "length":
            raise JudgeError(f"the answer was cut off at {cap} tokens (thinking and answer together): a lower --effort thinks less")
        try:
            answer = json.loads(message.get("content") or "")
        except ValueError as err:
            raise JudgeError(f"the answer is not JSON: {str(message.get('content'))[:120]!r}") from err
        return {"answer": answer, "usage": row}
