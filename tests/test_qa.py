"""Rows for the fine-tune without the engine or the paid API: the call of an example, the edit it becomes, the split."""

import json

from evercycle import evolve as V
from evercycle import probe as P
from evercycle import qa as Q

from test_evolve import OPENING, FakeEngine
from test_probe import library


def test_the_call_of_an_example_is_cut_out_whole():
    assert Q.call_of('s("bd(3,8) sd").jux(rev)', ["jux"]) == ".jux(rev)", "brackets of mini-notation are not brackets of the code"
    assert Q.call_of('s("bd sd").lpf("<4000 (1000) 500>").gain(1)', ["cutoff", "lpf"]) == '.lpf("<4000 (1000) 500>")'
    assert Q.call_of('"c3 eb3".off(1/8, x=>x.add(7)).note()', ["off"]) == ".off(1/8, x=>x.add(7))"
    assert Q.call_of('stack(s("bd"), s("hh*4"))', ["stack"]) is None, "not called on a pattern"
    assert Q.call_of('s("bd").every(2,\n  rev)', ["every"]) is None, "a call over two lines is left alone"


def test_a_layer_is_called_by_its_comment():
    assert Q.label('// bass — low rolling pressure\n$: note("c")') == "bass"
    assert Q.label('// Hats (offbeat)\n$: s("hh")') == "hats"
    assert Q.label('$: s("hh")') == "layer"


class Engine(FakeEngine):
    """The digest is the code itself: an edit that changes the text changes what plays."""

    def events(self, code, cycles=4, start=0):
        return {**super().events(code, cycles, start), "digest": str(hash(code))}


def test_an_edit_adds_the_call_to_a_layer_that_does_not_have_it(tmp_path, monkeypatch):
    lib = library(tmp_path)
    monkeypatch.setattr(Q, "cards", lambda: lib)
    engine = Engine()
    base = [{"code": V.tidy(OPENING), "digest": engine.events(V.tidy(OPENING))["digest"], "style": "techno"}]
    examples = [{"function": "lpf", "source": "card", "n": 0, "code": lib["lpf"].examples[0], **P.judged(engine, lib["lpf"].examples[0])}]
    import random
    (a, b), = [Q.edits(engine, examples, base * 2, random.Random(0), say=lambda *_: None)]
    assert a["call"] == '.lpf("<4000 200>")' and a["layer_code"].endswith('\n  .lpf("<4000 200>")')
    assert V.apply(a["base"], [{"layer": a["layer"], "code": a["layer_code"]}]) == a["code"]
    assert a["part"] in ("kick", "hats", "bass")


def test_rows_hold_out_a_wording_and_move_a_question_that_names_the_function(tmp_path, monkeypatch):
    lib = library(tmp_path)
    monkeypatch.setattr(Q, "cards", lambda: lib)
    engine = Engine()
    examples = [{"function": "lpf", "source": "card", "n": i, "code": c, **P.judged(engine, c)} for i, c in enumerate(lib["lpf"].examples)]
    base = V.tidy(OPENING)
    layer = V.parts(base)[1][2] + '\n  .lpf("<4000 200>")'
    edit = {"function": "lpf", "call": '.lpf("<4000 200>")', "base": base, "style": "techno", "layer": 3, "part": "bass", "layer_code": layer,
            "code": V.apply(base, [{"layer": 3, "code": layer}]), "n": 0}
    asked = [{"function": "lpf", "model": "m", "effect": ["How do I make it darker?", "How do I use the cutoff?", "Remove the highs?", "Muffle the sound?"],
              "named": ["What does `lpf` do?"]}]
    ordered = [{"function": "lpf", "model": "m", "instructions": ["darken the {part} slowly", "use lpf on the {part}"], "note": "{part}: darker"}]
    out = Q.rows(examples, [edit], asked, ordered, {"lpf": {"gdesc": 0.0}})
    by = lambda kind, split: [r for r in out if r["kind"] == kind and r["split"] == split]
    assert [r["question"] for r in by("effect", "val")] == ["Muffle the sound?"], "the last wording that names nothing"
    assert [r["question"] for r in by("effect", "train")] == ["How do I make it darker?", "Remove the highs?"]
    assert [r["question"] for r in by("named", "train")] == ["What does `lpf` do?", "How do I use the cutoff?"], "a synonym names it too"
    assert {r["answer_code"] for r in out if r["kind"] != "edit"} == set(lib["lpf"].examples), "the answers go round the examples"
    assert all(r["answer"].startswith("`lpf` (also `cutoff`, `ctf`, `lp`): Applies the cutoff") and "Parameters:" in r["answer"] for r in by("named", "train"))
    (e,) = by("edit", "train")
    assert 'above everything else: "darken the bass slowly"' in e["question"] and "[3]" in e["question"], "the request is the one `stream` makes"
    answer = json.loads(e["answer"])["edits"][0]
    assert answer["note"] == "bass: darker" and V.apply(base, answer["changes"]) == edit["code"]
    assert all(r["probe_gdesc"] == 0.0 and r["tokens"] > 0 for r in out)
    assert Q.messages(e)["messages"][1] == {"role": "assistant", "content": e["answer"]}


class Writer:
    model, effort, halted = "m", "low", None

    def __init__(self):
        self.asked = []

    def expect_call(self, kind, input_tokens, typical_output=0):
        return 0.001

    def _input_tokens(self, audio_s, schema, task, instructions):
        return len(task) / 4

    def ask(self, kind, content, schema, instructions=None):
        self.asked.append(content[0]["text"])
        if "broken" in content[0]["text"]:
            raise Q.J.JudgeError("refused")
        return {"answer": {"instructions": ["open the {part}"], "note": "{part}: open"}, "usage": {"usd": 0.001}}


def test_asking_writes_as_it_goes_and_asks_nothing_twice(tmp_path):
    out, w, said = tmp_path / "orders.jsonl", Writer(), []
    todo = [("lpf", "card of lpf"), ("jux", "broken card"), ("off", "card of off")]
    Q.ask_all(w, "qa-orders", todo, Q.ORDERS, Q.ORDERS_SCHEMA, out, dry=True, say=said.append)
    assert not out.exists() and "3 calls" in said[0], "a dry run asks nothing"
    Q.ask_all(w, "qa-orders", todo, Q.ORDERS, Q.ORDERS_SCHEMA, out, workers=2, say=said.append)
    assert sorted(r["function"] for r in Q.read(out)) == ["lpf", "off"] and Q.read(out)[0]["model"] == "m"
    Q.ask_all(w, "qa-orders", todo, Q.ORDERS, Q.ORDERS_SCHEMA, out, say=said.append)
    assert len(w.asked) == 4, "the one that failed is asked again, the others are not"
