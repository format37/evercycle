import json

from evercycle import judge as J
from evercycle import stream as S
from evercycle.evolve import Direction

from test_evolve import OPENING, FakeEngine


class Writer:
    """An opening, then edits that set the bass tone; the second edit does not evaluate."""

    def __init__(self):
        self.bodies, self.n = [], 0

    def __call__(self, body, key, timeout):
        self.bodies.append(body)
        kind = body["text"]["format"]["name"]
        if kind == "program":
            answer = {"note": "three tones", "key": "C:minor", "code": OPENING}
        elif kind == "repair":
            answer = {"code": OPENING.replace("tone(330)", "tone(999)")}
        else:
            self.n += 1
            code = f'// bass\n$: note("c2").tone({400 + self.n})' + (".nope()" if self.n == 2 else "")
            answer = {"edits": [{"note": f"bass {self.n}", "changes": [{"layer": 3, "code": code}]}]}
        usage = {"input_tokens": 3000, "input_tokens_details": {"cached_tokens": 2400, "cache_write_tokens": 0}, "output_tokens": 300}
        out = [{"type": "message", "content": [{"type": "output_text", "text": json.dumps(answer)}]}]
        return 200, {"status": "completed", "output": out, "usage": usage}, {}


def test_updates_decide_which_ticks_edit_and_edits_go_straight_to_the_players(tmp_path):
    engine, post = FakeEngine(), Writer()
    engine.live = {"updates": 0.5, "instruction": "darker"}
    writer = J.Judge(key="test", ledger=J.Ledger(tmp_path / "usage.jsonl", 5.0), post=post)
    slept = []
    s = S.Stream(engine, writer, tmp_path / "run", Direction(style="techno"), bars=8, say=lambda line: None, sleep=slept.append)
    s.run(steps=4)
    kinds = [b["text"]["format"]["name"] for b in post.bodies]
    assert kinds == ["program", "edits", "edits", "repair"], "ticks 2 and 4 are due; the edit of tick 4 fails and is repaired once"
    assert [q for _, q, _ in engine.pushed] == [0, 4, 4] and "tone(401)" in engine.pushed[1][0] and "tone(999)" in engine.pushed[2][0]
    assert slept and all(abs(x - 16) < 1 for x in slept), "8 bars at 0.5 cycles a second"
    asks = [b["input"][-1]["content"][0]["text"] for b in post.bodies if b["text"]["format"]["name"] == "edits"]
    assert '"darker"' in asks[0] and "Write 1 edit" in asks[0] and "bass 1" in asks[1]
    recs = [json.loads(line) for line in (tmp_path / "run" / "steps.jsonl").read_text().splitlines()]
    assert [r["accepted"] for r in recs] == [True, True, True] and (tmp_path / "run" / "final.js").read_text() == s.code


def test_checked_names_what_the_engine_rejects():
    engine = FakeEngine()
    assert S.checked(engine, OPENING) == ([], 0.5)
    assert "eval" in S.checked(engine, OPENING + "$: s('bd').nope()")[0][0]
    assert "unknown sounds: zzz" in S.checked(engine, OPENING.replace("hh*8", "zzz"))[0]
    assert "characters" in S.checked(engine, "x" * 4000)[0][0]
