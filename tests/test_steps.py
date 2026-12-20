"""Depth and place of a step (docs/kickoff.md, step 0): the `change` and `focus` controls of the
controller, the reward bands that follow `change`, and the distance a session travels."""

import json
import random
from collections import Counter

import numpy as np

from evercycle import audio as A
from evercycle import blocks as B
from evercycle import examples as E
from evercycle import reward as R
from evercycle import travel as T
from evercycle.features import symbolic
from evercycle.models.base import trim
from evercycle.propose import InfillProposer, affordable

CODE = """setcpm(124/4)

// kick
$: s("bd*4").bank("RolandTR909").gain(0.9)

// hats
$: s("hh*8").gain("0.5 0.3").hpf(6000)

// bass
$: n("0 ~ 0 [~ 3]").scale("C1:minor").s("sawtooth").lpf(700).decay(0.2)

// pad
$: n("<[0,2,4] [3,5,7]>").scale("C3:minor").s("supersaw").lpf(1500).room(0.4)
"""


class Model:
    """Writes something recognisable into every kind of hole, and counts its calls."""

    def __init__(self):
        self.calls = []

    def infill(self, prefix, suffix, n, kind="layer"):
        self.calls.append((kind, n))
        fills = {"layer": '$: s("cp*2").gain({i})', "string": "cp*{i}", "chain": ".room(0.{i})", "number": "1{i}"}[kind]
        return [fills.format(i=len(self.calls) * 10 + i) for i in range(n)]

    def vary(self, prefix, old, suffix, n, strength=0.5, kind="layer"):
        self.calls.append(("remask", n, round(strength, 2)))
        return [old.rstrip("\n") + f".pan(0.{len(self.calls) * 10 + i})\n" for i in range(n)]


def test_what_an_edit_did():
    one = CODE.replace(".lpf(700)", ".lpf(900)")
    e = B.edit(CODE, one)
    assert e["kind"] == "rewrite" and e["layers"] == 1 and "lpf(900)" in e["added"][0] and "lpf(700)" in e["removed"][0]
    two = one.replace("hh*8", "hh*16").replace(".decay(0.2)", ".decay(0.1)")
    assert B.stays(e, B.edit(one, one.replace(".decay(0.2)", ".decay(0.1)"))) and not B.stays(e, B.edit(one, one.replace("hh*8", "hh*16")))
    assert B.edit(one, two)["kind"] == "several" and B.edit(one, two)["layers"] == 2
    added = CODE + '\n// clap\n$: s("~ cp")\n'
    assert B.edit(CODE, added)["kind"] == "add" and B.edit(added, CODE)["kind"] == "drop"
    assert B.edit(CODE, CODE.replace("124", "128"))["kind"] == "header" and B.edit(CODE, CODE)["kind"] == "none"
    assert B.edit(CODE, CODE.replace("// kick", "// the kick"))["kind"] == "header", "comments are not layers"
    assert len(B.bodies(CODE)) == 4 and all(b.startswith("$:") for b in B.bodies(CODE))


def test_number_holes_and_holes_on_a_chosen_layer():
    rng = random.Random(0)
    blocks = B.split(CODE)
    bass = next(i for i in B.layers(blocks) if "sawtooth" in blocks[i].text)
    seen = set()
    for _ in range(40):
        ex = E.number_example(CODE, "", rng, index=bass)
        assert ex.kind == "number" and ex.text == CODE and ex.target in ("700", "0.2"), ex.target  # C1 and the notes in strings are left alone
        seen.add(ex.target)
        assert E.string_example(CODE, "", rng, index=bass).prefix.count("$:") == 3  # inside the third layer
        assert E.chain_example(CODE, "", rng, index=bass).prefix.count("$:") == 3
    assert seen == {"700", "0.2"}
    assert E.number_example('setcpm(120/4)\n\n$: s("bd*4")\n\n$: s("hh*8")\n', "", rng) is None  # no number outside strings
    assert E.number_example(CODE, "", rng, index=0) is None  # block 0 is the header, not a layer
    assert "number" not in {E.sample({"code": CODE, "sym": symbolic([], 0.5, 4), "cps": 0.5}, rng).kind for _ in range(30)}, "not in the default mix"
    assert trim("900).gain(0.5)", "number") == "900" and trim(" 0.35\n", "number") == "0.35" and trim(".5", "number") == ".5"
    assert trim("sine.range(200, 900)", "number") == "" and trim("-12)", "number") == "-12"


def _props(change, focus=None, hint="vary", seed=0, k=6, code=CODE, model=None, proposer=None):
    model = model or Model()
    p = proposer or InfillProposer(model, seed=seed)
    return p.propose(code, k, hint=hint, tags={"key": "C:minor"}, change=change, focus=focus), model


def test_change_sets_the_size_of_a_step():
    for seed in range(6):
        small, m = _props(0.1, seed=seed)
        assert small and all(B.edit(CODE, p.code)["layers"] == 1 and p.op == "vary" and p.hole[3] in ("number", "string", "chain") for p in small)
        assert {c[0] for c in m.calls} <= {"number", "string", "chain"}
        grown, _ = _props(0.1, hint="grow", seed=seed)
        assert all(p.code.count("$:") == 4 for p in grown), "a small step never adds a layer"

        one, m = _props(0.35, seed=seed)
        assert one and all(B.edit(CODE, p.code)["kind"] == "rewrite" for p in one)
        assert any(c[0] == "remask" and abs(c[2] - 0.57) < 0.02 for c in m.calls), "re-mask strength rises with change"
        assert all(p.op == "add" and p.where == "new" for p in _props(0.35, hint="grow", seed=seed)[0])
        assert all(p.op == "drop" and p.where == "drop" and 'bd*4' in p.code for p in _props(0.35, hint="shrink", seed=seed)[0])

        two, m = _props(0.65, seed=seed)
        assert two and len(two) <= affordable(6, 2) == 4
        for p in two:
            assert p.op == "several" and p.where == "several" and B.edit(CODE, p.code)["layers"] == 2 and len(p.holes) == 2
            assert "".join(p.hole[:3]) == p.code and p.holes[-1] == p.hole
            first = "".join(p.holes[0][:3])  # the second window was written with the first fill in place
            assert B.edit(CODE, first)["layers"] == 1 and B.edit(first, p.code)["layers"] == 1
        assert all(B.edit(CODE, p.code)["kind"] == "several" and p.code.count("$:") == 5 for p in _props(0.65, hint="grow", seed=seed)[0])
        shrunk, _ = _props(0.65, hint="shrink", seed=seed)
        assert len(shrunk) == 4 and all(p.code.count("$:") == 3 and "// kick" in p.code and p.note.startswith("drop ") for p in shrunk)

        many, _ = _props(0.95, seed=seed)
        assert many and len(many) <= 4
        assert all(2 <= B.edit(CODE, p.code)["layers"] <= 3 and 3 <= p.code.count("$:") <= 5 and "// kick" in p.code for p in many)
        assert len(many) == affordable(6, len(many[0].note.split(" + "))), "a drop first does not cost the other candidates"
    assert affordable(6, 1) == 6 and affordable(6, 3) == 3 and affordable(2, 4) == 2


def test_later_windows_are_filled_for_all_candidates_in_one_call():
    class Many(Model):
        def infill_many(self, jobs, kind="layer"):
            self.calls.append(("many", len(jobs), kind))
            assert len({prefix for prefix, _ in jobs}) == len(jobs), "every candidate has its own program by now"
            return [f'$: s("rim*{i + 2}").gain(0.{len(self.calls)})' for i in range(len(jobs))]

    for change, windows in ((0.65, 2), (0.95, 3)):
        m = Many()
        props = InfillProposer(m, seed=4).propose(CODE, 6, hint="grow", tags={"key": "C:minor"}, change=change)
        assert props and all(len(p.holes) == windows for p in props)
        many = [c for c in m.calls if c[0] == "many"]
        firsts = [c for c in m.calls if c[0] != "many"]
        # a plan is one call for its first window and one for each window after it, however many candidates it has
        assert len(many) == (windows - 1) * len(firsts) and all(c[1] >= 1 for c in many)
    one_by_one = Model()  # a model without it is asked once per candidate
    props = InfillProposer(one_by_one, seed=4).propose(CODE, 6, hint="grow", tags={"key": "C:minor"}, change=0.65)
    assert props and len(one_by_one.calls) > len(many)


def test_a_model_that_batches_rows_gets_one_call_per_window():
    class Rows(Model):
        batches_rows = True

        def fill_many(self, jobs, kind="layer"):
            self.calls.append(("rows", len(jobs), sum(bool(j["old"]) for j in jobs)))
            return [f'$: s("rim*{len(self.calls)}").gain(0.{i + 1})' for i in range(len(jobs))]

    for change, hint, windows in ((0.65, "vary", 2), (0.65, "grow", 2), (0.95, "grow", 3)):
        m = Rows()
        props = InfillProposer(m, seed=4).propose(CODE, 6, hint=hint, tags={"key": "C:minor"}, change=change)
        assert len(props) == 6, "all six candidates: rows cost no more calls"
        assert [c[0] for c in m.calls] == ["rows"] * windows and all(c[1] == 6 for c in m.calls), m.calls
        assert all(p.op == "several" and len(p.holes) == windows and "".join(p.hole[:3]) == p.code for p in props)
        assert len({p.note for p in props}) == (2 if windows == 2 else 1), "two plans share the calls"
    m = Rows()
    one = InfillProposer(m, seed=4).propose(CODE, 6, hint="vary", tags={}, change=0.4)
    assert m.calls == [("rows", 6, 3)] and len(one) == 6 and {p.op for p in one} == {"vary", "rewrite"}, "one layer: the re-masked half and the rewritten half in one call"
    m = Rows()
    shrunk = InfillProposer(m, seed=4).propose(CODE, 6, hint="shrink", tags={}, change=0.65)
    assert len(m.calls) == 1 and len(shrunk) == 6 and all(p.code.count("$:") == 3 and "// kick" in p.code for p in shrunk), "a drop is no call"


TWINS = CODE + """
// bass
$: n("0 ~ 0 [~ 3]").scale("C1:minor").s("sawtooth").lpf(700).decay(0.2)

// pad
$: n("<[0,2,4] [3,5,7]>").scale("C3:minor").s("supersaw").lpf(1500).room(0.4)

// bass
$: n("0 ~ 0 [~ 3]").scale("C1:minor").s("sawtooth").lpf(700).decay(0.2)
"""


class Copyist(Model):
    """What the 8B editor did in a session at change 1: under a role comment that another layer of
    the program carries too, it writes that layer again; elsewhere something new."""

    def infill(self, prefix, suffix, n, kind="layer"):
        self.calls.append((kind, n))
        role = prefix.rstrip("\n").split("\n")[-1]
        others = [b for b in B.split(prefix + "$: _\n" + suffix) if b.kind == "layer" and b.body.strip() != "$: _"]  # the hole stands out
        twin = next((b.body.strip() for b in others if b.comment and f"// {b.comment}" == role), None)
        return [twin or f'$: s("cp*2").gain(0.{len(self.calls)}{i})' for i in range(n)]


class CopyistRows(Copyist):
    batches_rows = True

    def fill_many(self, jobs, kind="layer"):
        return [self.infill(j["prefix"], j["suffix"], 1, kind)[0] for j in jobs]


def test_a_layer_that_cannot_be_rewritten_does_not_cost_the_step():
    """Seven layers, of which three bass layers and two pads are the same text. A step at change 1
    rewrites three of the seven, so nearly every plan holds a layer whose rewrite comes back as it
    was. The first proposer dropped a candidate for one such window: no candidate at all, step after
    step, and the session stood still (runs/jam-20261220-231802, steps 19 to 33)."""
    assert len(B.bodies(TWINS)) == 7 and len(set(B.bodies(TWINS))) == 4
    for model in (Copyist, CopyistRows):
        for hint in ("vary", "grow"):
            empty = 0
            for seed in range(12):
                props = InfillProposer(model(), seed=seed).propose(TWINS, 6, hint=hint, tags={"key": "C:minor"}, change=1.0)
                empty += not props
                for p in props:
                    took = p.note.split(" + ")  # the windows that changed the program, and no others
                    written = [x for x in took if not x.startswith("drop ")]
                    assert p.code != TWINS and (len(p.holes) or (1 if p.hole else 0)) == len(written)
                    assert "".join(p.hole[:3]) == p.code if p.hole else not written
                    assert p.where == ("several" if len(took) > 1 else "new" if took[0].startswith("add ") else "drop" if took[0].startswith("drop ") else "move")
                    assert len(set(B.bodies(p.code))) >= 4 and Counter(B.bodies(p.code))['$: s("cp*2").gain(0.10)'] <= 1
                    # a step never leaves more copies than it found
                    assert len(B.bodies(p.code)) - len(set(B.bodies(p.code))) <= 3
            # A plan of twins only (one of 35 draws of three layers) still gives nothing.
            assert empty <= 2, (model.__name__, hint, empty)


def test_a_fill_that_copies_another_layer_is_no_fill():
    hole = InfillProposer(Model(), seed=0)._hole(CODE, ("add", "bass"))
    twin = '$: n("0 ~ 0 [~ 3]").scale("C1:minor").s("sawtooth").lpf(700).decay(0.2)'
    assert InfillProposer._splice(hole, twin) is None and InfillProposer._splice(hole, twin.replace(" ~ ", "  ~ ") + "\n\n") is None
    assert InfillProposer._splice(hole, twin.replace("700", "900"))[0].count("$:") == 5
    # the layer right above the hole counts too: the role comment after it is not part of it
    last = '$: n("<[0,2,4] [3,5,7]>").scale("C3:minor").s("supersaw").lpf(1500).room(0.4)'
    assert InfillProposer._splice(hole, last) is None
    # a rewrite may not turn a layer into its neighbour either
    blocks = B.split(CODE)
    bass = next(b.text for b in blocks if b.comment == "bass")
    assert InfillProposer._splice(InfillProposer(Model(), seed=0)._hole(CODE, ("rewrite", bass)), last) is None


def test_without_change_the_first_controller_decides():
    for seed in range(6):
        props, m = _props(None, seed=seed)
        assert props and all(B.edit(CODE, p.code)["layers"] == 1 and p.op in ("vary", "rewrite") for p in props)
        assert all(c[0] != "remask" or 0.25 <= c[2] <= 0.6 for c in m.calls) and not any(c[0] == "number" for c in m.calls)


def test_focus_stays_on_the_layer_edited_last_or_moves_to_the_oldest():
    model = Model()
    p = InfillProposer(model, seed=1)
    first, _ = _props(0.35, focus=1.0, proposer=p)
    assert all(x.where == "move" for x in first), "nothing was edited yet"
    kept = first[0]
    p.feedback(CODE, kept)
    wrote = B.edit(CODE, kept.code)["added"]
    for _ in range(5):  # focus 1: every step works on the layer the last kept edit wrote
        nxt, _ = _props(0.35, focus=1.0, proposer=p, code=kept.code)
        assert nxt and all(x.where == "stay" and set(B.edit(kept.code, x.code)["removed"]) == set(wrote) for x in nxt)
    assert any(x.hole[3] in ("string", "chain") for x in nxt), "staying goes deeper: a string or the chain of that layer"
    for _ in range(5):  # focus 0: never there, and first the layers that were never edited
        nxt, _ = _props(0.35, focus=0.0, proposer=p, code=kept.code)
        assert nxt and all(x.where == "move" and not set(B.edit(kept.code, x.code)["removed"]) & set(wrote) for x in nxt)
    # A second kept edit elsewhere: the oldest layers are now the two never touched.
    second = nxt[0]
    p.feedback(kept.code, second)
    touched = set(wrote) | set(B.edit(kept.code, second.code)["added"])
    for _ in range(5):
        nxt, _ = _props(0.35, focus=0.0, proposer=p, code=second.code)
        assert all(not set(B.edit(second.code, x.code)["removed"]) & touched for x in nxt)
    # Two steps with nothing kept: the place gives nothing, so even full focus moves on.
    p.feedback(second.code, None)
    p.feedback(second.code, None)
    assert all(x.where == "move" for x in _props(0.35, focus=1.0, proposer=p, code=second.code)[0])
    # Without a policy the layer is drawn at random and the log still says where it landed.
    q = InfillProposer(Model(), seed=3)
    q.feedback(CODE, kept)
    assert {x.where for s in range(12) for x in _props(0.35, focus=None, proposer=q, code=kept.code)[0]} == {"stay", "move"}


def _rendered(code, emb, rms=-14.0):
    sym = symbolic([{"b": i / 8, "e": i / 8 + 0.1, "s": "bd"} for i in range(32)], 0.5, 4)
    audio = {"rms_db": rms, "crest_db": 12.0, "sub": 0.2, "bass": 0.2, "mid": 0.3, "high": 0.2, "air": 0.1, "dc": 0.0, "clip_frac": 0.0,
             "silence_frac": 0.0, "centroid_hz": 800.0}
    return R.Rendered(code, True, cps=0.5, cycles=4, sym=sym, n_layers=code.count("$:"), audio=audio, emb=np.array(emb, dtype=np.float32))


def _at_distance(d):
    """A unit vector at cosine distance d from (1, 0)."""
    return [1 - d, float(np.sqrt(1 - (1 - d) ** 2))]


def test_the_reward_follows_change():
    prev = _rendered(CODE, [1.0, 0.0])
    new = CODE.replace(".lpf(700)", ".lpf(900)")
    step = lambda d, change, rms=-14.0: R.score(_rendered(new, _at_distance(d), rms), prev, change=change)
    floor = R.step_bands(0.5)["floor"]
    assert 0.001 < floor < 0.02
    # Under the floor a step is no step, whatever was asked; the first reward gave it full marks.
    for change in (None, 0.1, 0.5, 1.0):
        s = step(floor / 2, change)
        assert s.ok and not s.audible and s.terms["transition"] < 0.7 and s.as_dict()["audible"] is False
        assert step(floor * 1.5, change).audible
    # A step of the size that was asked for scores best.
    small, one, large = (R.step_bands(c)["distance"] for c in (0.1, 0.5, 1.0))
    mid = float(np.sqrt(one[0] * one[1]))  # inside the band of one layer
    below = float(np.sqrt(floor * one[0]))  # audible, and smaller than a step of one layer
    assert step(mid, 0.5).terms["transition"] == 1.0
    assert step(floor * 1.2, 0.5).terms["transition"] < step(below, 0.5).terms["transition"] < step(one[0], 0.5).terms["transition"] == 1.0
    assert small[0] < below < small[1] and step(below, 0.1).terms["transition"] == 1.0, "a small step is right when a small one was asked"
    far = large[1] * 0.9
    assert step(far, 1.0).terms["transition"] == 1.0 > step(far, 0.5).terms["transition"] > step(far, 0.1).terms["transition"]
    assert step(mid, 1.0, rms=-9.5).terms["transition"] > step(mid, 0.1, rms=-9.5).terms["transition"], "a large step may jump further in level"
    # The bands widen with change and never cross.
    last = (0.0, 0.0)
    for c in np.linspace(0, 1, 11):
        b, bl = R.step_bands(float(c)), R.step_bands(float(c), learned=True)
        assert b["floor"] < b["distance"][0] < b["distance"][1] and bl["floor"] < bl["distance"][0] < bl["distance"][1]
        assert b["distance"][0] >= last[0] and b["distance"][1] >= last[1] and b["edit_ratio"][0] < b["edit_ratio"][1]
        last = b["distance"][:2]
    assert R.step_bands(None)["distance"] == tuple(R.BANDS["edit_distance"]) and R.step_bands(None, True)["distance"] == tuple(R.BANDS["edit_distance_learned"])
    # novelty: the playing version is remembered, and a small step away from it is no return to it
    near = lambda change: R.score(_rendered(new, _at_distance(small[0] * 1.1)), prev, history=[prev.emb], change=change).terms["novelty"]
    assert near(0.1) == 1.0 > near(None) > 0.0 and R.score(_rendered(new, [1.0, 0.0]), prev, history=[prev.emb], change=0.1).terms["novelty"] == 0.0
    # discipline: a rewrite of most lines is a patch only when a large step was asked
    big = "\n".join(f"$: s(\"x{i}\")" for i in range(8)) + "\n"
    ratio = lambda change: R.score(_rendered(big, _at_distance(0.1)), _rendered(big.replace("x", "y", 6), [1.0, 0.0]), change=change).terms["discipline"]
    assert ratio(1.0) == 1.0 > ratio(0.1)


def test_distance_travelled(tmp_path):
    a = CODE
    b = a.replace(".lpf(700)", ".lpf(900)")
    c = b.replace(".decay(0.2)", ".decay(0.1)")
    d = c.replace("hh*8", "hh*16")
    e = d + '\n// clap\n$: s("~ cp")\n'
    states = [T.State(x) for x in (a, b, c, d, e)]
    embs = [np.array(_at_distance(x)) for x in (0.0, 0.001, 0.02, 0.05, 0.2)]
    r = T.travel(states, embs, floor=0.002)
    assert r["steps"] == 4 and [s["kind"] for s in r["per_step"]] == ["rewrite", "rewrite", "rewrite", "add"]
    assert [s["where"] for s in r["per_step"]] == [None, "stay", "move", "move"] and r["stay"] == 1 and r["move"] == 2
    assert r["opening_layers"] == 4 and r["opening_layers_untouched"] == 2 and r["under_floor"] == 0.25
    assert abs(r["opening_to_end"] - 0.2) < 1e-4 and r["per_step"][0]["distance"] < 0.002 < r["per_step"][1]["distance"]
    assert T.travel(states)["step_distance"]["median"] is None and T.travel(states)["opening_layers_untouched"] == 2  # the code alone
    # both loops' logs give the same versions
    run = tmp_path / "diffusion"
    run.mkdir()
    rows = [{"prev_code": a, "code": b, "accepted": True, "note": "n1", "candidates": []}, {"prev_code": b, "code": b, "accepted": False, "candidates": []},
            {"prev_code": b, "code": c, "accepted": True, "note": "n2", "controls": {"change": 0.5}, "candidates": []}]
    (run / "steps.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows))
    got = T.read_run(run)
    assert [s.code for s in got] == [a, b, c] and got[2].change == 0.5
    astra = tmp_path / "batch" / "01-techno"
    astra.mkdir(parents=True)
    rows = [{"step": 0, "code": a, "accepted": True}, {"step": 1, "prev_code": a, "code": b, "accepted": True, "direction": {"change": 0.35},
                                                       "candidates": [{"chosen": True, "astra": {"vs_now": "better"}}]}]
    (astra / "steps.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows))
    got = T.read_run(astra)
    assert [s.code for s in got] == [a, b] and got[1].said == "better" and got[1].change == 0.35
    assert T.find_runs(tmp_path / "batch") == [astra] and T.find_runs(run) == [run]
    far = T.between({"techno-1": embs[0], "techno-2": embs[2], "house-1": embs[4]}, group=lambda n: n.rsplit("-", 1)[0])
    assert far["pairs"] == 3 and far["same_group_pairs"] == 1 and abs(far["same_group_median"] - 0.02) < 1e-4


def _clicks(at, sr=22050, seconds=4.0, f=80.0, level=0.8):
    """Short tone bursts at the given times: a drum pattern without the drums."""
    x = np.zeros(int(sr * seconds), dtype=np.float32)
    burst = (level * np.sin(2 * np.pi * f * np.arange(int(0.08 * sr)) / sr) * np.hanning(int(0.08 * sr))).astype(np.float32)
    for t in at:
        i = int(t * sr)
        x[i : i + len(burst)] += burst[: len(x) - i]
    return np.stack([x, x], axis=1)


def test_the_loudness_map_hears_when_as_well_as_what():
    sr = 22050
    four = _clicks([0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5])
    tresillo = _clicks([0, 0.375, 0.75, 1, 1.375, 1.75, 2, 2.375, 2.75, 3, 3.375, 3.75])
    p = A.profile(four, sr, 64)
    assert p.shape == (48, 64) and p.max() == 0.0 and p.min() == -40.0
    assert A.distance(p, A.profile(four, sr, 64)) == 0.0 and A.distance(p, A.profile(four * 0.2, sr, 64)) < 1e-6
    moved = A.distance(p, A.profile(tresillo, sr, 64))
    assert moved > 0.01, "the same sound at other moments is a different clip"
    hat = _clicks([0.25, 0.75, 1.25, 1.75, 2.25, 2.75, 3.25, 3.75], f=6000.0, level=0.2)
    quiet_hat = _clicks([0.25, 0.75, 1.25, 1.75, 2.25, 2.75, 3.25, 3.75], f=6000.0, level=0.02)
    assert A.distance(p, A.profile(four + hat, sr, 64)) > A.distance(p, A.profile(four + quiet_hat, sr, 64)) > 0.0, "a quiet part still counts"
    buried = _clicks([0.25, 0.75], f=6000.0, level=0.0005)  # 64 dB under the kick: cut off with the floor
    assert A.distance(p, A.profile(four + buried, sr, 64)) < 1e-3
    tiny = A.distance(p, A.profile(four + 0.03 * hat, sr, 64, floor_db=40.0))
    assert tiny < moved
    lower = _clicks([0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5], f=120.0)
    assert A.distance(p, A.profile(lower, sr, 64)) > 0.005, "another pitch"
    try:
        A.distance(p, A.profile(four, sr, 32))
        assert False, "maps of different spans must not be compared"
    except ValueError:
        pass
    v = np.array([1.0, 0.0])
    assert abs(A.distance(v, np.array(_at_distance(0.25))) - 0.25) < 1e-6  # embedding vectors: cosine distance


def test_a_session_takes_its_controls_live():
    from evercycle.loop import Config, Session

    class Engine:
        live = {}

        def controls(self):
            return dict(self.live)

    class Editor:
        temperature = 0.7

    s = Session.__new__(Session)  # the controls need no engine render: only the configuration and /live/state
    s.engine, s.cfg, s.style = Engine(), Config(change=0.3, live=True), "techno"
    assert s.controls() == {"change": 0.3, "focus": None, "energy": None, "style": "techno", "temperature": None, "updates": None}
    s.engine.live = {"change": 0.9, "focus": 2, "energy": 0.25, "style": " acid trance ", "temperature": 1.0, "updates": 3, "instruction": "for the Astra loop only", "volume": True}
    assert s.controls() == {"change": 0.9, "focus": 1.0, "energy": 0.25, "style": "acid trance", "temperature": 1.0, "updates": 1.0}
    s.cfg = Config(change=0.3, live=False)
    assert s.controls()["change"] == 0.3, "a session that is not live keeps its own settings"
    s.cfg, s.engine.controls = Config(live=True), lambda: (_ for _ in ()).throw(OSError("engine away"))
    assert s.controls()["change"] is None, "the music does not stop for a control that cannot be read"



def _session(aligns, cfg, start=0.9):
    """A session whose candidates are given, not written and rendered: at every step one candidate
    for each number of `aligns`, with that much added to the style score of what plays. Each can be
    heard as a step, and nothing else about it differs from what plays."""
    from concurrent.futures import ThreadPoolExecutor

    from evercycle.loop import Session
    from evercycle.propose import Proposal

    table, turn = {}, np.arccos(0.9)  # consecutive states are 0.1 apart

    def state(code, k, align):
        table[code] = _rendered(code, [np.cos(k * turn), np.sin(k * turn)])
        table[code].critics, table[code].observed = {"align": align}, {"aesthetics": {"CE": 5.0 + align}}
        return table[code]

    class Editor:
        made = 0

        def propose(self, code, n, **_):
            out = []
            for add in aligns:
                Editor.made += 1
                new = CODE.replace(".lpf(700)", f".lpf({700 + Editor.made})")
                state(new, s.step_no + 1, table[code].critics["align"] + add)
                out.append(Proposal(new, "vary", f"{add:+g}"))
            return out

    s = Session.__new__(Session)
    s.engine, s.proposer, s.cfg, s.rng, s.pool = None, Editor(), cfg, random.Random(cfg.seed), ThreadPoolExecutor(2)
    s.style = s.prompt = s.key = s.log = None
    s.step_no, s.credit, s.history = 0, 0.0, []
    s._measure = lambda code, audio=True: table[code]
    s.current = s.opening = state(CODE, 0, start)
    s._remember(s.current)
    return s


def test_a_candidate_that_passes_is_not_lost_to_the_draw():
    """Of three candidates one is not worse than staying put (a quarter of its style term is
    within `min_gain`). The first loop drew one of the three by reward and tested only that one,
    so about half of such steps ended with no change."""
    from evercycle.loop import Config

    for seed in range(20):
        s = _session([-0.305, -0.064, -0.106], Config(seed=seed), start=0.713)
        rec = s.step()
        assert rec["accepted"] and rec["note"] == "-0.064" and rec["gate"] == {"passing": 1, "best_gain": -0.016, "floor": -0.02, "forced": False}
        assert s.credit == 0.0 and rec["controls"]["updates"] == 0.25


def test_updates_sets_how_often_a_step_ends_in_a_change():
    """Every candidate is a little worse than what plays, so a step changes the program only when
    a change is owed: `updates` is the least share of steps that do."""
    from evercycle.loop import Config

    worse = [-0.02, -0.03]  # of the style term; a quarter of it is the gain, and the line here is 0
    kept = lambda n=20, **cfg: [s.step()["accepted"] for s in [_session(worse, Config(**{"min_gain": 0.0, **cfg}))] for _ in range(n)]
    assert kept()[:8] == [False, False, False, True] * 2, "without the control: after three steps with no change, as before"
    assert kept(updates=0.25) == kept()
    assert all(kept(updates=1.0)) and not any(kept(updates=0.0))
    assert kept(updates=0.5)[:6] == [False, True] * 3
    assert [sum(kept(updates=u)) for u in (0.1, 0.3, 0.7, 0.9)] == [2, 6, 14, 18]
    # A kept step that was owed says so, and how far under what plays it is.
    rec = _session(worse, Config(updates=1.0, min_gain=0.0)).step()
    assert rec["accepted"] and rec["note"] in ("-0.02", "-0.03") and rec["gate"] == {"passing": 0, "best_gain": -0.005, "floor": 0.0, "forced": True}
    assert _session(worse, Config(updates=0.0, min_gain=0.0)).step()["gate"] == {"passing": 0, "best_gain": -0.005, "floor": 0.0, "forced": False}
    # A candidate that passes is kept whatever the control says, and it is the one kept when a change is owed.
    assert all(kept(updates=0.0, min_gain=-0.05))
    for seed in range(10):
        assert _session([-0.3, 0.0], Config(updates=1.0, seed=seed)).step()["note"] == "+0"
    # With enjoyment a set stands still, unless the control asks for changes: then the most enjoyed is kept.
    assert not any(kept(6, select="enjoyment")) and kept(6, select="enjoyment", updates=0.5) == [False, True] * 3
    assert _session(worse, Config(select="enjoyment", updates=1.0)).step()["note"] == "-0.02"
