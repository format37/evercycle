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

from . import audio as A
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
    # How often a step must end in a change, 0..1: the least share of steps that do. 1: every step
    # keeps a candidate; 0.25: at least every fourth; 0: only a candidate that is not worse than
    # staying put is ever kept. None: 1 / (max_stale_steps + 1) with the reward, 0 with enjoyment.
    updates: float | None = None
    seed: int | None = None
    # How deep a step goes, 0 (one number) .. 1 (half of the layers), and where it lands, 0 (always
    # the layer longest without an edit) .. 1 (always the layer edited last). None: the first
    # controller's sizes, and a layer drawn at random (propose.InfillProposer).
    change: float | None = None
    focus: float | None = None
    live: bool = False  # read style, energy, change, focus, updates and temperature from the player's controls before every step
    # What chooses among the candidates that were heard. "reward": a draw by reward among those
    # that are not worse than staying put. "enjoyment": the candidate a listening model enjoys most (Audiobox
    # content enjoyment, loaded as an observer), kept only when it is not below the version that
    # plays; the reward is then the gate and the first sieve, and that model is no longer held out.
    select: str = "reward"
    min_enjoyment_gain: float = 0.0
    temperature_of_editor: float | None = None  # sampling temperature of the model that writes (None: the adapter's own, 0.7)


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
        self.credit = 0.0  # every step adds `updates`, a kept edit spends 1; with 1 saved up a step is due a change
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
        self.opening = self.current
        self._remember(self.current)

    def controls(self) -> dict:
        """What steers the next step: the configuration, with the live controls of the player
        page laid over it when the session runs live (docs/kickoff.md, step 2). A control nobody
        touched is absent there, and the session keeps its own value. `updates` is how often a
        step must end in a change (Config.updates)."""
        out = {"change": self.cfg.change, "focus": self.cfg.focus, "energy": None, "style": self.style, "temperature": self.cfg.temperature_of_editor,
               "updates": self.cfg.updates}
        if not self.cfg.live:
            return out
        try:
            live = self.engine.controls()
        except Exception:  # the music does not stop for a control that cannot be read
            return out
        for k, top in (("change", 1.0), ("focus", 1.0), ("energy", 1.0), ("temperature", 1.5), ("updates", 1.0)):
            v = live.get(k)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out[k] = float(min(max(v, 0.0), top))
        if isinstance(live.get("style"), str) and live["style"].strip():
            out["style"] = live["style"].strip()[:300]
        return out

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
        ctl = self.controls()
        if ctl["style"] != self.style:  # a new style text: the editor's @style tag and the prompt of the reward's style term
            self.style = self.prompt = ctl["style"]
        change = ctl["change"]
        model = getattr(self.proposer, "model", None)
        if ctl["temperature"] is not None and hasattr(model, "temperature"):
            model.temperature = ctl["temperature"]
        target = self.target_energy() if ctl["energy"] is None else ctl["energy"]
        gap = target - cur.energy
        hint = "grow" if gap > 0.12 else "shrink" if gap < -0.12 else "vary"
        t0 = time.monotonic()
        steer = {"change": change, "focus": ctl["focus"]} if getattr(self.proposer, "steerable", False) else {}
        proposals: list[Proposal] = self.proposer.propose(cur.code, cfg.candidates, hint=hint, key=self.key, tags=self.tags(target), **steer)
        t_proposed = time.monotonic()

        # Cheap pass: events only. Most bad candidates die here without a render.
        cheap = []
        for p, r in zip(proposals, self.pool.map(lambda p: self._measure(p.code, audio=False), proposals)):
            s = R.score(r, cur, None, target, key=self.key, change=change)
            if s.ok and r.same_events(cur):  # the same events with the same values: no step, and not worth a render
                s.distance, s.audible = 0.0, False
            cheap.append((p, r, s))
        ranked = sorted(cheap, key=lambda t: t[2].total, reverse=True)

        # Listening pass for the best few, rendered side by side on the engine's pages. Candidates
        # that passed the cheap gate but are not rendered have no comparable score and are left out.
        heard = [(p, r, s) for p, r, s in ranked if s.ok and s.audible][: cfg.render_top]
        scored = [(p, r, s) for p, r, s in ranked if not (s.ok and s.audible)]
        for (p, _, _), r in zip(heard, self.pool.map(lambda t: self._measure(t[0].code, audio=True), heard)):
            scored.append((p, r, R.score(r, cur, self.history, target, key=self.key, change=change)))

        stay = R.score(cur, cur, self.history[:-1] or None, target, key=self.key)  # value of changing nothing
        valid = [(p, r, s) for p, r, s in scored if s.ok]
        steps = [t for t in valid if t[2].audible]  # a candidate nobody could tell from what plays is no step
        updates = ctl["updates"]
        if updates is None:  # with enjoyment a set may stand still instead of taking a step down
            updates = 1.0 / (cfg.max_stale_steps + 1) if cfg.select == "reward" else 0.0
        self.credit = min(self.credit + updates, 1.0 + updates)
        due = self.credit >= 1.0 - 1e-9  # a change is owed: a candidate is kept even when none is as good as what plays
        chosen, gains, floor = None, [], cfg.min_gain
        enjoy = lambda r: ((r.observed or {}).get("aesthetics") or {}).get("CE")
        if cfg.select == "enjoyment":
            floor = cfg.min_enjoyment_gain
            rated = [t for t in steps if enjoy(t[1]) is not None]
            if rated and enjoy(cur) is not None:
                gains = [enjoy(t[1]) - enjoy(cur) for t in rated]
                if max(gains) >= floor or due:
                    chosen = rated[int(np.argmax(gains))]
        elif steps:
            # "stay" pays no transition cost, so compare on the terms both have.
            shared = lambda s: float(np.mean([v for k, v in s.terms.items() if k in ("health", "quality", "structure", "align")] or [0.0]))
            gains = [shared(s) - shared(stay) for _, _, s in steps]
            # The draw is among the candidates that pass, so that one of them is never lost to a
            # draw that fell on a candidate that does not; among all of them when a change is owed.
            pool = [t for t, g in zip(steps, gains) if g >= floor] or (steps if due else [])
            if pool:
                totals = np.array([s.total for _, _, s in pool])
                w = np.exp((totals - totals.max()) / max(cfg.temperature, 1e-6))
                chosen = pool[self.rng.choices(range(len(pool)), weights=w.tolist())[0]]
        forced = bool(chosen is not None and max(gains) < floor)

        record = {
            "step": self.step_no, "t": time.time(), "hint": hint, "tags": self.tags(target), "target_energy": round(target, 3),
            "controls": {"change": change, "focus": ctl["focus"], "energy": ctl["energy"], "temperature": getattr(model, "temperature", None),
                         "updates": updates},
            # Why the step was kept or not: how the best candidate compares with staying put (reward
            # terms both have, or enjoyment), the least that passes, how many passed, and whether a
            # change was owed and taken from below that line.
            "gate": {"passing": int(sum(g >= floor for g in gains)), "best_gain": round(max(gains), 4) if gains else None, "floor": floor, "forced": forced},
            "energy": round(cur.energy, 3), "prev_code": cur.code, "proposals": len(proposals),
            "valid": len(valid), "audible": len(steps), "ms": round((time.monotonic() - t0) * 1000), "propose_ms": round((t_proposed - t0) * 1000),
            "candidates": [{"op": p.op, "note": p.note, "code": p.code, "hole": p.hole, "holes": list(p.holes) or None, "where": p.where, "score": s.as_dict(),
                            "sym": {k: v for k, v in r.sym.items() if k != "density_by_voice"} if r.ok else None,
                            "audio": r.audio, "observed": r.observed or None,
                            "chosen": chosen is not None and p.code == chosen[0].code} for p, r, s in scored],
        }
        if chosen:
            p, r, s = chosen
            self.current, self.credit = r, max(0.0, self.credit - 1.0)
            self._remember(r)
            record.update(accepted=True, op=p.op, note=p.note, where=p.where, score=s.as_dict(), code=p.code)
        else:
            record.update(accepted=False, code=cur.code)
        if hasattr(self.proposer, "feedback"):
            self.proposer.feedback(cur.code, chosen[0] if chosen else None)
        # Distance travelled (docs/kickoff.md, step 0): how far this step moved the sound, and how
        # far the session now is from its opening. `learned` says which distance it is.
        far = self.current.emb is not None and self.opening.emb is not None
        record["moved"] = {"step": round(chosen[2].distance, 5) if chosen and chosen[2].distance is not None else None,
                           "from_opening": round(A.distance(self.current.emb, self.opening.emb), 5) if far else None,
                           "learned": self.current.learned_emb}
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
