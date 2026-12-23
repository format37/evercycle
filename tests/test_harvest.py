"""The harvest of the local model's own edits, without a server and without the engine."""

import json
import random

from evercycle import harvest as H
from evercycle.stream import read_log

from test_evolve import OPENING, FakeEngine


class Engine(FakeEngine):
    """A layer whose text holds `mute` has no event; the digest is the tones of the program."""

    def events(self, code, cycles=4, start=0):
        ev = super().events(code, cycles, start)
        if ev["ok"]:
            layers = [t for t in code.split("$:")[1:]]
            ev["haps"] = [h for h in ev["haps"] if any("mute" not in t for t in layers)]
            ev["digest"] = "".join(sorted(t.split(".tone(")[1].split(")")[0] for t in layers if ".tone(" in t))
        return ev


class Untuned:
    spec, free, halted, strength = "llamacpp", True, False, None

    def __init__(self, codes):
        self.asked, self.codes = [], list(codes)

    def ask(self, kind, content, schema, instructions=None, prefix=None, strength=None):
        assert strength is None, "there is no adapter to switch off"
        self.asked.append((kind, content[0]["text"]))
        usage = {"usd": 0.0, "seconds": 1.0}
        if kind == "program":
            return {"answer": {"note": "three tones", "key": "C:minor", "code": OPENING}, "usage": usage}
        return {"answer": {"edits": [{"note": f"bass {len(self.asked)}", "changes": [{"layer": 3, "code": self.codes.pop(0)}]}]}, "usage": usage}


def test_stream_refuses_an_edit_that_nobody_hears_only_when_asked(tmp_path):
    from evercycle.evolve import Direction
    from evercycle.stream import Stream

    for audible in (False, True):
        w = Untuned(['// bass\n$: note("c2").tone(400).mute()', '// bass\n$: note("c2").tone(400)'])
        s = Stream(Engine(), w, tmp_path / str(audible), Direction(style="techno", updates=1.0), say=lambda line: None, sleep=lambda x: None, audible=audible)
        s.again = True
        s.run(OPENING, steps=1)
        assert ("mute" in s.code) is not audible and len([k for k, _ in w.asked if k == "edits"]) == 1 + audible


def brief(steps):
    return {"id": "s00-techno", "style": "techno", "seed": 1, "directions": H.plan("techno", "dark", ["more bass", "less hats"], steps, random.Random(3))}


def test_an_edit_that_does_nothing_goes_back_and_the_request_is_logged_without_cards(tmp_path):
    bass = '// bass\n$: note("c2").tone(%s)%s'
    w = Untuned([bass % (400, ".mute()"), bass % (330, ".lpsync(4)"), bass % (400, ""), bass % (500, ".nope()"), (bass % (500, "")).removeprefix("// bass\n")])
    b = brief(2)
    got = H.Harvest(Engine(), w, tmp_path / b["id"], b, Engine().sounds(), cards=0).play()
    recs = [r for r in read_log(tmp_path / b["id"]) if r["step"]]
    assert got == 2 and [k for k, _ in w.asked] == ["program"] + ["edits"] * 5, "refused edits come back as edits, never as a repair"
    assert [t["failed"][:1] for t in recs[0]["tries"]] == [["layer 3 plays nothing"], ["it changes nothing: every event is as it was"], []]
    assert "nope is not a function" in recs[1]["tries"][0]["failed"][0] and recs[1]["accepted"]
    assert "// bass\n$: note(\"c2\").tone(500)" in recs[1]["code"], "a rewritten layer keeps its name"
    assert "documentation" not in recs[0]["request"] and "The program that plays now" in recs[0]["request"]
    assert (tmp_path / b["id"] / "final.js").exists() and len(H.edits(tmp_path)) == 2


def test_the_plan_changes_the_controls_and_gives_an_instruction_now_and_then():
    ds = H.plan("techno", None, ["a", "b", "c", "d"], 36, random.Random(1))
    asked = [d["instruction"] for d in ds]
    assert len(ds) == 36 and sum(a is not None for a in asked) == 9 and asked[5] == asked[7] and asked[8] is None and len({d["change"] for d in ds}) > 1


def test_moves_are_told_apart():
    a, b, c = '$: s("bd*4").gain(1)', '$: note("c2 c3").s("sawtooth").lpf(400)', '$: s("hh*8").pan(0.3)'
    prog = lambda *layers: "setcpm(30)\n\n" + "\n\n".join(layers) + "\n"
    seen = {H.move(prog(a, b), prog(*x)): None for x in ((a, b + "\n  .room(1)"), (a, b.replace("c3", "eb3")), (a, b.replace(".lpf(400)", "")), (a, b, c), (a,), (a + ".room(1)", b + ".room(1)"))}
    assert list(seen) == ["append", "rewrite", "shorten", "add", "remove", "several"]
    assert H.move(prog(a, b), prog(a, b).replace("setcpm(30)", "setcpm(35)")) == "header"


def test_only_edits_that_are_heard_may_become_rows(tmp_path):
    run = tmp_path / "s00"
    run.mkdir()
    rec = lambda n, tone: {"step": n, "accepted": True, "prev_code": OPENING, "code": OPENING.replace("330", str(tone)), "tries": [{"failed": []}], "seconds": 1}
    (run / "steps.jsonl").write_text("".join(json.dumps(r) + "\n" for r in ({"step": 0, "accepted": True, "code": OPENING}, rec(1, 331), rec(2, 900), rec(3, 901))))
    (tmp_path / "moved.jsonl").write_text("".join(json.dumps({"session": "s00", "step": n, "distance": d}) + "\n" for n, d in ((1, 0.001), (2, 0.2), (3, None))))
    assert [e["step"] for e in H.good(tmp_path)] == [2] and "1 did not render, 1 under the floor" in H.report(tmp_path)


def test_a_layer_without_a_name_or_with_several_parts_makes_no_row():
    odd = H.shapeless('setcpm(30)\n\n$: s("bd")\n\n// all\n$: stack(s("bd"), s("hh"))\n\n// one\n$: stack("c2", "g2").note()\n\n// lead\n$: "c4".note()\n', range(1, 9))
    assert [o.split(" ", 2)[1] for o in odd] == ["1", "2", "4"] and "has no name" in odd[0] and "several parts" in odd[1] and "one plain chain" in odd[2]
    assert H.shapeless('setcpm(30)\n\n$: s("bd")\n', [2]) == [], "only the layers that were touched"


def test_an_opening_is_mended_before_the_session_starts(tmp_path):
    class Opener(Untuned):
        def ask(self, kind, content, schema, **kw):
            if kind == "program":
                self.asked.append((kind, content[0]["text"]))
                return {"answer": {"note": "x", "key": "C:minor", "code": OPENING.replace("// bass\n", "")}, "usage": {"usd": 0.0, "seconds": 1.0}}
            if kind == "repair":
                self.asked.append((kind, content[0]["text"]))
                return {"answer": {"code": OPENING}, "usage": {"usd": 0.0, "seconds": 1.0}}
            return super().ask(kind, content, schema, **kw)

    w, b = Opener(['// bass\n$: note("c2").tone(500)']), brief(1)
    assert H.Harvest(Engine(), w, tmp_path / b["id"], b, Engine().sounds(), cards=0).play() == 1
    assert [k for k, _ in w.asked] == ["program", "repair", "edits"] and "has no name" in w.asked[1][1]


def test_a_repaired_program_with_a_silent_layer_is_refused_and_the_check_is_the_default(tmp_path):
    from evercycle.evolve import Direction
    from evercycle.stream import Stream

    class Mender(Untuned):
        def ask(self, kind, content, schema, **kw):
            if kind != "repair":
                return super().ask(kind, content, schema, **kw)
            self.asked.append((kind, content[0]["text"]))
            mute = ".mute()" if len([k for k, _ in self.asked if k == "repair"]) == 1 else ""
            return {"answer": {"code": OPENING.replace("tone(330)", "tone(700)" + mute)}, "usage": {"usd": 0.0, "seconds": 1.0}}

    w = Mender(['// bass\n$: note("c2").tone(400).nope()'])
    s = Stream(Engine(), w, tmp_path / "run", Direction(style="techno", updates=1.0), say=lambda line: None, sleep=lambda x: None)
    s.run(OPENING, steps=1)
    assert [k for k, _ in w.asked] == ["edits", "repair", "repair"] and "layer 3 plays nothing" in w.asked[2][1]
    assert "tone(700)" in s.code and "mute" not in s.code
