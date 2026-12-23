"""llama.cpp's server as the writer: a GGUF with a LoRA adapter on it (docs/kickoff-finetune.md).

Ollama takes an adapter only on a model in its own store, which for the GGUF the adapter was
trained on means a second copy of 36 GB. The `llama-server` that Ollama ships reads that file
where it lies and puts the adapter on it:

    python -m evercycle.llamacpp serve                                   # the base model, port 8090
    python -m evercycle.llamacpp serve --lora models/qwen4-strudel/gguf/NAME.gguf --strength 0.5
    python -m evercycle.probe run --writer llamacpp --name after
    python -m evercycle.stream --writer llamacpp --style techno

`LlamaCpp.ask` takes what `judge.Judge.ask` and `ollama.Ollama.ask` take and answers in the same
form. Text only, nothing billed, nothing in the ledger. The server speaks the chat completions
API: `response_format` holds the answer to the JSON schema, and the schema is repeated at the end
of the request because the model is not shown it. `--effort none` turns thinking off through the
chat template (`enable_thinking`), as Unsloth's notebook for Qwen4 does; any other effort leaves
the template's default. One model at a time fits the GPU: stop the one in Ollama first.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from .judge import PROJECT_DIR, JudgeError, setting
from .ollama import CTX, OUTPUT_CAP, _post, shape, tokens

URL = "http://127.0.0.1:8090"  # EC_LLAMACPP_URL names another server
SERVER = "/usr/local/lib/ollama/llama-server"  # EC_LLAMA_SERVER names another build; it must know the model's architecture
GGUF = "models/hf/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/*/UD-Q4_K_XL/*-00001-of-*.gguf"  # the first part: the server finds the rest


def _get(url: str, timeout: float) -> dict[str, Any]:
    with urllib.request.urlopen(url, timeout=timeout) as res:
        return json.loads(res.read())


class Unreachable(JudgeError):
    """Nobody listens: no later call will fare better."""


class LlamaCpp:
    free = True  # nothing is billed

    def __init__(self, url: str | None = None, effort: str = "none", max_output_tokens: int | None = None, post: Callable = _post,
                 get: Callable = _get, timeout: float = 600.0):
        if effort not in OUTPUT_CAP:
            raise JudgeError(f"effort is one of {', '.join(OUTPUT_CAP)}, not {effort}")
        self.url = (url or setting("EC_LLAMACPP_URL") or URL).rstrip("/")
        self.effort, self.spec = effort, "llamacpp" if self.url == URL else f"llamacpp:{self.url}"
        self.max_output_tokens = max_output_tokens or OUTPUT_CAP[effort]
        self.post, self.get, self.timeout = post, get, timeout
        self.model: str | None = None
        self.halted: str | None = None  # as judge.Judge and ollama.Ollama have it: a loop reads it after a failed call
        self.adapters: list[dict[str, Any]] = []  # what `about` found on the server: {"id", "path", "scale"}

    def about(self) -> dict[str, Any]:
        """What the server serves (/v1/models). Raises when nobody listens."""
        try:
            got = self.get(self.url + "/v1/models", 30.0)
        except (OSError, ValueError) as err:
            raise JudgeError(f"no llama-server at {self.url} ({err}): start one with `python -m evercycle.llamacpp serve`") from err
        self.model = ((got.get("data") or [{}])[0]).get("id")
        try:
            loras: Any = self.get(self.url + "/lora-adapters", 30.0)
        except (OSError, ValueError):  # a server that does not know the question has none
            loras = []
        self.adapters = [a for a in loras if isinstance(a, dict) and "id" in a] if isinstance(loras, list) else []
        return got

    @property
    def strength(self) -> float | None:
        """How strongly the server applies its adapter when a request says nothing; None without one."""
        return max((float(a.get("scale", 0.0)) for a in self.adapters), default=None)

    def ask(self, kind: str, content: list[dict[str, Any]], schema: dict[str, Any], audio_s: float = 0.0,
            instructions: str | None = None, prefix: str | None = None, max_output_tokens: int | None = None,
            strength: float | None = None) -> dict[str, Any]:
        """One question in text. Returns {"answer": the JSON, "usage": tokens and seconds, with "usd" 0}.
        `strength` applies the server's adapter at another strength for this request alone (0: the
        untuned model answers); without an adapter it changes nothing. The server reads the whole
        prompt again when the strength changes, about two seconds for a request of `stream`."""
        if audio_s or any(part.get("type") != "input_text" for part in content):
            raise JudgeError(f"{self.spec} reads text only: listening is for judge.Judge")
        cap = max_output_tokens or self.max_output_tokens
        system = "\n\n".join(t for t in (prefix, instructions) if t)
        task = "".join(part["text"] for part in content) + shape(schema)
        if (need := tokens(system + task) + cap) > CTX:
            raise JudgeError(f"the request is about {tokens(system + task)} tokens and the answer up to {cap}: {need} do not fit the context of {CTX}")
        body: dict[str, Any] = {
            "messages": ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": task}],
            "response_format": {"type": "json_schema", "json_schema": {"name": kind, "strict": True, "schema": schema}},
            "max_tokens": cap, "cache_prompt": True,
        }
        if strength is not None and self.adapters:
            body["lora"] = [{"id": a["id"], "scale": strength} for a in self.adapters]
        if self.effort == "none":
            body["chat_template_kwargs"] = {"enable_thinking": False}
        t0 = time.monotonic()
        try:
            status, res = self.post(self.url + "/v1/chat/completions", body, self.timeout)
        except (OSError, ValueError) as err:
            self.halted = f"llama-server at {self.url} does not answer ({err})" if isinstance(getattr(err, "reason", err), ConnectionRefusedError) else None
            raise Unreachable(f"llama-server at {self.url} does not answer ({err})") from err
        if status != 200:
            raise JudgeError(f"llama-server HTTP {status}: {str((res.get('error') or {}).get('message') or res)[:300]}")
        choice, usage = (res.get("choices") or [{}])[0], res.get("usage") or {}
        message = choice.get("message") or {}
        row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": kind, "model": self.spec, "effort": self.effort, "usd": 0.0,
               "input_tokens": usage.get("prompt_tokens", 0), "output_tokens": usage.get("completion_tokens", 0),
               "thinking_chars": len(message.get("reasoning_content") or ""), "seconds": round(time.monotonic() - t0, 1)}
        if choice.get("finish_reason") == "length":
            raise JudgeError(f"the answer was cut off at {cap} tokens (thinking and answer together): a lower --effort thinks less")
        try:
            answer = json.loads(message.get("content") or "")
        except ValueError as err:
            raise JudgeError(f"the answer is not JSON: {str(message.get('content'))[:120]!r}") from err
        return {"answer": answer, "usage": row}


def command(model: str | None = None, lora: str | None = None, port: int = 8090, ctx: int = CTX, layers: str = "auto",
            strength: float = 1.0, slots: int = 1, margin: int | None = None) -> tuple[list[str], dict[str, str]]:
    """The server's command line and environment for a GGUF, with an adapter on it when one is
    named, applied at `strength` (1 as it was trained, 0 not at all). `slots` requests are answered
    at a time, each with a context of `ctx`. `margin` is what the server leaves free on the GPU in MiB
    (1,024 when left out): with 256 and a context of 10,240 one layer more fits beside a desktop, and
    an edit takes 2.5 s instead of 3.0 (22 Dec 2026). Drafting (its MTP head, n-grams) and more slots
    were tried on the same requests and are no faster, because three layers stay in RAM.
    The build that Ollama ships finds its CUDA backend only when GGML_BACKEND_PATH names it: without,
    it says "no usable GPU found" and runs on the CPU."""
    server = Path(setting("EC_LLAMA_SERVER") or SERVER)
    found = sorted(glob.glob(str(PROJECT_DIR / GGUF)))
    path = model or (found[-1] if found else None)
    if not path or not Path(path).exists():
        raise JudgeError(f"no GGUF at {model or PROJECT_DIR / GGUF}: name one with --model")
    if not server.exists():
        raise JudgeError(f"no llama-server at {server}: EC_LLAMA_SERVER names another")
    cuda = sorted(server.parent.glob("cuda_v*"))[-1:]
    env = {**os.environ, "LD_LIBRARY_PATH": ":".join([str(server.parent)] + [str(p) for p in cuda] + [os.environ.get("LD_LIBRARY_PATH", "")]).rstrip(":"),
           "CUDA_DEVICE_ORDER": "PCI_BUS_ID", "CUDA_VISIBLE_DEVICES": os.environ.get("CUDA_VISIBLE_DEVICES", "0")}
    if cuda and (cuda[0] / "libggml-cuda.so").exists():
        env["GGML_BACKEND_PATH"] = str(cuda[0] / "libggml-cuda.so")
    cmd = [str(server), "-m", str(path), "--host", "127.0.0.1", "--port", str(port), "-c", str(ctx * slots), "-ngl", layers, "-np", str(slots), "--jinja"] + ([] if margin is None else ["-fitt", str(margin)])
    if lora and margin is not None and margin < 1024:  # CUBLAS multiplies the adapter's matrices and wants room of its own
        raise JudgeError("with an adapter the server needs the usual 1,024 MiB of margin: at 256 it died after a minute (\"the requested functionality is not supported\", 22 Dec 2026)")
    if lora and not Path(lora).exists():
        raise JudgeError(f"no adapter at {lora}")
    return cmd + ([] if not lora else ["--lora", str(lora)] if strength == 1 else ["--lora-scaled", f"{lora}:{strength:g}"]), env


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.llamacpp", description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["serve"])
    ap.add_argument("--model", help="a GGUF (the first part of a split one); the UD-Q4_K_XL of models/hf when left out")
    ap.add_argument("--lora", help="a LoRA adapter as GGUF, trained on that very file")
    ap.add_argument("--strength", type=float, default=1.0, help="how strongly the adapter is applied: 1 as trained (when left out), 0.5 half; "
                    "models/qwen4-strudel holds a set at 0.5 and not at 1 (docs/kickoff-finetune.md)")
    ap.add_argument("--port", type=int, default=8090)
    ap.add_argument("--ctx", type=int, default=CTX)
    ap.add_argument("--slots", type=int, default=1, help="requests answered at a time, each with a context of --ctx (for the probe and the harvest; a set needs one)")
    ap.add_argument("--margin", type=int, help="MiB left free on the GPU (1024 when left out, and the least with an adapter); 256 with --ctx 10240 is a sixth faster")
    ap.add_argument("--layers", default="auto", help="layers on the GPU (-ngl): a number, all, or auto, which puts there what fits beside the context")
    args = ap.parse_args(argv)
    try:
        cmd, env = command(args.model, args.lora, args.port, args.ctx, args.layers, args.strength, args.slots, args.margin)
    except JudgeError as err:
        ap.error(str(err))
    print(" ".join(cmd), flush=True)
    os.execve(cmd[0], cmd, env)  # the server takes this process: Ctrl-C stops it


if __name__ == "__main__":
    raise SystemExit(main())
