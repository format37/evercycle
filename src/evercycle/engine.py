"""Client for the Node engine (engine/src/server.mjs): validate, query events, render, push to players."""

from __future__ import annotations

import base64
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

PROJECT_DIR = Path(__file__).resolve().parents[2]
ENGINE_DIR = PROJECT_DIR / "engine"


class EngineError(RuntimeError):
    pass


class EngineClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8765", timeout: float = 60.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _request(self, path: str, body: dict | None = None) -> dict[str, Any]:
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(
            self.base_url + path, data=data, headers={"content-type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as res:
                return json.loads(res.read())
        except urllib.error.HTTPError as err:
            raise EngineError(f"{path}: HTTP {err.code} {err.read()[:200]!r}") from err
        except urllib.error.URLError as err:
            raise EngineError(f"engine not reachable at {self.base_url}: {err.reason}") from err

    def health(self) -> dict[str, Any]:
        return self._request("/health")

    def check(self, code: str) -> dict[str, Any]:
        return self._request("/check", {"code": code})

    def events(self, code: str, cycles: int = 4, start: int = 0) -> dict[str, Any]:
        """Evaluate and query `cycles` cycles. Result has ok, cps, haps, unknownSounds."""
        return self._request("/events", {"code": code, "cycles": cycles, "from": start})

    def render(
        self, code: str, cycles: int = 4, start: int = 0, sample_rate: int = 44100, out: str | None = None,
        normalize: bool = False, limit: bool = False,
    ) -> dict[str, Any]:
        """Render offline. With `out` (a .wav path relative to runs/) the engine writes the file and
        returns its path; otherwise the result carries the WAV bytes under "wav"."""
        body: dict[str, Any] = {"code": code, "cycles": cycles, "from": start, "sampleRate": sample_rate}
        if normalize:  # turn the render down instead of letting it clip; the result says by how much ("gain")
            body["normalize"] = True
        if limit:  # saturate softly instead of clipping: for listening to mixes driven over full scale
            body["limit"] = True
        if out:
            body["out"] = out
        res = self._request("/render", body)
        if res.get("ok") and "wavBase64" in res:
            res["wav"] = base64.b64decode(res.pop("wavBase64"))
        return res

    def push(self, code: str, quantize: int = 4, note: str | None = None) -> dict[str, Any]:
        """Send code to connected players; it is swapped in at the next multiple of `quantize` cycles."""
        return self._request("/live/code", {"code": code, "quantize": quantize, "meta": {"note": note}})

    def live_state(self) -> dict[str, Any]:
        return self._request("/live/state")

    def controls(self) -> dict[str, Any]:
        """The live controls a listener has set in the player (style, instruction, change, energy, ...)."""
        return self.live_state().get("controls") or {}

    def control(self, **values: Any) -> dict[str, Any]:
        """Set live controls as the player page does; None removes one."""
        return self._request("/live/control", values)

    def sounds(self) -> list[dict[str, Any]]:
        """Every sound the engine can play: {"name", "kind", "n" samples, "tag" (the pack or group)}."""
        return self._request("/sounds")["sounds"]


class EngineProcess:
    """Start the Node engine for the duration of a `with` block."""

    def __init__(self, port: int = 8765, pages: int = 2, startup_timeout: float = 90.0,
                 prelude: str | None = None, packs: list[str] | None = None, timeout_s: float | None = None,
                 public_packs: str | None = None):
        """`prelude` is a file of page code that programs rely on (an artist's library of custom
        functions); `packs` are folders with a strudel.json sample map. Both are for playing
        collected sessions. `public_packs` chooses among the public sample packs of
        engine/src/packs.mjs ("all", "none" or ids separated by commas; the default set when
        None). All three apply only to an engine this object starts itself."""
        self.port = port
        self.pages = pages
        self.startup_timeout = startup_timeout
        self.prelude, self.packs, self.timeout_s, self.public_packs = prelude, packs or [], timeout_s, public_packs
        self.proc: subprocess.Popen | None = None
        self.client = EngineClient(f"http://127.0.0.1:{port}")
        if timeout_s:  # the HTTP client must wait at least as long as the engine's watchdog
            self.client.timeout = max(self.client.timeout, timeout_s + 10)

    def __enter__(self) -> EngineClient:
        try:
            self.client.health()
            return self.client  # already running; reuse it and leave it running
        except EngineError:
            pass
        env = {**os.environ, "EC_PORT": str(self.port), "EC_PAGES": str(self.pages)}
        if self.prelude:
            env["EC_PRELUDE"] = str(self.prelude)
        if self.packs:
            env["EC_PACKS"] = ":".join(str(p) for p in self.packs)
        if self.public_packs is not None:
            env["EC_PUBLIC_PACKS"] = self.public_packs
        if self.timeout_s:  # long renders of dense programs need more than the default 20 s watchdog
            env["EC_TIMEOUT_MS"] = str(int(self.timeout_s * 1000))
        self.proc = subprocess.Popen(
            ["node", "src/server.mjs"], cwd=ENGINE_DIR, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
        )
        deadline = time.monotonic() + self.startup_timeout
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise EngineError(f"engine exited: {self.proc.stderr.read().decode()[-500:]}")
            try:
                if self.client.health().get("engine"):
                    return self.client
            except EngineError:
                time.sleep(0.3)
        self.__exit__(None, None, None)
        raise EngineError("engine did not start in time")

    def __exit__(self, *exc) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None
