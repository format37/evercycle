from pathlib import Path

import pytest

from evercycle import blocks as B

ROOT = Path(__file__).resolve().parents[1]

PROGRAM = '''setcpm(95/4)

// chord progression
let chords = "<Fm7 Bbm7 Db7 C7>"

// kick and snare
$: s("bd [~ bd] sd [bd ~],hh*8")
  .bank("RolandTR808")
  .lpf(3500)

// bass
bass: note("f1 [~ f1] <bb1 ab1> c2")
  .sound("sawtooth")

_$: s("hh*16")
'''


def test_split_is_lossless_and_finds_layers():
    blocks = B.split(PROGRAM)
    assert B.join(blocks) == PROGRAM
    kinds = [(b.kind, b.label, b.comment) for b in blocks]
    assert kinds == [("header", None, None), ("layer", "$", "kick and snare"), ("layer", "bass", "bass"), ("layer", "_$", None)]
    assert blocks[3].muted and not blocks[1].muted
    assert blocks[1].body.startswith('$: s("bd')


def test_multiline_calls_stay_in_one_block():
    code = 'setcpm(120/4)\nstack(\n  s("bd*4"),\n  s("hh*8")\n)\n$: note("c2")\n'
    blocks = B.split(code)
    assert B.join(blocks) == code
    assert [b.kind for b in blocks] == ["header", "layer"]


def test_edit_helpers():
    blocks = B.split(PROGRAM)
    dropped = B.join(B.remove(blocks, 2))
    assert "bass:" not in dropped and "kick and snare" in dropped
    replaced = B.split(B.join(B.replace(blocks, 2, '// bass\n$: note("c1*4").s("square")')))
    assert replaced[2].label == "$" and replaced[2].comment == "bass" and replaced[3].label == "_$"
    added = B.split(B.join(B.insert(blocks, len(blocks), '// pad\n$: n("<0 3>").s("triangle")')))
    assert added[-1].comment == "pad"


def test_infill_context_keeps_the_comment_as_hint():
    blocks = B.split(PROGRAM)
    prefix, suffix = B.infill_context(blocks, 2)
    assert prefix.endswith("// bass\n") and suffix.startswith("_$:")
    assert prefix + blocks[2].body + suffix == PROGRAM


@pytest.mark.skipif(not (ROOT / "data/strudel-synth/answers").exists(), reason="dataset not downloaded")
def test_lossless_on_dataset_sample():
    files = sorted((ROOT / "data/strudel-synth/answers").glob("*.js"))[::40]
    assert len(files) > 100
    layered = 0
    for f in files:
        code = f.read_text()
        blocks = B.split(code)
        assert B.join(blocks) == code, f.name
        layered += bool(B.layers(blocks))
    assert layered > len(files) * 0.4
