"""The rows of the second dataset, from a harvest written by hand."""

import json
import random

from evercycle import calls as C
from evercycle import qa2 as Q
from evercycle.evolve import Direction, apply, parts
from evercycle.stream import CALLS_FORM

from test_evolve import FakeEngine

HEAD, KICK, BASS, HATS = "setcpm(30)", '// kick\n$: s("bd*4").gain(1)', '// bass\n$: note("c2 c3").s("sawtooth").lpf(400)', '// hats\n$: s("hh*8").pan(0.3)'


def prog(*layers):
    return "\n\n".join((HEAD,) + layers) + "\n"


def session(folder, name, edits):
    """A logged session of edits (note, changes, what was refused before it) and their distances."""
    run = folder / name
    run.mkdir(parents=True)
    code, recs, moved = prog(KICK, BASS), [{"step": 0, "accepted": True, "note": "opening", "code": prog(KICK, BASS), "key": "C:minor"}], []
    for n, (note, changes, refused) in enumerate(edits, 1):
        new = apply(code, changes)
        tries = [{"kind": "edit", "note": note, "changes": changes, "failed": refused}] if refused else []
        tries.append({"kind": "edit", "note": note, "changes": changes, "failed": [], **({"again": f"\n\nnot played: {refused[0]}"} if refused else {})})
        recs.append({"step": n, "accepted": True, "note": note, "prev_code": code, "code": new, "tries": tries, "failed": [],
                     "direction": Direction(style="techno", complexity=10).__dict__})
        moved.append({"session": name, "step": n, "distance": 0.1})
        code = new
    (run / "steps.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    with (folder / "moved.jsonl").open("a") as f:
        f.write("".join(json.dumps(m) + "\n" for m in moved))


class Engine(FakeEngine):
    def events(self, code, cycles=4, start=0):
        return {**super().events(code, cycles, start), "digest": " ".join(code.split())}


def rows_of(tmp_path, held=()):
    session(tmp_path, "s00", [("bass: darker", [{"layer": 2, "code": BASS.replace("400", "200")}], None),
                              ("hats in", [{"layer": 9, "code": HATS}], ["eval: nope"]),
                              ("both quieter", [{"layer": 1, "code": KICK.replace("(1)", "(0.5)")}, {"layer": 3, "code": HATS + ".gain(0.2)"}], ["layer 3 plays nothing"])])
    session(tmp_path, "s01", [("bass: sine", [{"layer": 2, "code": BASS.replace("sawtooth", "sine")}], None)])
    (tmp_path / "removals.jsonl").write_text(json.dumps({"session": "s00", "step": 2, "note": "hats out"}) + "\n")
    return Q.build(Engine(), tmp_path, list(held), random.Random(0), workers=1, say=lambda line: None)


def test_rows_ask_for_the_edit_they_answer_with(tmp_path):
    out = rows_of(tmp_path)
    small, both, turned, sine = [
        next(r for r in out["edit"] if r["answer"].count(note)) for note in ("bass: darker", "both quieter", "hats out", "bass: sine")]
    assert "Size of the edit: small" in small["question"] and "Size of the edit: two layers" in both["question"] and CALLS_FORM in small["question"]
    edit = json.loads(small["answer"])["edits"][0]
    assert edit["changes"] == [{"layer": 2, "name": "bass", "calls": [{"fn": "note", "args": '"c2 c3"'}, {"fn": "s", "args": '"sawtooth"'}, {"fn": "lpf", "args": "200"}]}]
    assert "Edits made so far, oldest first: bass: darker; hats in." in both["question"], "the refusal of the harvest itself makes no recovery row"
    assert turned["move"] == "remove" and json.loads(turned["answer"])["edits"][0]["changes"] == [{"layer": 3, "name": "", "calls": []}]
    assert "hats in" in turned["question"] and '$: s("hh*8")' in turned["question"] and sine["session"] == "s01"
    assert any(r["move"] == "add" and "hats in" in r["answer"] for r in out["edit"]), "the edit answers the plain request too"
    assert [r["move"] for r in out["recovery"]] == ["add"] and out["recovery"][0]["question"].endswith("not played: eval: nope")


def test_a_held_out_session_gives_no_row_to_train_on(tmp_path):
    out = rows_of(tmp_path, held=["s00"])
    assert {r["session"] for r in out["edit"] + out["recovery"]} == {"s01"} and len(out["held"]) == 5


def test_an_edit_that_breaks_its_own_request_is_left_out():
    long = '// pad\n$: s("pad")' + ".gain(1)" * 20
    assert Q.forbidden(prog(KICK, long), prog(KICK, long + ".pan(0)"), None) == "a long layer gets longer"
    assert Q.forbidden(prog(KICK, long), prog(KICK, long[:-8]), None) is None
    full = prog(KICK, "// x" + "y" * 3400 + '\n$: s("bd")')
    assert Q.forbidden(full, full.replace("(1)", "(1)" + ".room(0.123456)" * 4), 12) == "a full program gets longer"


def test_edits_that_only_append_are_a_fifth_at_most():
    rows = [{"move": "append", "i": i} for i in range(50)] + [{"move": "rewrite", "i": i} for i in range(40)]
    got = Q.balanced(rows, random.Random(0))
    assert sum(r["move"] == "append" for r in got) == 10 and len(got) == 50


def test_a_note_says_what_is_heard_and_not_what_the_engine_said():
    assert Q.heard("arp: compress gate over 4-step pattern, drop delay and detune to fit 12 calls") == "arp: compress gate over 4-step pattern"
    assert Q.heard("reese speed bursts (drop release, was least critical)") == "reese speed bursts"
    assert Q.heard("lead: press syncopation, drop panchor to fit 12 calls; rim: seed(1)") == "lead: press syncopation; rim: seed(1)"
    assert Q.heard("wide supersaw — trim to 8 calls by merging detune") == "wide supersaw" and Q.heard("fix chain to 12") == ""
    assert Q.heard("bass: sub - deep, 8 bars long") == "bass: sub - deep, 8 bars long"


def test_an_instruction_stays_only_above_an_edit_that_follows_it(tmp_path):
    session(tmp_path, "s00", [("bass: darker", [{"layer": 2, "code": BASS.replace("400", "200")}], None)])
    step = Q.usable(tmp_path)[0]
    step["direction"]["instruction"] = "less treble"
    asked = lambda follows: Q.edit_rows(step, follows)[0][0]["question"]
    assert '"less treble"' in asked(True) and "less treble" not in asked(False) and "less treble" not in asked(None)
