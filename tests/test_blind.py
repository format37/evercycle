import json
import random

import pytest

from evercycle import blind as B
from evercycle.stream import read_log


def test_the_copies_do_not_say_who_wrote_them(tmp_path):
    for name, writer in (("adapter", "llamacpp"), ("plain", "ollama:x")):
        (tmp_path / name).mkdir()
        recs = [{"t": 9, "step": n, "accepted": n != 2, "note": f"n{n}", "code": f"{name} {n}", "writer": writer, "strength": 1.0, "cards": ["x"], "tries": []} for n in range(4)]
        (tmp_path / name / "steps.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    key = B.make(tmp_path / "out", [tmp_path / "adapter", tmp_path / "plain"], random.Random(1), steps=1)
    assert sorted(key) == ["A", "B"] and sorted(v.rsplit("/", 1)[1] for v in key.values()) == ["adapter", "plain"]
    for letter, run in key.items():
        recs = read_log(tmp_path / "out" / letter)
        assert [r["code"] for r in recs] == [f"{run.rsplit('/', 1)[1]} {n}" for n in (0, 1)] and set(recs[0]) == {"t", "step", "accepted", "note", "code"}
    with pytest.raises(ValueError, match="there already"):
        B.make(tmp_path / "out", [tmp_path / "adapter"], random.Random(1))
