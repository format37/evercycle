import json

import pytest

from evercycle import calls as C
from evercycle import stream as S
from evercycle.evolve import Direction

from test_evolve import OPENING, FakeEngine

LAYER = """// sub bass
$: note("d1 ~ (3,8) a0")   // the root
  .s('sine').off(1/8, x => x.add(note(7)).gain(0.4))
  .lpf(sine.range(200,
    400).slow(8));"""


def test_a_layer_splits_into_its_calls_and_back():
    got = C.split(LAYER)
    assert got["name"] == "sub bass" and [c["fn"] for c in got["calls"]] == ["note", "s", "off", "lpf"]
    assert got["calls"][0]["args"] == '"d1 ~ (3,8) a0"' and got["calls"][2]["args"] == "1/8, x => x.add(note(7)).gain(0.4)"
    text = C.join(got["name"], got["calls"])
    assert text.startswith('// sub bass\n$: note("d1 ~ (3,8) a0").s(') and C.split(text) == got, "joined and split again it is the same"
    assert C.split('$: s("bd")') == {"name": "", "calls": [{"fn": "s", "args": '"bd"'}]}


@pytest.mark.parametrize("odd", ['$: "c3 e3".note()', "$: brass.lpf(300)", 'c$: s("bd")', '_$: s("bd")', '// one\n// two\n$: s("bd")', '$: s("bd").gain(1', '$: s("bd").gain'])
def test_what_is_not_one_plain_chain_does_not_split(odd):
    assert C.split(odd) is None


def test_brackets_around_all_arguments_are_taken_off_and_no_others():
    assert [C.unwrapped(a) for a in ('("bd*4")', "((800))", "(1+2)*3", "(x) => x.fast(2)", '"(3,8)"', "")] == ['"bd*4"', "800", "(1+2)*3", "(x) => x.fast(2)", '"(3,8)"', ""]
    with pytest.raises(ValueError, match="name of a function"):
        C.join("x", [{"fn": "gain(1).lpf", "args": "3"}])


def test_an_edit_goes_from_code_to_calls_and_back_and_the_header_keeps_its_shared_values():
    changes = [{"layer": 2, "code": '// hats\n$: s("hh*8").gain(0.3)'}, {"layer": 3, "code": ""}]
    calls = C.to_calls(changes)
    assert calls[1] == {"layer": 3, "name": "", "calls": []} and C.to_changes(calls, "setcpm(30)") == changes
    assert C.to_calls([{"layer": 0, "code": "setcpm(35)"}]) is None
    tempo = C.to_changes([{"layer": 0, "name": "", "calls": [{"fn": "setcpm", "args": "140/4"}]}], 'setcpm(30)\nconst p = "<0 3>"')
    assert tempo == [{"layer": 0, "code": 'setcpm(140/4)\nconst p = "<0 3>"'}]


class Lister:
    """Writes its first edit in calls with too many of them, the second try (the untuned model's) in code."""

    spec, free, halted, strength = "llamacpp", True, False, 1.0

    def __init__(self):
        self.asked = []

    def ask(self, kind, content, schema, instructions=None, prefix=None, strength=None):
        self.prefixes = getattr(self, "prefixes", []) + [prefix]
        self.asked.append((strength, content[0]["text"], schema))
        if strength is None:
            many = 11 if len(self.asked) == 1 else 1
            changes = [{"layer": 3, "name": "bass", "calls": [{"fn": "note", "args": '("c2")'}] + [{"fn": "tone", "args": "440"}] * many}]
        else:
            changes = [{"layer": 3, "code": '// bass\n$: note("c2").tone(550)'}]
        return {"answer": {"edits": [{"note": "bass", "changes": changes}]}, "usage": {"usd": 0.0, "seconds": 1.0}}


def test_stream_reads_edits_in_calls_and_asks_the_untuned_model_for_code(tmp_path):
    engine, w = FakeEngine(), Lister()
    s = S.Stream(engine, w, tmp_path / "run", Direction(style="techno", complexity=10, updates=1.0), say=lambda line: None, sleep=lambda x: None, form="calls")
    s.run(OPENING, steps=2)
    recs = S.read_log(tmp_path / "run")
    cap = w.asked[0][2]["properties"]["edits"]["items"]["properties"]["changes"]["items"]["properties"]["calls"]
    assert cap["maxItems"] == 10 and "lpf" in cap["items"]["properties"]["fn"]["enum"]
    assert S.CALLS_FORM in w.asked[0][1] and S.CODE_FORM in w.asked[1][1] and [x for x, _, _ in w.asked] == [None, 0.0, None]
    assert recs[1]["accepted"] and "tone(550)" in recs[1]["code"] and "12 calls" in recs[1]["tries"][0]["failed"][0]
    assert recs[2]["accepted"] and '$: note("c2").tone(440)' in recs[2]["code"], "the brackets around args are gone"
    assert recs[2]["tries"][0]["calls"][0]["name"] == "bass" and S.CALLS_FORM in recs[2]["request"]


def test_the_guide_can_be_left_out_for_the_writer_and_never_for_the_untuned_model(tmp_path):
    for shows in ("none", "sounds", "full"):
        w = Lister()
        s = S.Stream(FakeEngine(), w, tmp_path / shows, Direction(style="techno", complexity=10, updates=1.0), say=lambda line: None, sleep=lambda x: None, form="calls", shows=shows)
        s.run(OPENING, steps=1)
        first, second = w.prefixes
        assert second.startswith("You write Strudel") and "SOUNDS" in second
        assert first is None if shows == "none" else first.startswith("SOUNDS") if shows == "sounds" else first == second
