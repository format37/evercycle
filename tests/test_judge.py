"""The listening judge without the network: request shape, order swapping, the budget, retries."""

import base64
import json

import numpy as np
import pytest

pytest.importorskip("pyloudnorm")

from evercycle import audio as A  # noqa: E402
from evercycle import judge as J  # noqa: E402

LIMITS = {"x-ratelimit-limit-requests": "15000", "x-ratelimit-remaining-requests": "14999",
          "x-ratelimit-limit-tokens": "40000000", "x-ratelimit-remaining-tokens": "39990000"}


def tone(hz: float, gain: float = 0.3, seconds: float = 2.0, sr: int = 22050) -> J.Clip:
    x = gain * np.sin(2 * np.pi * hz * np.arange(int(seconds * sr)) / sr)
    return J.Clip(np.repeat(x[:, None], 2, axis=1).astype(np.float32), sr, f"{hz:g}hz")


def reply(answer: dict, status: str = "completed", **usage):
    usage = {"input_tokens": 1200, "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0}, "output_tokens": 300, **usage}
    out = [{"type": "reasoning", "summary": []}, {"type": "message", "content": [{"type": "output_text", "text": json.dumps(answer)}]}]
    return 200, {"status": status, "output": out, "usage": usage}, LIMITS


def refusal(status: int, code: str, **headers):
    return status, {"error": {"code": code, "message": "no"}}, headers


def clips_of(body: dict) -> list[np.ndarray]:
    """The audio of a request, in the order it is played."""
    out = []
    for part in body["input"][0]["content"]:
        if part["type"] == "input_audio":
            head, data = part["audio_url"].split(",", 1)
            assert head == "data:audio/wav;base64"
            out.append(A.decode_wav(base64.b64decode(data))[0])
    return out


def pitch(x: np.ndarray) -> int:
    return int(np.sum(np.diff(np.sign(x[:, 0])) != 0))


def choice(better: str, margin: str = "clear") -> dict:
    return {"a": "", "b": "", "difference": "pitch", "audible": "clear", **{k: better for k in J.AXES}, "better": better, "margin": margin, "reason": ""}


def judge(tmp_path, post, budget: float = 5.0) -> J.Judge:
    j = J.Judge(key="test", ledger=J.Ledger(tmp_path / "usage.jsonl", budget), post=post)
    j.sleep = lambda s: None
    return j


def test_schemas_are_strict():
    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "object":
                assert node["additionalProperties"] is False and node["required"] == list(node["properties"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    for schema in (J.rating_schema(), J.rating_schema("trance"), J.comparison_schema(), J.comparison_schema("trance")):
        walk(schema)
    assert "style_fit" in J.rating_schema("trance")["properties"] and "style_fit" not in J.rating_schema()["properties"]


def test_a_clip_can_be_part_of_a_file(tmp_path):
    path = tmp_path / "two.wav"
    path.write_bytes(J.wav_bytes(tone(220, seconds=3.0).x, 22050))
    assert J.load_clip(path).seconds == pytest.approx(3.0)
    part = J.load_clip(f"{path}@0.5-2")
    assert part.seconds == pytest.approx(1.5) and part.name == "two.wav@0.5-2" and part.x.shape[1] == 2
    assert J.load_clip(f"{path}@2-").seconds == pytest.approx(1.0)


def test_clips_reach_the_judge_at_one_loudness():
    quiet, loud = J.level_match([tone(440, 0.02), tone(440, 0.6)])  # one pitch: loudness weighting depends on frequency
    rms = lambda c: float(np.sqrt(np.mean(c.x**2)))
    assert rms(quiet) == pytest.approx(rms(loud), rel=0.05) and max(np.abs(quiet.x).max(), np.abs(loud.x).max()) < 1.0
    with pytest.raises(ValueError):
        J.level_match([tone(220, seconds=0.3)])


def test_rating_request_and_ledger(tmp_path):
    seen = []
    answer = {"heard": "a tone", "parts": ["lead"], "tempo_bpm": 120, "genre": "drone", "problems": [], **{k: 3 for k in J.AXES}, "style_fit": 2, "overall": 3}

    def post(body, key, timeout):
        seen.append(body)
        return reply(answer, input_tokens=2000, input_tokens_details={"cached_tokens": 500, "cache_write_tokens": 1000}, output_tokens=200)

    j = judge(tmp_path, post)
    res = j.rate(tone(440), style="trance")
    body = seen[0]
    assert body["model"] == J.MODEL and body["store"] is False and body["prompt_cache_options"] == {"mode": "explicit"}
    assert body["text"]["format"] == {"type": "json_schema", "name": "rating", "strict": True, "schema": J.rating_schema("trance")}
    assert [p["type"] for p in body["input"][0]["content"]] == ["input_audio", "input_text"] and len(clips_of(body)[0]) == 2 * 22050
    assert "Target style: trance." in body["input"][0]["content"][1]["text"]
    assert res["answer"] == answer and res["clip"] == "440hz"
    # 500 fresh at 8, 500 cached at 0.40, 1,000 written at 10 and 200 out at 40 USD a million
    assert res["usd"] == pytest.approx((500 * 8 + 500 * 0.4 + 1000 * 10 + 200 * 40) / 1e6)
    (row,) = j.ledger.rows()
    assert row["kind"] == "rating" and row["usd"] == res["usd"] and row["audio_s"] == 2.0 and row["limits"]["limit-requests"] == "15000"
    assert j.ledger.left() == pytest.approx(5.0 - res["usd"])


def test_a_pair_is_asked_in_both_orders(tmp_path):
    def listener(body, key, timeout):  # hears the clips and prefers the higher one
        first, second = map(pitch, clips_of(body))
        return reply(choice("A" if first > second else "B"))

    low, high = tone(220), tone(880)
    j = judge(tmp_path, listener)
    res = j.compare(low, high)
    assert res["better"] == "b" and res["preference"] == pytest.approx(2 / 3, abs=1e-3) and res["consistent"] and res["votes"] == ["b", "b"]
    assert res["axes"]["groove"] == 1.0 and [r["order"] for r in res["runs"]] == ["ab", "ba"] and len(j.ledger.rows()) == 2
    assert j.compare(high, low)["better"] == "a"

    biased = judge(tmp_path / "biased", lambda body, key, timeout: reply(choice("A")))  # always the clip played first
    res = biased.compare(low, high)
    assert res["better"] == "same" and res["preference"] == 0 and not res["consistent"]
    assert biased.compare(low, high, swap=False)["better"] == "a"  # one order alone cannot tell


def test_without_a_budget_nothing_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(J, "setting", lambda name: None)  # no EC_JUDGE_BUDGET_USD in the environment or in .env
    ledger = J.Ledger(tmp_path / "usage.jsonl")
    assert ledger.budget == float("inf") and "no budget set" in ledger.standing() and "none set" in J.usage_report(ledger)
    ledger.reserve(1000.0)  # held, not refused
    ledger.settle(1000.0, {"ts": J.today() + "T00:00:00", "kind": "rating", "usd": 12.5})
    assert "12.50 USD spent today, no budget set" == ledger.standing()
    capped = J.Ledger(tmp_path / "usage.jsonl", budget=13.0)  # a budget still holds for whoever sets one
    assert capped.standing() == "0.50 of today's 13.00 USD are left"
    with pytest.raises(J.BudgetError):
        capped.reserve(0.6)
    monkeypatch.setattr(J, "setting", lambda name: "20" if name == "EC_JUDGE_BUDGET_USD" else None)
    assert J.Ledger(tmp_path / "usage.jsonl").budget == 20.0


def test_the_budget_is_kept_before_a_call(tmp_path):
    calls = []
    j = judge(tmp_path, lambda *a: calls.append(a) or reply({}), budget=0.01)
    with pytest.raises(J.BudgetError):
        j.rate(tone(440))
    assert not calls and not j.ledger.rows()
    j.ledger.reserve(0.004)
    j.ledger.reserve(0.004)
    with pytest.raises(J.BudgetError):  # two calls in flight hold 0.008 of the 0.01
        j.ledger.reserve(0.004)
    j.ledger.settle(0.004, {"ts": J.today() + "T00:00:00", "kind": "rating", "usd": 0.001})
    j.ledger.reserve(0.004)


def test_rate_limits_are_waited_out_and_billing_errors_stop(tmp_path):
    answers = [refusal(429, "rate_limit_exceeded", **{"retry-after": "0"}), refusal(503, "server_is_overloaded"), reply({"ok": 1})]
    slept, calls = [], []

    def post(body, key, timeout):
        calls.append(1)
        return answers.pop(0)

    j = judge(tmp_path, post)
    j.sleep = slept.append
    assert j.ask("rating", [], {}, 2.0)["answer"] == {"ok": 1} and len(calls) == 3 and len(slept) == 2 and slept[0] == 0

    answers[:] = [refusal(429, "credit_balance_exhausted"), reply({"ok": 1})]
    with pytest.raises(J.JudgeError, match="credit_balance_exhausted"):
        j.ask("rating", [], {}, 2.0)
    with pytest.raises(J.JudgeError, match="credit_balance_exhausted"):  # nothing more is sent
        j.ask("rating", [], {}, 2.0)
    assert len(calls) == 4 and [("error" in r, r["usd"] > 0) for r in j.ledger.rows()] == [(False, True), (True, False)]

    low = judge(tmp_path / "low", lambda *a: (200, reply({"ok": 1})[1], {**LIMITS, "x-ratelimit-remaining-requests": "12", "x-ratelimit-reset-requests": "1m30s"}))
    low.sleep = slept.append
    low.ask("rating", [], {}, 2.0)
    low.ask("rating", [], {}, 2.0)
    assert 80 < slept[-1] <= 90  # 12 of 15,000 requests left: the second call waits for the window


def test_a_cut_off_answer_is_billed_and_raised(tmp_path):
    j = judge(tmp_path, lambda *a: reply({}, status="incomplete"))
    with pytest.raises(J.JudgeError, match="incomplete"):
        j.ask("rating", [], {}, 2.0)
    assert j.ledger.rows()[0]["usd"] > 0

    def broken(*a):
        raise TimeoutError("timed out")

    lost = judge(tmp_path / "lost", broken)
    with pytest.raises(J.JudgeError, match="no response"):
        lost.ask("rating", [], {}, 2.0)
    assert lost.ledger.rows()[0]["usd"] > 0.05  # it may have been served: the most it could cost is counted


def test_header_durations():
    assert J._seconds("56") == 56 and J._seconds("4ms") == pytest.approx(0.004) and J._seconds("6m0s") == 360 and J._seconds(None) is None


def test_audition_files_are_cut_at_their_states(tmp_path):
    sr = 22050
    states = [tone(220, seconds=1.03, sr=sr).x[1:], tone(440, seconds=1.03, sr=sr).x[1:]]  # from the first sounding sample
    gap = np.zeros((int(0.4 * sr), 2), dtype=np.float32)
    (tmp_path / "a-piece.wav").write_bytes(J.wav_bytes(np.concatenate([states[0], gap, states[1], gap]), sr))
    (tmp_path / "README.md").write_text(
        "# Audition\n\nEach state plays for 8 cycles, then 0.4 s of silence. Stand-in sounds: none.\n\n"
        "## A piece (a.json)\n\nSource: https://example.org/v\n\n`a-piece.wav`: 2 of 3 states.\n\n"
        "-    0.0 s  state 0 (t=5): kick: add\n-    1.4 s  state 2 (t=20): lead: add\n- left out, state 1: guard: syntax\n"
        "- state 2: 2 of 8 events silent: sound x not found\n\n## Gone (b.json)\n\n`gone.wav`: 1 of 1 states.\n\n-    0.0 s  state 0 (t=1): x\n")
    (cut,) = J.audition_clips(tmp_path).values()
    assert [(c.name, r["state"], r["note"]) for c, r in cut] == [("a-piece#0", 0, "kick: add"), ("a-piece#2", 2, "lead: add")]
    assert [len(c.x) for c, _ in cut] == [len(states[0]), len(states[1])] and pitch(cut[1][0].x) > 1.9 * pitch(cut[0][0].x)
