"""The endless loop: propose edits, gate and score them, play the best one, repeat.

Run in real time it is the music generator. Run with `realtime=False` it is the rollout
generator: every candidate is logged with its measurements and score, which is the data
reward-ranked fine-tuning needs.
"""

from __future__ import annotations

import json
import math
import random
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from . import reward as R
from .critics import canonical_style
from .engine import EngineClient
from .features import in_key
from .propose import Proposal, Proposer

SEED_CODE = """setcpm(126/4)

// kick
$: s("bd*4").bank("RolandTR909")

// hats
$: s("hh*8").gain("0.5 0.3").bank("RolandTR909")

// bass
$: n("0 ~ 0 [~ 3]").scale("C1:minor").s("sawtooth").lpf(700).decay(0.2).sustain(0)
"""


SEEDS_DIR = Path(__file__).resolve().parents[2] / "examples" / "seeds"


def seed_for(style: str | None, rng: random.Random | None = None) -> str:
    """A starting program in the requested style (examples/seeds/<style>-N.js), or the default."""
    if style:
        slug = "-".join(canonical_style(style).split())
        files = sorted(SEEDS_DIR.glob(f"{slug}-*.js"))
        if files:
            return (rng or random).choice(files).read_text()
    return SEED_CODE


@dataclass
class Config:
    candidates: int = 6  # proposals per step
    render_top: int = 3  # how many survive the symbolic gate to be rendered and heard
    cycles_per_step: int = 8  # musical time between edits
    render_cycles: int = 4
    quantize: int = 4  # edits land on multiples of this many cycles
    history: int = 48  # steps remembered for the novelty term
    arc_steps: int = 48  # length of one energy arc (build and release)
    temperature: float = 0.05  # softmax temperature when choosing among scored candidates
    min_gain: float = -0.02  # accept an edit only if it scores at least this much above staying put
    max_stale_steps: int = 3  # ...unless nothing has changed for this many steps
    seed: int | None = None


class Session:
    def __init__(self, engine: EngineClient, proposer: Proposer, cfg: Config = Config(), run_dir: Path | None = None,
                 code: str = SEED_CODE, critics: dict | None = None, prompt: str | None = None, style: str | None = None,
                 key: str | None = None, embed=None, observers: dict | None = None):
        self.engine, self.proposer, self.cfg = engine, proposer, cfg
        self.rng = random.Random(cfg.seed)
        self.pool = ThreadPoolExecutor(max(1, cfg.render_top))
        self.style = style
        self.critics, self.prompt, self.embed, self.observers = critics, prompt or style, embed, observers
        self.step_no = 0
        self.stale = 0
        self.history: list[np.ndarray] = []
        self.log = None
        if run_dir:
            run_dir.mkdir(parents=True, exist_ok=True)
            (run_dir / "config.json").write_text(json.dumps({**asdict(cfg), "prompt": self.prompt, "style": style, "key": key}, indent=1))
            self.log = (run_dir / "steps.jsonl").open("a")
        self.current = self._measure(code)
        if not self.current.ok:
            raise ValueError(f"seed program is not playable: {self.current.error}")
        # Key and tempo belong to the session. Re-estimating the key at every step lets it drift
        # as soon as few pitch classes are sounding.
        self.key = key or (self.current.sym.get("key") if self.current.sym.get("key") != "none" else None)
        self._remember(self.current)

    def tags(self, target: float) -> dict:
        """What the editor is told about the session: the comment header of docs/design.md."""
        return {"style": self.style, "key": self.key, "cpm": round(self.current.cps * 60, 2), "energy": round(target, 2)}

    def _measure(self, code: str, audio: bool = True) -> R.Rendered:
        return R.measure(self.engine, code, cycles=self.cfg.render_cycles, with_audio=audio, critics=self.critics, prompt=self.prompt,
                         embed=self.embed, observers=self.observers if audio else None)

    def _remember(self, r: R.Rendered) -> None:
        if r.emb is not None:
            self.history = (self.history + [r.emb])[-self.cfg.history :]

    def target_energy(self) -> float:
        """Slow arc the session follows: rise, peak, fall back, repeat."""
        phase = (self.step_no % self.cfg.arc_steps) / self.cfg.arc_steps
        return 0.5 - 0.3 * math.cos(2 * math.pi * phase)

    def step(self) -> dict:
        cfg, cur = self.cfg, self.current
        target = self.target_energy()
        gap = target - cur.energy
        hint = "grow" if gap > 0.12 else "shrink" if gap < -0.12 else "vary"
        t0 = time.monotonic()
        proposals: list[Proposal] = self.proposer.propose(cur.code, cfg.candidates, hint=hint, key=self.key, tags=self.tags(target))
        t_proposed = time.monotonic()

        # Cheap pass: events only. Most bad candidates die here without a render.
        cheap = []
        for p, r in zip(proposals, self.pool.map(lambda p: self._measure(p.code, audio=False), proposals)):
            cheap.append((p, r, R.score(r, cur, None, target, key=self.key)))
        ranked = sorted(cheap, key=lambda t: t[2].total, reverse=True)

        # Listening pass for the best few, rendered side by side on the engine's pages. Candidates
        # that passed the cheap gate but are not rendered have no comparable score and are left out.
        heard = [(p, r, s) for p, r, s in ranked if s.ok][: cfg.render_top]
        scored = [(p, r, s) for p, r, s in ranked if not s.ok]
        for (p, _, _), r in zip(heard, self.pool.map(lambda t: self._measure(t[0].code, audio=True), heard)):
            scored.append((p, r, R.score(r, cur, self.history, target, key=self.key)))

        stay = R.score(cur, cur, self.history[:-1] or None, target, key=self.key)  # value of changing nothing
        valid = [(p, r, s) for p, r, s in scored if s.ok]
        chosen = None
        if valid:
            totals = np.array([s.total for _, _, s in valid])
            w = np.exp((totals - totals.max()) / max(cfg.temperature, 1e-6))
            pick = valid[self.rng.choices(range(len(valid)), weights=w.tolist())[0]]
            # "stay" pays no transition cost, so compare on the terms both have.
            base = float(np.mean([v for k, v in stay.terms.items() if k in ("health", "quality", "structure", "align")] or [0.0]))
            gain = float(np.mean([v for k, v in pick[2].terms.items() if k in ("health", "quality", "structure", "align")] or [0.0])) - base
            if gain >= cfg.min_gain or self.stale >= cfg.max_stale_steps:
                chosen = pick

        record = {
            "step": self.step_no, "t": time.time(), "hint": hint, "tags": self.tags(target), "target_energy": round(target, 3),
            "energy": round(cur.energy, 3), "prev_code": cur.code, "proposals": len(proposals),
            "valid": len(valid), "ms": round((time.monotonic() - t0) * 1000), "propose_ms": round((t_proposed - t0) * 1000),
            "candidates": [{"op": p.op, "note": p.note, "code": p.code, "hole": p.hole, "score": s.as_dict(),
                            "sym": {k: v for k, v in r.sym.items() if k != "density_by_voice"} if r.ok else None,
                            "audio": r.audio, "observed": r.observed or None,
                            "chosen": chosen is not None and p.code == chosen[0].code} for p, r, s in scored],
        }
        if chosen:
            p, r, s = chosen
            self.current, self.stale = r, 0
            self._remember(r)
            record.update(accepted=True, op=p.op, note=p.note, score=s.as_dict(), code=p.code)
        else:
            self.stale += 1
            record.update(accepted=False, code=cur.code)
        record["playing"] = {"observed": self.current.observed or None, "critics": self.current.critics or None,
                             "key": self.current.sym.get("key"), "in_key": in_key(self.current.sym.get("pc"), self.key)}
        if self.log:
            self.log.write(json.dumps(record, default=float) + "\n")
            self.log.flush()
        self.step_no += 1
        return record

    def run(self, steps: int | None = None, minutes: float | None = None, realtime: bool = True, on_step=None) -> None:
        deadline = time.monotonic() + minutes * 60 if minutes else None
        if realtime:
            self.engine.push(self.current.code, quantize=0, note="seed")
        while (steps is None or self.step_no < steps) and (deadline is None or time.monotonic() < deadline):
            started = time.monotonic()
            rec = self.step()
            if realtime and rec["accepted"]:
                self.engine.push(rec["code"], quantize=self.cfg.quantize, note=rec["note"])
            if on_step:
                on_step(rec)
            if realtime:
                period = self.cfg.cycles_per_step / self.current.cps
                time.sleep(max(0.0, period - (time.monotonic() - started)))
