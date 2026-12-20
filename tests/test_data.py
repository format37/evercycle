from evercycle import blocks as B
from evercycle import data as D
from evercycle.models.base import first_block

STACKED = '''setcpm(120/4)
// Title
stack(
  // kick
  s("bd*4"), // four on the floor
  s("hh*8").gain(.4),
  // bass, with a comma
  note("c2 [eb2, g2]")
    .s("sawtooth"),
).room(.2)
'''


def test_normalise_makes_one_layer_per_argument():
    out = D.normalise(STACKED)
    blocks = B.split(out)
    layers = [b for b in blocks if b.kind == "layer"]
    assert [b.label for b in layers] == ["$", "$", "$"]
    assert layers[0].comment == "kick"
    assert layers[1].comment == "four on the floor" or layers[1].comment is None
    assert layers[2].comment == "bass, with a comma"
    assert all(b.body.rstrip().endswith(".room(.2)") for b in layers)
    assert "// Title" in blocks[0].text  # the title stays in the header
    assert '[eb2, g2]' in layers[2].body  # commas inside strings do not split arguments


def test_normalise_leaves_layered_programs_alone():
    assert D.normalise('setcpm(30)\n$: s("bd*4")\n$: s("hh*8")\n') is None
    assert D.normalise('const d = stack(s("bd"), s("hh"))\n$: d\n') is None


def test_normalise_keeps_nested_stacks_and_templates():
    code = 'stack(\n  stack(s("bd"), s("sd")).room(.1),\n  note(`<\n    [c2, e2]\n  >`).s("sine")\n)\n'
    layers = [b for b in B.split(D.normalise(code)) if b.kind == "layer"]
    assert len(layers) == 2
    assert layers[0].body.startswith('$: stack(s("bd"), s("sd")).room(.1)')
    assert "[c2, e2]" in layers[1].body


def test_scan_tracks_strings_and_comments():
    depth, kind = D.scan('a("(") // )\nb(`x\ny`)')
    assert len(depth) == len(kind) == len('a("(") // )\nb(`x\ny`)')
    assert kind[2] == "s" and kind[7] == "/" and depth[-1] == 1


def test_event_signature_ignores_order_and_layer_ids():
    a = {"ok": True, "cps": 0.5, "haps": [{"b": 0, "e": 1, "s": "bd"}, {"b": 0, "e": 0.5, "s": "hh", "id": "$1"}]}
    b = {"ok": True, "cps": 0.5, "haps": [{"b": 0, "e": 0.5, "s": "hh"}, {"b": 0, "e": 1, "s": "bd"}]}
    assert D.same_events(a, b)
    b["haps"][0]["s"] = "oh"
    assert not D.same_events(a, b)


def test_header_round_trip():
    h = D.header({"key": "C:minor", "cpm": 31.5, "energy": 0.6234, "intent": "grow", "style": None})
    assert h == "// @key C:minor\n// @cpm 31.5\n// @energy 0.6\n// @intent grow\n"
    assert D.strip_header(h + "setcpm(31.5)\n") == "setcpm(31.5)\n"


def test_split_is_stable_and_by_content():
    assert D.assign_split(D.code_hash("a  b")) == D.assign_split(D.code_hash("a b\n"))


def test_infill_example_keeps_the_comment_as_hint():
    import random

    code = 'setcpm(30)\n\n// kick\n$: s("bd*4")\n\n// hats\n$: s("hh*8")\n\n// bass\n$: note("c2")\n'
    rec = {"id": "x", "code": code, "sym": {"key": "none"}, "cps": 0.5}
    ex = D.infill_example(rec, random.Random(0))
    assert ex["prefix"] + ex["target"] + ex["suffix"] == code
    assert ex["prefix"].rstrip().endswith("// " + ex["comment"])
    assert ex["target"].startswith("$:")
    assert ex["target"] not in ex["ablated"]


def test_first_block_cuts_after_one_layer():
    assert first_block('$: s("bd*4")\n\n// hats\n$: s("hh*8")\n') == '$: s("bd*4")\n'
    assert first_block('\n$: note("c2")\n  .s("saw")\n\n$: s("hh")') == '$: note("c2")\n  .s("saw")\n'
    assert first_block("   \n") == ""


CODE = 'setcpm(30)\n\n// kick\n$: s("bd*4").bank("RolandTR909")\n\n// hats\n$: s("hh*8")\n  .gain("0.5 0.3")\n  .pan(sine.range(0.2, 0.8))\n\n// bass\n$: note("c2 [~ eb2]").s("sawtooth").lpf(700)\n'


def test_examples_reassemble_the_program():
    import random

    from evercycle import examples as E

    rng = random.Random(1)
    for make, kind in ((E.layer_example, "layer"), (E.string_example, "string"), (E.chain_example, "chain")):
        for _ in range(30):
            ex = make(CODE, "// @cpm 30\n", rng) if kind != "layer" else make(CODE, "// @cpm 30\n", rng, keep_comment=1.0)
            assert ex is not None and ex.kind == kind
            assert ex.text == "// @cpm 30\n" + CODE
            assert ex.target.strip()
    ex = E.layer_example(CODE, "", rng, index=None, keep_comment=1.0)
    assert ex.target.startswith("$:") and ex.target.endswith("\n") and not ex.target.endswith("\n\n")
    s = E.string_example(CODE, "", rng)
    assert '"' not in s.target and s.prefix.endswith('"') and s.suffix.startswith('"')
    c = E.chain_example(CODE, "", rng)
    assert c.target.lstrip().startswith(".")


def test_energy_tag_is_a_quantile():
    from evercycle import examples as E

    assert E.energy_tag(0.0) == 0.0 and E.energy_tag(1e4) == 1.0
    assert abs(E.energy_tag(13.84) - 0.5) < 1e-9
    for e in (0.05, 0.3, 0.5, 0.77, 0.95):
        assert abs(E.energy_tag(E.density_for(e)) - e) < 1e-6


def test_error_location_helpers():
    from evercycle.models.base import error_line, error_word

    fill = '$: s("bd*4")\n  .bank("RolandTR909)\n  .gain(0.8)\n'
    assert error_line({"ok": False, "error": "syntax: Unterminated string constant (12:8)"}, "", fill, 11) == 1
    assert error_line({"ok": False, "error": "syntax: Unexpected token (20:0)"}, "", fill, 11) == 2  # after the fill: blame its end
    assert error_line({"ok": False, "error": "[mini] parse error at line 11: Expected"}, "", fill, 11) == 0
    assert error_line({"ok": True, "unknownSounds": []}, "", fill, 11) is None
    assert error_word({"ok": True, "unknownSounds": ["rolandtr909_shaker"]}) == "shaker"
    assert error_word({"ok": True, "invalidEvents": ['not a note: "Gm7"']}) == "Gm7"
    assert error_word({"ok": False, "error": "s(...).gain(...).nq is not a function"}) == ".nq"
    assert error_word({"ok": False, "error": "syntax: Unexpected token (3:1)"}) is None
