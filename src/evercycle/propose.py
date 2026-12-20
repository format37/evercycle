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
    op: str  # add | drop | vary | rewrite | several
    note: str
    # What a model wrote and where: (prefix, fill, suffix, kind), with prefix + fill + suffix == code.
    # Logged with every candidate so that scored rollouts can be turned back into training examples.
    hole: tuple[str, str, str, str] | None = None
    # An edit of several windows is filled one window after another, each with the fills before it
    # in place: every hole in that order. `hole` is the last of them, the one that gives `code`.
    holes: tuple[tuple[str, str, str, str], ...] = ()
    # Where the step landed: stay (on the layer the edit before wrote) | move | several | new | drop.
    where: str | None = None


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


# How many candidates a step can afford with a model that fills one context at a time: after the
# first window every candidate has its own program, so an edit of several windows costs a call per
# candidate and window (docs/kickoff.md, step 0). A model that fills rows with different contexts
# in one pass (`batches_rows`) keeps all its candidates.
def affordable(k: int, windows: int) -> int:
    return k if windows <= 1 else max(2, round(k * 2 / 3)) if windows == 2 else max(2, k // 2)


SMALL = ("number", "string", "chain")  # holes inside a layer, smallest first


class InfillProposer:
    """Turns a fill-in-the-middle model into an editor. The controller decides where to edit and
    what kind of thing goes there (published results show masked diffusion LMs fill a known
    region well and choose regions poorly); the model writes the block.

    `change` (0..1) is how deep a step goes:

        0   .. 0.2   one window: one number, one string or one method chain
        0.2 .. 0.5   one window: part of a layer re-masked (strength 0.25 rising to 0.9) or the
                     whole layer; a layer added or dropped when the conductor asks for it
        0.5 .. 0.8   two windows: two layers, or a layer and a new or dropped one
        0.8 .. 1     up to half of the layers rewritten, with a layer added or dropped

    Without it (None) the first controller's sizes apply: a new layer when growing, otherwise two
    of: re-mask 25-60% of a layer, rewrite a layer, refill one string, refill one chain.

    `focus` (0..1) is where a step lands: with that probability on the layer the last kept edit
    wrote, with smaller holes when `change` allows; otherwise on the layer that has gone longest
    without an edit. Without it (None) the layer is drawn at random."""

    steerable = True  # takes `change` and `focus`, and wants `feedback` after every step

    def __init__(self, model, seed: int | None = None, max_layers: int = 10):
        self.max_layers = max_layers  # the reward's size gate: adding beyond it can never pass
        if not hasattr(model, "infill"):  # a plain (prefix, suffix, n) -> texts function
            from .models.base import Infiller

            fn = model
            model = Infiller()
            model.infill = lambda prefix, suffix, n, kind="layer": fn(prefix, suffix, n)
        self.model = model
        self.rng = random.Random(seed)
        # What the controller remembers of the session: when each layer that plays was last
        # written by a kept edit, which layers the last kept edit wrote, and how many steps have
        # passed since without one.
        self.steps = 0
        self.edited: dict[str, int] = {}
        self.last: tuple[str, ...] = ()
        self.misses = 0

    def feedback(self, old: str, kept: Proposal | None) -> None:
        """Told after every step what became of it: the proposal that was kept, or None."""
        self.steps += 1
        if kept is None:
            self.misses += 1
            return
        playing = set(B.bodies(kept.code))
        self.edited = {t: n for t, n in self.edited.items() if t in playing}
        self.last = tuple(B.edit(old, kept.code)["added"])
        self.edited.update({t: self.steps for t in self.last})
        self.misses = 0

    def _head(self, tags: dict | None, intent: str) -> str:
        from . import data as D

        return D.header({**(tags or {}), "intent": intent})

    # -- where

    def _places(self, blocks: list, idx: list[int], focus: float | None, m: int = 1) -> tuple[list[int], str]:
        """`m` different layers to edit, the first chosen by the focus policy, and whether that
        first one is the layer of the edit before (stay) or another (move)."""
        text = {i: B.fold(blocks[i].body) for i in idx}
        here = [i for i in idx if text[i] in self.last]
        age = lambda i: self.edited.get(text[i], 0)
        if focus is None:
            order = self.rng.sample(idx, len(idx))
        else:
            order = sorted(self.rng.sample(idx, len(idx)), key=age)  # longest without an edit first, ties in random order
            # Two steps in a row with nothing kept: the place is not giving anything, move on.
            if here and self.misses < 2 and self.rng.random() < focus:
                first = self.rng.choice(here)
                order = [first] + [i for i in order if i != first]
            else:
                order = [i for i in order if i not in here] + [i for i in order if i in here]
        return order[:m], "stay" if order[0] in here else "move"

    # -- one window

    def _hole(self, code: str, w: tuple) -> tuple[str, str, str, str] | None:
        """Where window `w` is in `code`: (prefix, suffix, kind of hole, what is there now), or
        None when the program has no such place (a layer that is gone, or one without a number)."""
        from . import examples as E

        if w[0] == "add":
            base = code if code.endswith("\n") else code + "\n"
            if not base.endswith("\n\n"):
                base += "\n"
            return base + f"// {w[1]}\n", "", "layer", ""
        blocks = B.split(code)
        i = next((j for j, b in enumerate(blocks) if b.kind == "layer" and b.text == w[1]), None)
        if i is None:
            return None
        if w[0] in SMALL:
            ex = E.MAKERS[w[0]](code, "", self.rng, index=i)
            return (ex.prefix, ex.suffix, w[0], ex.target) if ex else None
        prefix, suffix = B.infill_context(blocks, i)
        old = blocks[i].body
        tail = old[len(old.rstrip("\n")) + 1 :]  # blank lines after the statement stay in place
        return prefix, tail + suffix, "layer", old.rstrip("\n") + "\n"

    @staticmethod
    def _splice(hole: tuple[str, str, str, str], fill: str) -> tuple[str, tuple] | None:
        """The program with a fill in its hole, or None for a fill that gives nothing: an empty
        one, one that puts back what was there, or a layer that is a copy of another layer of the
        program. A copy adds no part, only level, and it is a trap: asked to rewrite a layer whose
        twin is in sight, the model writes the twin again (a session at change 1 stood still on
        three equal bass layers for that reason)."""
        prefix, suffix, kind, old = hole
        if not fill.strip() or fill.strip() == old.strip() or (kind != "layer" and fill == old):
            return None
        if kind == "layer":
            if not fill.endswith("\n"):
                fill += "\n"
            # A statement stands in for the hole: the role comment before it would else be read as
            # the end of the layer above, which then compares equal to nothing.
            if set(B.bodies(fill)) & set(B.bodies(prefix + "$: _\n" + suffix)):
                return None
        return prefix + fill + suffix, (prefix, fill, suffix, kind)

    def _window(self, code: str, w: tuple, n: int, tags: dict | None) -> list[tuple[str, tuple | None]]:
        """`n` versions of one window of one program, in one model call: [(new code, hole)]."""
        if w[0] == "drop":  # no model needed, and one result whatever n is
            blocks = B.split(code)
            i = next((j for j, b in enumerate(blocks) if b.kind == "layer" and b.text == w[1]), None)
            return [(B.join(B.remove(blocks, i)), None)] if i is not None else []
        hole = self._hole(code, w)
        if hole is None:
            return []
        prefix, suffix, kind, old = hole
        head = self._head(tags, "grow" if w[0] == "add" else "vary")
        if w[0] == "remask":  # with `strength` only that share of the layer's tokens is written again
            fills = self.model.vary(head + prefix, old, suffix, n, w[2], "layer")
        else:
            fills = self.model.infill(head + prefix, suffix, n, kind)
        return [x for x in (self._splice(hole, f) for f in fills) if x]

    def _window_each(self, codes: list[str], w: tuple, tags: dict | None) -> list[tuple[str, tuple | None] | None]:
        """One version of the window for each of several programs. A model that can fill rows
        with different contexts together (`infill_many`) does it in one call."""
        if w[0] in ("drop", "remask"):
            return [(self._window(c, w, 1, tags) or [None])[0] for c in codes]
        holes = [self._hole(c, w) for c in codes]
        head = self._head(tags, "grow" if w[0] == "add" else "vary")
        jobs = [(head + h[0], h[1]) for h in holes if h]
        kind = next((h[2] for h in holes if h), "layer")
        many = getattr(self.model, "infill_many", None)
        fills = iter(many(jobs, kind) if many else [(self.model.infill(pre, suf, 1, kind) or [""])[0] for pre, suf in jobs])
        return [self._splice(h, next(fills)) if h else None for h in holes]

    def _run(self, code: str, plan: list[tuple], n: int, tags: dict | None, where: str, out: dict[str, Proposal]) -> None:
        """Carry out a plan of windows for `n` candidates. The first window the model fills is one
        call for all of them, with one context. From then on every candidate has its own program:
        each later window is filled for all of them together where the model can, else one by one.
        A window that gives a candidate nothing (`_splice`, or a layer that is gone) is passed
        over: the candidate goes on with its other windows, and is dropped only when none of them
        changed the program. Dropping it for one such window left a step of four or five windows
        without any candidate as soon as one layer could not be rewritten."""
        rows, fanned = [(code, [], [])], False  # the program, its holes, the windows that took
        for w in plan:
            if fanned or w[0] == "drop":
                got = self._window_each([c for c, _, _ in rows], w, tags)
                rows = [(g[0], holes + ([g[1]] if g[1] else []), took + [w]) if g else (c, holes, took) for (c, holes, took), g in zip(rows, got)]
            else:
                ((c, holes, took),) = rows  # one program until the model's first fills
                got = self._window(c, w, n, tags)[:n]
                rows = [(c2, holes + ([h] if h else []), took + [w]) for c2, h in got] + [(c, holes, took)] * (n - len(got))
                fanned = True
        for c, holes, took in rows:
            if took:
                self._emit(c, holes, took, where if len(took) == len(plan) else self._landed(took), out)

    def _landed(self, took: list[tuple]) -> str:
        """Where a step landed that lost some of its windows."""
        if len(took) > 1:
            return "several"
        w = took[0]
        if w[0] in ("add", "drop"):
            return "new" if w[0] == "add" else "drop"
        return "stay" if B.fold(B.split(w[1])[0].body) in self.last else "move"

    def _run_all(self, code: str, plans: list[tuple[list[tuple], int, str]], tags: dict | None, out: dict[str, Proposal]) -> None:
        """Several plans (windows, candidates, where) at once. A model that fills rows with
        different contexts in one pass gets one call for each window position, with every
        candidate of every plan in it; another model gets the plans one after another."""
        fill = getattr(self.model, "fill_many", None) if getattr(self.model, "batches_rows", False) else None
        if fill is None:
            for plan, n, where in plans:
                self._run(code, plan, n, tags, where, out)
            return
        rows = [{"plan": k, "code": code, "holes": [], "took": []} for k, (_, n, _) in enumerate(plans) for _ in range(n)]
        for at in range(max(len(plan) for plan, _, _ in plans)):
            jobs, owners = [], []
            for row in rows:
                plan = plans[row["plan"]][0]
                if at >= len(plan):
                    continue
                w = plan[at]
                if w[0] == "drop":
                    got = self._window(row["code"], w, 1, tags)
                    if got:
                        row["code"] = got[0][0]
                        row["took"].append(w)
                    continue
                hole = self._hole(row["code"], w)
                if hole is None or hole[2] != "layer":  # the small holes have lengths of their own and are single windows
                    continue
                again = w[0] == "remask"
                jobs.append({"prefix": self._head(tags, "grow" if w[0] == "add" else "vary") + hole[0], "suffix": hole[1],
                             "old": hole[3] if again else None, "strength": w[2] if again else None})
                owners.append((row, hole, w))
            for (row, hole, w), f in zip(owners, fill(jobs, "layer") if jobs else []):
                got = self._splice(hole, f)
                if got:  # a window that gave nothing is passed over, as in `_run`
                    row["code"] = got[0]
                    row["holes"].append(got[1])
                    row["took"].append(w)
        for row in rows:
            if row["took"]:
                plan, _, where = plans[row["plan"]]
                self._emit(row["code"], row["holes"], row["took"], where if len(row["took"]) == len(plan) else self._landed(row["took"]), out)

    def _emit(self, code: str, holes: list[tuple], plan: list[tuple], where: str, out: dict[str, Proposal]) -> None:
        names = {"add": "add", "drop": "drop", "remask": "vary", "rewrite": "rewrite", "number": "new number in", "string": "new pattern in", "chain": "new sound chain in"}
        what = lambda w: w[1] if w[0] == "add" else (B.split(w[1])[0].comment or "layer")
        note = " + ".join(f"{names[w[0]]} {what(w)}" for w in plan)
        op = "several" if len(plan) > 1 else {"add": "add", "drop": "drop", "rewrite": "rewrite"}.get(plan[0][0], "vary")
        out.setdefault(code, Proposal(code, op, note, holes[-1] if holes else None, tuple(holes) if len(holes) > 1 else (), where))

    # -- one step

    def propose(self, code: str, k: int, hint: str = "vary", key: str | None = None, tags: dict | None = None,
                change: float | None = None, focus: float | None = None) -> list[Proposal]:
        blocks = B.split(code)
        idx = [i for i in B.layers(blocks) if not blocks[i].muted]
        out: dict[str, Proposal] = {}
        rng = self.rng
        layer = lambda i: blocks[i].text
        grow = (hint == "grow" and len(idx) < self.max_layers) or len(idx) < 2
        shrink = hint == "shrink" and len(idx) > 2 and not grow
        roles = missing_roles(code, (tags or {}).get("style"))
        halves = (k - k // 2, k // 2)
        c = None if change is None else min(max(float(change), 0.0), 1.0)

        if len(idx) < 2 or (grow and (c is None or 0.2 < c <= 0.5)):  # one new layer, under one or two role comments
            picks = rng.sample(roles, min(len(roles), 2 if k >= 4 else 1))
            share = [k // len(picks) + (1 if j < k % len(picks) else 0) for j in range(len(picks))]
            for role, n in zip(picks, share):
                self._run(code, [("add", role)], n, tags, "new", out)
        elif shrink and (c is None or 0.2 < c <= 0.5):  # no model needed
            free = droppable(blocks, idx)
            for i in rng.sample(free, min(k, len(free))):
                self._run(code, [("drop", layer(i))], 1, tags, "drop", out)
        elif c is None:  # vary; also "grow" at the layer limit, where more energy has to come from what is there
            (i,), where = self._places(blocks, idx, focus)
            for mode, n in zip(rng.sample(["remask", "remask", "rewrite", "string", "chain"], 2), halves):
                plan = [("remask", layer(i), rng.uniform(0.25, 0.6))] if mode == "remask" else [(mode, layer(i))]
                if n and not self._try(code, plan, n, tags, where, out):
                    self._run(code, [("remask", layer(i), rng.uniform(0.25, 0.6))], n, tags, where, out)
        elif c <= 0.2:  # one small hole; the conductor's wish reaches the model through the header tags
            (i,), where = self._places(blocks, idx, focus)
            for kind, n in zip(rng.sample(SMALL, 2), halves):
                if n and not self._try(code, [(kind, layer(i))], n, tags, where, out):
                    self._run(code, [("remask", layer(i), 0.25)], n, tags, where, out)
        elif c <= 0.5:  # one layer, more of it as `change` rises
            (i,), where = self._places(blocks, idx, focus)
            strength = 0.25 + (c - 0.2) / 0.3 * 0.65
            # Staying on a layer means going deeper into it: one of its strings or its chain.
            second = [(rng.choice(("string", "chain")), layer(i))] if where == "stay" and focus is not None else [("rewrite", layer(i))]
            if second[0][0] == "rewrite" and getattr(self.model, "batches_rows", False):  # both halves in one call
                self._run_all(code, [([("remask", layer(i), strength)], halves[0], where), (second, halves[1], where)], tags, out)
            else:
                if halves[0]:
                    self._run(code, [("remask", layer(i), strength)], halves[0], tags, where, out)
                if halves[1] and not self._try(code, second, halves[1], tags, where, out):
                    self._run(code, [("rewrite", layer(i))], halves[1], tags, where, out)
        else:  # several windows
            free = droppable(blocks, idx)
            together = getattr(self.model, "batches_rows", False)  # then more candidates cost no more calls
            if c <= 0.8:
                # Two plans, so that the reward has places to choose from: both start on the layer
                # the focus policy names, and differ in the second window.
                order, _ = self._places(blocks, idx, focus, 3)
                first = lambda i: ("rewrite", layer(i)) if rng.random() < 0.5 else ("remask", layer(i), 0.9)
                others = order[1:] or order
                plans = []
                for j in (others[0], others[-1]):
                    i = order[0] if j != order[0] else others[0]
                    spare = [d for d in free if d not in (i, j)] or [d for d in free if d != i]
                    if grow:
                        plans.append([first(i if not plans else j), ("add", rng.choice(roles))])
                    elif shrink and spare:
                        plans.append([("drop", layer(rng.choice(spare))), first(i if not plans else j)])
                    else:
                        plans.append([first(i), ("rewrite", layer(j))] if i != j else [first(i)])
                n = k if together else affordable(k, 2)
                self._run_all(code, [(plan, m, "several") for plan, m in zip(plans, (n - n // 2, n // 2)) if m], tags, out)
            else:
                picks, _ = self._places(blocks, idx, focus, max(2, len(idx) // 2))
                plan: list[tuple] = [("rewrite", layer(i)) for i in picks]
                rest = [d for d in free if d not in picks]
                extra = "add" if grow else "drop" if shrink else rng.choice(("add", "drop", "none"))
                if extra == "add" and len(idx) < self.max_layers:
                    plan.append(("add", rng.choice(roles)))
                elif extra == "drop" and rest and len(idx) > 2:
                    plan.insert(0, ("drop", layer(rng.choice(rest))))
                self._run_all(code, [(plan, k if together else affordable(k, len(plan)), "several")], tags, out)
        out.pop(code, None)
        return list(out.values())

    def _try(self, code: str, plan: list[tuple], n: int, tags: dict | None, where: str, out: dict[str, Proposal]) -> bool:
        """Run a plan; False when it gave nothing (a layer without a string, a number or a chain)."""
        before = len(out)
        self._run(code, plan, n, tags, where, out)
        return len(out) > before
