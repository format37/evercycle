"""The llama-server writer without a server: what is sent, what comes back, how the server is started."""

import json

import pytest

from evercycle import judge as J
from evercycle import llamacpp as L
from evercycle import probe as P

SCHEMA = J._object({"code": {"type": "string"}})


class Server:
    def __init__(self, content='{"code": "s(\\"bd\\")"}', reason="stop", status=200):
        self.calls, self.content, self.reason, self.status = [], content, reason, status

    def __call__(self, url, body, timeout):
        self.calls.append((url, body))
        if self.status != 200:
            return self.status, {"error": {"message": "loading model"}}
        return 200, {"choices": [{"finish_reason": self.reason, "message": {"content": self.content, "reasoning_content": "hm"}}],
                     "usage": {"prompt_tokens": 40, "completion_tokens": 9}}


def test_a_question_goes_out_as_a_chat_completion_and_the_answer_comes_back_as_json():
    srv = Server()
    w = L.LlamaCpp(post=srv)
    res = w.ask("probe", [J._text("Write a pattern.")], SCHEMA, instructions="You write Strudel.", prefix="GUIDE")
    url, body = srv.calls[0]
    assert url == "http://127.0.0.1:8090/v1/chat/completions" and w.spec == "llamacpp" and w.free
    assert body["messages"][0] == {"role": "system", "content": "GUIDE\n\nYou write Strudel."}
    assert body["messages"][1]["content"].startswith("Write a pattern.") and '"code"' in body["messages"][1]["content"], "the model is shown the schema too"
    assert body["response_format"]["json_schema"]["schema"] == SCHEMA and body["chat_template_kwargs"] == {"enable_thinking": False}
    assert res["answer"] == {"code": 's("bd")'} and res["usage"]["usd"] == 0.0 and res["usage"]["output_tokens"] == 9


def test_thinking_is_left_to_the_template_at_any_other_effort_and_another_server_is_named_in_the_log():
    srv = Server()
    w = L.LlamaCpp("http://127.0.0.1:9000/", effort="low", post=srv)
    w.ask("probe", [J._text("x")], SCHEMA)
    assert "chat_template_kwargs" not in srv.calls[0][1] and w.spec == "llamacpp:http://127.0.0.1:9000"
    assert isinstance(P.writer_of("llamacpp:http://127.0.0.1:9000", "none"), L.LlamaCpp)


def test_failures_are_said_plainly():
    with pytest.raises(J.JudgeError, match="cut off"):
        L.LlamaCpp(post=Server(reason="length")).ask("probe", [J._text("x")], SCHEMA)
    with pytest.raises(J.JudgeError, match="not JSON"):
        L.LlamaCpp(post=Server(content="s(bd)")).ask("probe", [J._text("x")], SCHEMA)
    with pytest.raises(J.JudgeError, match="HTTP 503: loading model"):
        L.LlamaCpp(post=Server(status=503)).ask("probe", [J._text("x")], SCHEMA)
    with pytest.raises(J.JudgeError, match="text only"):
        L.LlamaCpp(post=Server()).ask("probe", [{"type": "input_audio"}], SCHEMA)

    def nobody(url, timeout):
        raise OSError("connection refused")

    with pytest.raises(J.JudgeError, match="no llama-server"):
        L.LlamaCpp(get=nobody).about()


def test_the_server_is_started_on_the_gguf_where_it_lies_with_the_adapter_on_it(tmp_path, monkeypatch):
    gguf, server = tmp_path / "m-00001-of-00002.gguf", tmp_path / "bin" / "llama-server"
    gguf.write_bytes(b"GGUF")
    server.parent.mkdir()
    server.write_text("")
    (server.parent / "cuda_v13").mkdir()
    (server.parent / "cuda_v13" / "libggml-cuda.so").write_text("")
    monkeypatch.setenv("EC_LLAMA_SERVER", str(server))
    lora = tmp_path / "adapter.gguf"
    lora.write_bytes(b"GGUF")
    cmd, env = L.command(str(gguf), str(lora), port=8091)
    assert cmd[:3] == [str(server), "-m", str(gguf)] and cmd[-2:] == ["--lora", str(lora)] and "8091" in cmd
    assert L.command(str(gguf), str(lora), strength=0.5)[0][-2:] == ["--lora-scaled", f"{lora}:0.5"]
    roomy = L.command(str(gguf), slots=2, ctx=8192, margin=256)[0]
    assert roomy[roomy.index("-c") + 1] == "16384" and roomy[roomy.index("-np") + 1] == "2" and roomy[-2:] == ["-fitt", "256"]
    assert not any(c.startswith("--lora") for c in L.command(str(gguf), strength=0.5)[0]), "no adapter, no strength"
    assert env["LD_LIBRARY_PATH"].startswith(f"{server.parent}:{server.parent / 'cuda_v13'}")
    assert env["GGML_BACKEND_PATH"] == str(server.parent / "cuda_v13" / "libggml-cuda.so"), "or the server runs on the CPU without a word"
    with pytest.raises(J.JudgeError, match="no adapter"):
        L.command(str(gguf), str(tmp_path / "missing.gguf"))
    with pytest.raises(J.JudgeError, match="no GGUF"):
        L.command(str(tmp_path / "missing.gguf"))


def test_the_adapter_can_be_left_out_of_one_request():
    srv = Server()
    has = lambda url, timeout: [{"id": 0, "path": "a.gguf", "scale": 0.5}] if url.endswith("/lora-adapters") else {"data": [{"id": "m.gguf"}]}
    w = L.LlamaCpp(post=srv, get=has)
    assert w.strength is None, "nobody has asked the server yet"
    w.about()
    assert w.strength == 0.5
    w.ask("probe", [J._text("x")], SCHEMA)
    w.ask("probe", [J._text("x")], SCHEMA, strength=0.0)
    assert "lora" not in srv.calls[0][1] and srv.calls[1][1]["lora"] == [{"id": 0, "scale": 0.0}]

    def bare(url, timeout):
        if url.endswith("/lora-adapters"):
            raise OSError("404")
        return {"data": [{"id": "m.gguf"}]}

    w = L.LlamaCpp(post=srv, get=bare)
    w.about()
    w.ask("probe", [J._text("x")], SCHEMA, strength=0.0)
    assert w.strength is None and "lora" not in srv.calls[2][1], "no adapter, nothing to switch"


def test_a_long_list_of_names_binds_the_server_and_is_not_shown_to_the_model():
    srv = Server()
    names = [f"fn{i}" for i in range(100)]
    schema = J._object({"fn": {"type": "string", "enum": names}, "kind": {"type": "string", "enum": ["a", "b"]}})
    L.LlamaCpp(post=srv).ask("probe", [J._text("x")], schema)
    body = srv.calls[0][1]
    assert body["response_format"]["json_schema"]["schema"]["properties"]["fn"]["enum"] == names
    assert "fn57" not in body["messages"][0]["content"] and '"enum": ["a", "b"]' in body["messages"][0]["content"]
