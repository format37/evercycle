"""The local writer without Ollama: a fake server answers /api/show and /api/chat."""

import json

import pytest

from evercycle import judge as J
from evercycle import ollama as O
from evercycle import stream as S
from evercycle.evolve import EDITS_SCHEMA, Direction

from test_evolve import OPENING, FakeEngine

LEVELS = [False, "low", "medium", "high"]


class Server:
    """Writes an opening, then edits that set the bass tone; `thinks` is what /api/show says of the model."""

    def __init__(self, thinks=True, reason="stop", content=None):
        self.calls, self.thinks, self.reason, self.content, self.n = [], thinks, reason, content, 0

    def __call__(self, url, body, timeout):
        self.calls.append((url.rsplit("/", 1)[-1], body))
        if url.endswith("/api/show"):
            if body["model"] == "missing":
                return 404, {"error": "model 'missing' not found"}
            return 200, {"capabilities": ["completion", "thinking"], "thinking": {"values": LEVELS, "default": "high"}} if self.thinks else {"capabilities": ["completion"]}
        kind = "program" if "note" in body["format"]["properties"] else "repair" if "code" in body["format"]["properties"] else "edits"
        if kind == "program":
            answer = {"note": "three tones", "key": "C:minor", "code": OPENING}
        elif kind == "repair":
            answer = {"code": OPENING.replace("tone(330)", "tone(999)")}
        else:
            self.n += 1
            answer = {"edits": [{"note": f"bass {self.n}", "changes": [{"layer": 3, "code": f'// bass\n$: note("c2").tone({400 + self.n})'}]}]}
        message = {"role": "assistant", "content": json.dumps(answer) if self.content is None else self.content, "thinking": "hm"}
        return 200, {"message": message, "done_reason": self.reason, "prompt_eval_count": 4000, "prompt_eval_cached_count": 3100, "eval_count": 150, "load_duration": 2e9}

    def chats(self):
        return [body for path, body in self.calls if path == "chat"]


def test_a_request_holds_the_answer_to_the_schema_and_shows_it_to_the_model():
    post = Server()
    w = O.Ollama("qwen", effort="low", post=post)
    res = w.ask("edits", [J._text("Write 1 edit.")], EDITS_SCHEMA, prefix="THE GUIDE")
    (body,) = post.chats()
    assert body["model"] == "qwen" and body["stream"] is False and body["format"] == EDITS_SCHEMA and body["think"] == "low"
    assert body["options"] == {"num_ctx": 16384, "num_predict": O.OUTPUT_CAP["low"]}
    assert body["messages"][0] == {"role": "system", "content": "THE GUIDE"}
    assert body["messages"][1]["content"].startswith("Write 1 edit.") and body["messages"][1]["content"].endswith(json.dumps(EDITS_SCHEMA))
    assert res["answer"]["edits"][0]["note"] == "bass 1"
    assert res["usage"]["usd"] == 0.0 and res["usage"]["input_tokens"] == 4000 and res["usage"]["cached_tokens"] == 3100 and res["usage"]["load_seconds"] == 2.0
    assert [path for path, _ in post.calls] == ["show", "chat"], "the model is asked about once"
    w.ask("edits", [J._text("Write 1 edit.")], EDITS_SCHEMA)
    assert [path for path, _ in post.calls] == ["show", "chat", "chat"] and len(post.chats()[1]["messages"]) == 1


def test_effort_is_the_thinking_level_and_decides_the_context():
    def think(effort, **kw):
        post = Server(**kw)
        O.Ollama("qwen", effort=effort, post=post).ask("edits", [J._text("x")], EDITS_SCHEMA)
        return post.chats()[0].get("think", "left out")

    assert think("none") is False and think("medium") == "medium"
    assert think("max") is True, "a level the model does not have: it thinks as it does by itself"
    assert think("low", thinks=False) == "left out" and think("none", thinks=False) == "left out"
    assert O.Ollama("qwen", effort="none").ctx == 16384 and O.Ollama("qwen", effort="high").ctx == 32768 and O.Ollama("qwen", effort="high", ctx=65536).ctx == 65536
    with pytest.raises(J.JudgeError, match="effort"):
        O.Ollama("qwen", effort="huge")


def test_what_goes_wrong_is_said_as_a_judge_error():
    w = O.Ollama("missing", post=Server())
    with pytest.raises(J.JudgeError, match="no model missing"):
        w.ask("edits", [J._text("x")], EDITS_SCHEMA)
    assert w.halted, "every later call would fail the same way"
    with pytest.raises(J.JudgeError, match="cut off"):
        O.Ollama("qwen", post=Server(reason="length")).ask("edits", [J._text("x")], EDITS_SCHEMA)
    with pytest.raises(J.JudgeError, match="not JSON"):
        O.Ollama("qwen", post=Server(content="Sure! Here")).ask("edits", [J._text("x")], EDITS_SCHEMA)
    with pytest.raises(J.JudgeError, match="text only"):
        O.Ollama("qwen", post=Server()).ask("rating", [{"type": "input_audio", "audio_url": "data:"}], EDITS_SCHEMA, audio_s=8.0)
    with pytest.raises(J.JudgeError, match="do not fit the context of 4096"):
        O.Ollama("qwen", ctx=4096, post=Server()).ask("edits", [J._text("x")], EDITS_SCHEMA, prefix="g" * 9000)

    def nobody(url, body, timeout):
        raise ConnectionRefusedError("refused")

    with pytest.raises(J.JudgeError, match="does not answer"):
        O.Ollama("qwen", post=nobody).ask("edits", [J._text("x")], EDITS_SCHEMA)


def test_a_session_written_locally_is_logged_with_its_writer_and_resumed_with_it(tmp_path):
    engine, post = FakeEngine(), Server()
    s = S.Stream(engine, O.Ollama("qwen", effort="none", post=post), tmp_path / "run", Direction(style="techno", updates=1.0), say=lambda line: None, sleep=lambda x: None)
    s.run(steps=2)
    recs = S.read_log(tmp_path / "run")
    assert [r["accepted"] for r in recs] == [True, True, True] and "tone(402)" in engine.pushed[-1][0]
    assert {r["writer"] for r in recs} == {"ollama:qwen"} and all(r["usd"] == 0 for r in recs) and s.usd == 0
    assert post.chats()[0]["messages"][0]["content"] == s.prefix and "Write 1 edit" in post.chats()[1]["messages"][1]["content"]
    assert S.written_by(recs) == "ollama:qwen" and S.written_by(recs, "astra") == "astra"
    assert S.written_by([{"step": 0, "code": OPENING}]) == "astra", "a log from before writers were named"
    assert s.repairs == (6, 2) and S.Stream(engine, J.Judge(key="test", ledger=J.Ledger(tmp_path / "usage.jsonl")), tmp_path / "paid", Direction()).repairs == (2, 1)
