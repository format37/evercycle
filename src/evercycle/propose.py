"""Editors that propose the next version of the playing program.

`RuleProposer` is the non-ML baseline (and a source of synthetic edit pairs). `InfillProposer`
drives any fill-in-the-middle model (evercycle.models), which is where the diffusion LM goes.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass
from typing import Protocol

from . import blocks as B
from .critics import beatless


@dataclass(frozen=True)
class Proposal:
    code: str
    op: str  # add | drop | vary | rewrite
    note: str
    # What a model wrote and where: (prefix, fill, suffix, kind), with prefix + fill + suffix == code.
    # Logged with every candidate so that scored rollouts can be turned back into training examples.
    hole: tuple[str, str, str, str] | None = None


class Proposer(Protocol):
    def propose(self, code: str, k: int, hint: str = "vary", key: str | None = None, tags: dict | None = None) -> list[Proposal]: ...


# --- rule-based baseline ------------------------------------------------------------------

DRUMS = [
    ('kick', 's("bd*4")'), ('kick', 's("bd ~ ~ bd ~ ~ bd ~")'), ('kick', 's("bd(3,8)")'), ('kick', 's("bd(<3 5>,8)")'),
    ('hats', 's("hh*8").gain("0.5 0.3")'), ('hats', 's("hh*16").gain(sine.range(0.2, 0.5).fast(4))'),
    ('hats', 's("~ hh").fast(4)'), ('open hat', 's("~ oh").fast(2).gain(0.4)'),
    ('clap', 's("~ cp").fast(2)'), ('snare', 's("~ sd").fast(2)'), ('rim', 's("rim(5,8,<0 2>)").gain(0.5)'),
    ('perc', 's("perc(3,8,<0 3>)").gain(0.5)'),
]
BANKS = ["RolandTR909", "RolandTR808", "RolandTR707", "LinnDrum", "AkaiLinn"]
BASS = ['n("0 ~ 0 [~ 3]")', 'n("0 0 ~ 0 ~ 0 3 ~")', 'n("<0 0 3 5>*4")', 'n("0(3,8) <3 5>(3,8,2)")', 'n("0 ~ ~ 0 ~ ~ <7 5> ~")']
LEAD = ['n("0 2 4 <7 6>")', 'n("<0 4 2 6>*8")', 'n("0 [2 4] ~ <7 9>")', 'n("~ 4 ~ <2 7>").off(1/8, x => x.add(7))']
PADS = ['n("<[0,2,4] [3,5,7] [-2,0,2] [1,3,5]>")', 'n("<[0,4,7] [0,3,7]>/2")']
SYNTHS = ["sawtooth", "square", "triangle", "supersaw"]
FX = [
    ".room(0.3)", ".delay(0.25)", ".lpf(sine.range(400, 3000).slow(8))", ".lpf(1200)", ".hpf(300)", ".jux(rev)",
    ".degradeBy(0.2)", ".sometimesBy(0.3, x => x.speed(2))", '.ply("<1 2>")', ".swingBy(1/6, 4)", ".pan(sine.slow(4))",
    ".gain(0.7)", ".shape(0.2)", ".delay(0.4).delaytime(0.375)", ".off(1/8, x => x.gain(0.4))", ".every(4, x => x.fast(2))",
]
PARAM = re.compile(r"\.(lpf|hpf|gain|room|delay|decay|release|attack|shape|degradeBy|size)\((\d*\.?\d+)\)")
RANGES = {"lpf": (120, 8000), "hpf": (40, 4000), "gain": (0.1, 1.0), "room": (0, 0.9), "delay": (0, 0.8), "decay": (0.03, 1.5),
          "release": (0.02, 3), "attack": (0.001, 1), "shape": (0, 0.6), "degradeBy": (0, 0.7), "size": (0.1, 8)}
STRING = re.compile(r'"([^"\n]{3,})"')


def _num(v: float) -> str:
    s = f"{v:.3g}"
    return str(int(float(s))) if "e" in s else s


class RuleProposer:
    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)

    def propose(self, code: str, k: int, hint: str = "vary", key: str | None = None, tags: dict | None = None) -> list[Proposal]:
        out: dict[str, Proposal] = {}
        scale = (key or "C:minor").replace("#", "s") if key and key != "none" else "C:minor"
        self._drums = not beatless((tags or {}).get("style"))  # ambient gets no kick, hats or snare
        ops = {"grow": [self._add, self._add, self._vary], "shrink": [self._drop, self._drop, self._vary], "vary": [self._vary, self._vary, self._add, self._drop]}[hint]
        for _ in range(k * 6):
            if len(out) >= k:
                break
            p = self.rng.choice(ops)(B.split(code), scale)
            if p and p.code != code:
                out.setdefault(p.code, p)
        return list(out.values())

    def _add(self, blocks, scale):
        r = self.rng
        kind = r.choice(["drums", "drums", "bass", "lead", "pad"] if getattr(self, "_drums", True) else ["bass", "lead", "pad", "pad"])
        if kind == "drums":
            name, pat = r.choice(DRUMS)
            body = f'{pat}.bank("{r.choice(BANKS)}")' if r.random() < 0.7 else pat
        else:
            pat, octave, name = {"bass": (r.choice(BASS), 1, "bass"), "lead": (r.choice(LEAD), 4, "lead"), "pad": (r.choice(PADS), 3, "pad")}[kind]
            tonic, mode = scale.split(":")
            body = f'{pat}.scale("{tonic}{octave}:{mode}").s("{r.choice(SYNTHS)}")'
            body += {"bass": ".lpf(700).decay(0.2).sustain(0)", "lead": ".lpf(2500).decay(0.15).sustain(0.2).gain(0.5)", "pad": ".attack(0.3).release(1.5).lpf(1500).gain(0.35)"}[kind]
        if r.random() < 0.4:
            body += r.choice(FX)
        text = f"// {name}\n$: {body}\n"
        return Proposal(B.join(B.insert(blocks, len(blocks), text)), "add", f"add {name}")

    def _drop(self, blocks, scale):
        idx = B.layers(blocks)
        if len(idx) <= 2:
            return None
        i = self.rng.choice(idx)
        return Proposal(B.join(B.remove(blocks, i)), "drop", f"drop {blocks[i].comment or 'layer'}")

    def _vary(self, blocks, scale):
        idx = B.layers(blocks)
        if not idx:
            return None
        r = self.rng
        i = r.choice(idx)
        text = blocks[i].text
        choice = r.random()
        params = list(PARAM.finditer(text))
        if choice < 0.35 and params:
            m = r.choice(params)
            lo, hi = RANGES[m.group(1)]
            v = min(hi, max(lo, float(m.group(2)) * r.choice([0.5, 0.7, 1.4, 2.0]) or lo + 0.1 * (hi - lo)))
            new = text[: m.start(2)] + _num(v) + text[m.end(2) :]
            note = f"{m.group(1)} {m.group(2)} -> {_num(v)}"
        elif choice < 0.65:
            new = text.rstrip("\n") + r.choice(FX) + "\n"
            note = "add an effect"
        else:
            strings = [m for m in STRING.finditer(text) if " " in m.group(1) and ":" not in m.group(1)]
            if not strings:
                return None
            m = r.choice(strings)
            new = text[: m.start(1)] + self._mutate_mini(m.group(1)) + text[m.end(1) :]
            note = "vary the pattern"
        return Proposal(B.join(B.replace(blocks, i, new)), "vary", f"{note} ({blocks[i].comment or 'layer'})")

    def _mutate_mini(self, s: str) -> str:
        """Small edits on top-level steps of a mini-notation string."""
        steps, depth, cur = [], 0, ""
        for ch in s:
            if ch in "[<(":
                depth += 1
            elif ch in "]>)":
                depth -= 1
            if ch == " " and depth == 0:
                if cur:
                    steps.append(cur)
                cur = ""
            else:
                cur += ch
        if cur:
            steps.append(cur)
        if len(steps) < 2:
            return s
        r = self.rng
        i, j = r.sample(range(len(steps)), 2)
        op = r.choice(["swap", "rest", "double", "alternate", "rotate"])
        if op == "swap":
            steps[i], steps[j] = steps[j], steps[i]
        elif op == "rest":
            steps[i] = "~"
        elif op == "double" and steps[i] != "~" and not steps[i].startswith("<"):
            steps[i] = f"[{steps[i]} {steps[i]}]"
        elif op == "alternate" and steps[i] != steps[j] and not steps[i].startswith("<") and "," not in steps[j]:
            steps[i] = f"<{steps[i]} {steps[j]}>"
        else:
            steps = steps[1:] + steps[:1]
        return " ".join(steps)


# --- model-backed editor --------------------------------------------------------------------

# Roles the controller can ask for when a layer is added: (hint comment, words that show the
# role is already there, in a layer's comment or code).
ROLES = [
    ("kick", ("kick", '"bd', " bd", "bd*", "bd(")),
    ("hi-hats", ("hat", '"hh', " hh", "hh*", "oh")),
    ("clap", ("clap", "cp")),
    ("snare", ("snare", "sd", "rim")),
    ("percussion", ("perc", "tom", "conga", "shaker", '"lt', '"ht', "cb")),
    ("bass", ("bass", "sub")),
    ("lead", ("lead", "melody", "hook")),
    ("pad", ("pad", "drone", "strings")),
    ("chord stab", ("stab", "chord")),
    ("arpeggio", ("arp",)),
    ("texture", ("texture", "noise", "fx", "atmos")),
]
DRUM_ROLES = {"kick", "hi-hats", "clap", "snare", "percussion"}


def has_role(block, role: str) -> bool:
    words = dict(ROLES)[role]
    text = ((block.comment or "") + " " + block.body).lower()
    return any(w in text for w in words)


def droppable(blocks: list, idx: list[int]) -> list[int]:
    """Layers the controller may remove. The only kick layer is kept: a rollout in drum and bass
    dropped its whole break, the style term of the reward still read 1.0, and the held-out
    aesthetics score fell from 5.7 to 4.0. The beat is the one layer these styles cannot lose."""
    kicks = [i for i in idx if has_role(blocks[i], "kick")]
    return [i for i in idx if not (len(kicks) == 1 and i == kicks[0])]


def missing_roles(code: str, style: str | None = None) -> list[str]:
    """Roles a new layer could take. A beatless style (ambient) is never offered a drum role."""
    layers = [b for b in B.split(code) if b.kind == "layer" and not b.muted]
    text = " ".join(((b.comment or "") + " " + b.body).lower() for b in layers)
    wanted = [(name, words) for name, words in ROLES if not (beatless(style) and name in DRUM_ROLES)]
    return [name for name, words in wanted if not any(w in text for w in words)] or [name for name, _ in wanted]


class InfillProposer:
    """Turns a fill-in-the-middle model into an editor. The controller decides where to edit and
    what kind of thing goes there (published results show masked diffusion LMs fill a known
    region well and choose regions poorly); the model writes the block.

    grow: add a layer, with a role comment as the hint. vary: rewrite a layer, re-mask part of
    it, or refill one pattern string or effect chain. shrink: drop a layer (no model needed)."""

    def __init__(self, model, seed: int | None = None, max_layers: int = 10):
        self.max_layers = max_layers  # the reward's size gate: adding beyond it can never pass
        if not hasattr(model, "infill"):  # a plain (prefix, suffix, n) -> texts function
            from .models.base import Infiller

            fn = model
            model = Infiller()
            model.infill = lambda prefix, suffix, n, kind="layer": fn(prefix, suffix, n)
        self.model = model
        self.rng = random.Random(seed)

    def _head(self, tags: dict | None, intent: str) -> str:
        from . import data as D

        return D.header({**(tags or {}), "intent": intent})

    def propose(self, code: str, k: int, hint: str = "vary", key: str | None = None, tags: dict | None = None) -> list[Proposal]:
        blocks = B.split(code)
        idx = [i for i in B.layers(blocks) if not blocks[i].muted]
        out: dict[str, Proposal] = {}
        if hint == "shrink" and len(idx) > 2:
            free = droppable(blocks, idx)
            for i in self.rng.sample(free, min(k, len(free))):
                c = B.join(B.remove(blocks, i))
                out[c] = Proposal(c, "drop", f"drop {blocks[i].comment or 'layer'}")
            return list(out.values())
        if (hint == "grow" and len(idx) < self.max_layers) or len(idx) < 2:
            self._grow(code, k, tags, out)
        else:  # vary; also "grow" at the layer limit, where more energy has to come from what is there
            modes = self.rng.sample(["remask", "remask", "rewrite", "string", "chain"], 2)
            for mode, n in zip(modes, (k - k // 2, k // 2)):
                if n:
                    self._vary(code, blocks, idx, mode, n, tags, out)
        out.pop(code, None)
        return list(out.values())

    def _grow(self, code: str, k: int, tags: dict | None, out: dict[str, Proposal]) -> None:
        base = code if code.endswith("\n") else code + "\n"
        if not base.endswith("\n\n"):
            base += "\n"
        roles = missing_roles(code, (tags or {}).get("style"))
        picks = self.rng.sample(roles, min(len(roles), 2 if k >= 4 else 1))
        share = [k // len(picks) + (1 if j < k % len(picks) else 0) for j in range(len(picks))]
        for role, n in zip(picks, share):
            prefix = base + f"// {role}\n"
            for f in self.model.infill(self._head(tags, "grow") + prefix, "", n, "layer"):
                if f.strip():
                    f = f if f.endswith("\n") else f + "\n"
                    out[prefix + f] = Proposal(prefix + f, "add", f"add {role}", (prefix, f, "", "layer"))

    def _vary(self, code: str, blocks: list, idx: list[int], mode: str, n: int, tags: dict | None, out: dict[str, Proposal]) -> None:
        from . import examples as E

        head = self._head(tags, "vary")
        if mode in ("string", "chain"):
            ex = (E.string_example if mode == "string" else E.chain_example)(code, "", self.rng)
            if ex is None:
                mode = "remask"
            else:
                for f in self.model.infill(head + ex.prefix, ex.suffix, n, mode):
                    if f.strip() and f != ex.target:
                        c = ex.prefix + f + ex.suffix
                        out[c] = Proposal(c, "vary", f"new {'pattern' if mode == 'string' else 'sound chain'}", (ex.prefix, f, ex.suffix, mode))
                return
        i = self.rng.choice(idx)
        prefix, suffix = B.infill_context(blocks, i)
        old = blocks[i].body
        tail = old[len(old.rstrip("\n")) + 1 :]  # blank lines after the statement stay in place
        what = blocks[i].comment or "layer"
        if mode == "remask":
            strength = self.rng.uniform(0.25, 0.6)
            fills = self.model.vary(head + prefix, old.rstrip("\n") + "\n", tail + suffix, n, strength, "layer")
            note = f"vary {what}"
        else:
            fills = self.model.infill(head + prefix, tail + suffix, n, "layer")
            note = f"rewrite {what}"
        for f in fills:
            if f.strip() and f.strip() != old.strip():
                f = f if f.endswith("\n") else f + "\n"
                c = prefix + f + tail + suffix
                out[c] = Proposal(c, "vary" if mode == "remask" else "rewrite", note, (prefix, f, tail + suffix, "layer"))
