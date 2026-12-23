"""The knowledge probe without a model or an engine: cards, the two checks of an answer, the table."""

import json

import pytest

from evercycle import judge as J
from evercycle import probe as P

from test_evolve import FakeEngine

LPF = """## lpf

Synonyms: cutoff, ctf, lp

Tags: filter, superdough

Applies the cutoff frequency of the **l**ow-**p**ass **f**ilter.

Parameters:
- `frequency` (number | Pattern): audible between 0 and 20000

```js
s("bd sd,hh*6").lpf("<4000 200>")
```

```js
s("bd*16").lpf("1000:0 1000:10")
```
"""
JUX = "## jux\n\nTags: temporal\n\nThe jux function applies a function to a pattern, but only in the right-hand channel.\n\n```js\ns(\"bd lt\").jux(rev)\n```\n"
MIDI = "## midin\n\nTags: midi, external_io\n\nReads the values of a MIDI controller as a signal of numbers.\n\n```js\nmidin('x')\n```\n"
BARE = "## pure\n\nTags: internals\n\nA pattern of one value.\n"


def library(tmp_path):
    for name, text in (("lpf", LPF), ("jux", JUX), ("midin", MIDI), ("pure", BARE)):
        (tmp_path / f"{name}.md").write_text(text)
    return P.cards(tmp_path)


def test_a_card_is_read_with_its_names_parameters_and_examples(tmp_path):
    lib = library(tmp_path)
    c = lib["lpf"]
    assert c.names == ["lpf", "cutoff", "ctf", "lp"] and c.tags == {"filter", "superdough"}
    assert c.desc == "Applies the cutoff frequency of the low-pass filter."
    assert c.params == "- `frequency` (number | Pattern): audible between 0 and 20000"
    assert c.examples == ['s("bd sd,hh*6").lpf("<4000 200>")', 's("bd*16").lpf("1000:0 1000:10")']
    assert [n for n, c in lib.items() if c.eligible] == ["jux", "lpf"], "no example, or not what a writer of music calls"


def test_a_name_counts_where_it_is_called_or_passed_not_inside_a_string(tmp_path):
    lib = library(tmp_path)
    assert P.uses('s("hh*8").jux(rev)', ["jux"]) and P.uses('s("hh*8").jux(rev)', ["rev"])
    assert not P.uses('s("jux lpf")', ["jux", "lpf"])
    assert P.uses('note("c").lp(300)', lib["lpf"].names), "a synonym is the function"
    assert not P.uses('note("c").lpfx(300)', ["lpf"])
    assert not P.uses('// fades into the jux\ns("bd") /* lpf later */', ["jux", "lpf", "into"]), "nor in a comment"
    assert P.uses('s("https://x.y/a.wav").jux(rev) // right', ["jux"]), "two slashes inside a string start no comment"


def test_the_description_is_asked_without_the_names(tmp_path):
    lib = library(tmp_path)
    asked = P.questions(lib["lpf"])
    assert "`lpf`" in asked["name"]
    assert "cutoff" not in asked["desc"] and "Applies the ___ frequency of the low-pass filter." in asked["desc"]
    assert "The ___ function applies" in P.questions(lib["jux"])["desc"]


class Writer:
    spec = "fake"

    def __init__(self):
        self.prefixes = []

    def ask(self, kind, content, schema, instructions=None, prefix=None):
        self.prefixes.append(prefix)
        text = content[0]["text"]
        return {"answer": {"code": 's("bd").jux(rev)' if "`jux`" in text else 's("bd").nope()' if "`lpf`" in text else 's("bd").lp(200)'}}


def test_a_run_asks_every_eligible_card_and_goes_on_where_it_stopped(tmp_path, monkeypatch):
    lib = library(tmp_path)
    monkeypatch.setattr(P, "cards", lambda: lib)
    out, w = tmp_path / "runs" / "a.jsonl", Writer()
    rows = P.run(out, w, FakeEngine(), ["gname", "desc"], samples=2, say=lambda *_: None)
    assert len(rows) == 2 * 2 * 2 and len(out.read_text().splitlines()) == 8
    assert sum(p is not None for p in w.prefixes) == 4, "the guide goes in front of the g arms only"
    st = P.status(rows)
    assert st["jux"]["gname"] == 1.0 and st["lpf"]["gname"] == 0.0, "an answer that does not evaluate does not pass"
    assert st["lpf"]["desc"] == 1.0, "recalled by a synonym"
    again = P.run(out, w, FakeEngine(), ["gname", "desc"], samples=2, say=lambda *_: None)
    assert len(again) == 8 and len(w.prefixes) == 8, "nothing is asked twice"
    assert "gname" in P.summary(rows) and json.loads(out.read_text().splitlines()[0])["writer"] == "fake"


def test_two_runs_are_compared_function_by_function(tmp_path):
    def row(name, arm, good):
        return {"name": name, "arm": arm, "sample": 0, "ok": good, "haps": 4 if good else 0, "uses": good, "unknown": []}

    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    a.write_text("\n".join(json.dumps(r) for r in (row("jux", "gdesc", False), row("lpf", "gdesc", True))))
    b.write_text("\n".join(json.dumps(r) for r in (row("jux", "gdesc", True), row("lpf", "gdesc", False))))
    text = P.report([a, b])
    assert "gdesc: 1 gained, 1 lost of 2" in text and "gained: jux" in text and "lost: lpf" in text


def test_what_the_edits_of_a_session_brought_in(tmp_path):
    lib = library(tmp_path)
    a, b = 's("bd*4")', 's("bd*4").lp(400)'
    steps = [{"step": 0, "accepted": True, "code": a}, {"step": 1, "accepted": True, "prev_code": a, "code": b},
             {"step": 2, "accepted": False, "prev_code": b, "code": b}, {"step": 3, "accepted": True, "prev_code": b, "code": b + ".jux(rev)"}]
    (tmp_path / "steps.jsonl").write_text("\n".join(json.dumps(r) for r in steps))
    got = P.used(tmp_path, lib)
    assert got["edits"] == 3 and got["rejected"] == 1, "the opening is not an edit"
    assert got["sent_back"] is None, "a session logged before the field says nothing of it"
    steps[1]["sent_back"], steps[3]["sent_back"] = ["eval: nope"], []
    (tmp_path / "steps.jsonl").write_text("\n".join(json.dumps(r) for r in steps))
    assert P.used(tmp_path, lib)["sent_back"] == 1
    steps[1]["cards"], steps[3]["cards"] = ["lpf", "jux"], ["lpf"]
    (tmp_path / "steps.jsonl").write_text("\n".join(json.dumps(r) for r in steps))
    got = P.used(tmp_path, lib)
    assert got["shown"] == 2 and got["taken"] == {"lpf": 1}, "a card counts in the step that showed it"
    assert got["brought"] == {"lpf": 1, "jux": 1} and got["in_all"] == 2, "a synonym is counted as its function"


def test_a_server_that_is_gone_stops_the_run_and_writes_no_wrong_answers(tmp_path, monkeypatch):
    from evercycle.llamacpp import Unreachable
    monkeypatch.setattr(P, "cards", lambda: {n: P.Card(n, [], set(), f"Does the thing that {n} does to a pattern.", "", ['s("bd")']) for n in ("aaa", "bbb", "ccc")})

    class Dying:
        spec, n = "llamacpp", 0

        def ask(self, *a, **kw):
            self.n += 1
            if self.n > 2:
                raise Unreachable("connection refused")
            return {"answer": {"code": 's("bd").aaa(1)'}}

    out = tmp_path / "x.jsonl"
    with pytest.raises(J.JudgeError, match="gone after 2 of 6"):
        P.run(out, Dying(), FakeEngine(), ["gname", "gdesc"], 1, say=lambda line: None)
    assert len(P.read(out)) == 2
