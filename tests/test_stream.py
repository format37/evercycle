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


def run_session(tmp_path, steps=3):
    engine, post = FakeEngine(), Writer()
    writer = J.Judge(key="test", ledger=J.Ledger(tmp_path / "usage.jsonl", 5.0), post=post)
    s = S.Stream(engine, writer, tmp_path / "run", Direction(style="ambient", instruction="rain", updates=1.0), say=lambda line: None, sleep=lambda x: None)
    s.run(steps=steps)
    return s, post


def test_replay_plays_every_kept_version_again_without_a_call(tmp_path):
    s, post = run_session(tmp_path)  # the second edit fails and is repaired: three kept edits and the opening
    calls = len(post.bodies)
    engine, slept = FakeEngine(), []
    S.replay(engine, tmp_path / "run" / "steps.jsonl", say=lambda line: None, sleep=slept.append)
    assert [c for c, _, _ in engine.pushed] == [r["code"] for r in S.read_log(tmp_path / "run") if r["accepted"]]
    assert [q for _, q, _ in engine.pushed] == [0, 4, 4, 4] and len(slept) == 3 and len(post.bodies) == calls
    engine = FakeEngine()
    S.replay(engine, tmp_path / "run", start=2, bars=8, say=lambda line: None, sleep=slept.append)
    assert len(engine.pushed) == 2 and slept[-1] == 16 and engine.pushed[-1][0] == s.code


def test_resume_goes_on_from_the_last_version_with_the_edits_so_far(tmp_path):
    s, _ = run_session(tmp_path, steps=2)
    engine, post = FakeEngine(), Writer()
    post.n = 10
    writer = J.Judge(key="test", ledger=J.Ledger(tmp_path / "usage2.jsonl", 5.0), post=post)
    r = S.Stream(engine, writer, tmp_path / "run", Direction(style="ambient"), say=lambda line: None, sleep=lambda x: None)
    r.run(steps=1, resume=True)
    assert [b["text"]["format"]["name"] for b in post.bodies] == ["edits"], "no new opening"
    assert engine.pushed[0] == (s.code, 0, "resumed") and "tone(411)" in r.code
    ask = post.bodies[0]["input"][-1]["content"][0]["text"]
    assert "bass 1" in ask and "Key: C:minor" in ask
    recs = S.read_log(tmp_path / "run")
    assert [x["step"] for x in recs] == [0, 1, 2, 3] and (tmp_path / "run" / "state-03.js").read_text() == r.code
