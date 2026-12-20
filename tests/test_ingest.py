"""Sessions into edit examples: what was written, with the edits before it and the version it replaced in view."""

import json

from evercycle import data as D
from evercycle import examples as E
from evercycle import ingest as I
from evercycle import travel as T

A = 'setcpm(140/4)\n\n// kick\n$: s("bd*4")\n'
B_ = A + '\n// bass\n$: note("c2*8").s("sawtooth")\n'
C = B_.replace('.s("sawtooth")', '.s("sawtooth")\n  .lpf(400)')
D_ = C.replace("bd*4", "bd(3,8)").replace(".lpf(400)", ".lpf(900)")
F = D_ + '\n// hats\n$: s("hh*8")\n'
G = "\n".join(x for x in F.split("\n\n") if "bass" not in x) + "\n"


def session(source="artist"):
    notes = ["opening", "bass: add", "bass: filter", "kick and bass together", "hats: add", "bass: out"]
    return {"tags": {"style": "trance", "key": "C:minor", "cpm": 35}, "source": source, "states": [T.State(c, n) for c, n in zip((A, B_, C, D_, F, G), notes)]}


def test_what_an_edit_wrote():
    assert I.written(A, B_) == [(2, None)], "a new layer has no version before"
    (i, before), = I.written(B_, C)
    assert i == 2 and before == '$: note("c2*8").s("sawtooth")\n'
    assert [x[0] for x in I.written(C, D_)] == [1, 2], "two layers changed in one step: one example each"
    assert I.written(F, G) == [] and I.written(A, A) == [] and I.written(A, A.replace("140", "150")) == []
    assert I.written(A, F) == [], "several layers added at once do not pair up"


def test_examples_carry_the_memory_and_the_previous_version():
    rows = I.examples("s1", session())
    edits = [r for r in rows if r["op"] != "final"]
    assert [(r["step"], r["op"]) for r in edits] == [(1, "add"), (2, "rewrite"), (3, "rewrite"), (3, "rewrite"), (4, "add")]
    for r, code in zip(edits, (B_, C, D_, D_, F)):
        assert D.strip_header(r["prefix"]).replace(E.was(""), "") and r["target"].startswith("$: ")
        program = D.strip_header(r["prefix"]) + r["target"] + r["suffix"]
        assert "".join(line for line in program.splitlines(keepends=True) if not line.startswith("// was: ")) == code, "prefix + target + suffix is the program after the edit"
    first, filt, kick, bass, hats = edits
    assert "@last" not in first["prefix"] and "// @intent grow\n" in first["prefix"] and first["prefix"].endswith("// bass\n")
    assert "// @last bass: add\n" in filt["prefix"] and "// @intent vary\n" in filt["prefix"]
    assert filt["prefix"].endswith('// bass\n// was: $: note("c2*8").s("sawtooth")\n') and filt["target"] == '$: note("c2*8").s("sawtooth")\n  .lpf(400)\n'
    assert kick["prefix"].endswith('// kick\n// was: $: s("bd*4")\n') and '.lpf(900)' in kick["suffix"], "the other layer of the same step is there in its new form"
    assert bass["prefix"].endswith('// was: $: note("c2*8").s("sawtooth")\n// was:   .lpf(400)\n')
    assert "// @last bass: filter; kick and bass together\n" in I.examples("s1", session(), last=2)[4]["prefix"]
    assert "// @last bass: add; bass: filter; kick and bass together\n" in hats["prefix"]
    finals = [r for r in rows if r["op"] == "final"]
    assert len(finals) == 2 and all("@last" not in r["prefix"] and "// was:" not in r["prefix"] for r in finals)
    # a step nobody could hear is left out, and its note still belongs to the session's memory
    heard = I.examples("s1", session(), moved=[None, 0.2, 0.001, 0.1, 0.1, 0.1], min_moved=0.005)
    assert [(r["step"], r["op"]) for r in heard if r["op"] != "final"] == [(1, "add"), (3, "rewrite"), (3, "rewrite"), (4, "add")]
    assert "// @last bass: add; bass: filter\n" in heard[1]["prefix"]


def test_sources_and_command(tmp_path, capsys):
    doc = {"sessions": [{"id": "artist-one", "style": "trance", "bpm": 140, "key": "C:minor", "states": [{"t": i, "code": c, "note": f"n{i}"} for i, c in enumerate((A, B_, C))]}]}
    (tmp_path / "in").mkdir()
    (tmp_path / "in" / "one.json").write_text(json.dumps(doc))
    run = tmp_path / "batch" / "01-techno"
    run.mkdir(parents=True)
    recs = [{"step": 0, "code": A, "accepted": True, "tags": {"style": "techno", "key": "C:minor", "cpm": 35, "energy": 0.4}, "direction": {}},
            {"step": 1, "prev_code": A, "code": B_, "accepted": True, "note": "add a bass", "direction": {"change": 0.5}, "tags": {"style": "techno"},
             "candidates": [{"chosen": True, "code": B_, "note": "add a bass", "astra": {"vs_now": "better"}},
                            {"chosen": False, "code": F.replace("hats", "hat"), "note": "two layers", "astra": {"vs_now": "better"}},
                            {"chosen": False, "code": A + '\n// clap\n$: s("~ cp")\n', "note": "a clap", "astra": {"vs_now": "better"}},
                            {"chosen": False, "code": A + '\n// rim\n$: s("rim*3")\n', "note": "a rim", "astra": {"vs_now": "same"}}]}]
    (run / "steps.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    found = I.sessions_of(tmp_path / "in")
    assert list(found) == ["artist-one"] and found["artist-one"]["tags"] == {"style": "trance", "key": "C:minor", "cpm": 35.0} and found["artist-one"]["source"] == "artist"
    astra = I.sessions_of(tmp_path / "batch", "better")["batch/01-techno"]
    assert astra["source"] == "astra" and [n for _, _, n in astra["branches"]] == ["two layers", "a clap"]
    rows = I.examples("batch/01-techno", astra)
    assert [(r["note"], r["kept"]) for r in rows if r["op"] == "add"] == [("add a bass", True), ("a clap", False)], "a candidate the listener called better is an edit too"
    out = tmp_path / "edits" / "all.jsonl"
    assert I.main([str(tmp_path / "in"), str(tmp_path / "batch"), "--out", str(out), "--holdout", "artist-one"]) == 0
    said = json.loads(capsys.readouterr().out)
    train, val = [json.loads(line) for line in out.read_text().splitlines()], [json.loads(line) for line in out.with_suffix(".val.jsonl").read_text().splitlines()]
    assert said["examples"] == len(train) and said["held_out"] == len(val) and {r["session"] for r in val} == {"artist-one"} and {r["source"] for r in train} == {"astra"}
    assert all(set(r) >= {"prefix", "target", "suffix", "kind"} for r in train + val), "the form train_bd reads with --holes"


def test_header_holds_the_last_edits():
    assert D.header({"key": "C:minor", "last": ["a. ", "", "b;"], "intent": "vary"}) == "// @key C:minor\n// @intent vary\n// @last a; b\n"
    assert D.header({"last": []}) == "" and D.header({"last": "one\nline"}) == "// @last one line\n"
    assert D.strip_header("// @key C:minor\n// @last a; b\n$: s(\"bd\")\n") == '$: s("bd")\n'
    assert E.was('// bass\n$: note("c2")\n  .lpf(400)\n\n') == '// was: $: note("c2")\n// was:   .lpf(400)\n'
