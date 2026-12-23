import json
import random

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
    assert recs[1]["sent_back"] == [] and len(recs[2]["sent_back"]) == 1 and recs[2]["failed"] == [], "a repaired edit leaves a trace"


def test_checked_names_what_the_engine_rejects():
    engine = FakeEngine()
    assert S.checked(engine, OPENING) == ([], 0.5)
    assert "eval" in S.checked(engine, OPENING + "$: s('bd').nope()")[0][0]
    assert "unknown sounds: zzz" in S.checked(engine, OPENING.replace("hh*8", "zzz"))[0]
    assert "characters" in S.checked(engine, "x" * 4500)[0][0] and S.MAX_CHARS == 4000
    few = engine.events(OPENING)
    engine.events = lambda code, cycles=4: {**few, "haps": few["haps"] * 65}
    assert "260 events a cycle" in S.checked(engine, OPENING)[0][0] and S.checked(engine, OPENING, dense=True) == ([], 0.5)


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


def test_branch_copies_a_session_up_to_a_version(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "RUNS", tmp_path / "runs")
    s, _ = run_session(tmp_path, steps=3)
    out = S.branch(tmp_path / "run", 1)
    recs = S.read_log(out)
    assert out.name == "run-from1" and [r["step"] for r in recs] == [0, 1] and recs[-1]["code"] == (out / "state-01.js").read_text()
    assert sorted(p.name for p in out.glob("state-*.js")) == ["state-00.js", "state-01.js"] and len(S.read_log(tmp_path / "run")) == 4
    assert S.branch(tmp_path / "run", 1).name.startswith("run-from1-")


def test_resume_from_the_opening_leaves_the_session_as_it_is(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "RUNS", tmp_path / "runs")
    run_session(tmp_path, steps=3)
    before = (tmp_path / "run" / "steps.jsonl").read_text()

    class Engine(FakeEngine):
        def __init__(self, **kw):
            super().__init__()

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return None

    class Local:
        spec, free, halted = "llamacpp", True, False

        def __init__(self, *a, **kw):
            pass

        def about(self):
            return {}

    ran = []
    monkeypatch.setattr(S, "EngineProcess", Engine)
    monkeypatch.setattr(S, "LlamaCpp", Local)
    monkeypatch.setattr(S.Stream, "run", lambda self, code, steps, resume: ran.append((self.out, S.read_log(self.out))))
    S.main(["--writer", "llamacpp", "--no-live", "--resume", str(tmp_path / "run"), "--from", "0"])
    out, recs = ran[0]
    assert out.name == "run-from0" and [r["step"] for r in recs] == [0], "--from 0 is the opening, not left out"
    S.main(["--writer", "llamacpp", "--no-live", "--resume", str(tmp_path / "run")])
    assert ran[1][0] == tmp_path / "run" and (tmp_path / "run" / "steps.jsonl").read_text() == before


class Adder(Writer):
    """Every edit adds a layer, as a writer left to itself does; `long` makes the first one too long."""

    def __init__(self, long=False):
        super().__init__()
        self.long = long

    def __call__(self, body, key, timeout):
        status, res, headers = super().__call__(body, key, timeout)
        if body["text"]["format"]["name"] == "edits":
            code = f'// more {self.n}\n$: s("hh*8").tone({500 + self.n})' + ("// " + "x" * 4000 if self.long and self.n == 1 else "")
            answer = {"edits": [{"note": f"add {self.n}", "changes": [{"layer": 99, "code": code}]}]}
            res["output"][0]["content"][0]["text"] = json.dumps(answer)
        return status, res, headers


def stream_of(tmp_path, post, code):
    engine = FakeEngine()
    writer = J.Judge(key="test", ledger=J.Ledger(tmp_path / "usage.jsonl", 5.0), post=post)
    s = S.Stream(engine, writer, tmp_path / "run", Direction(style="techno", updates=1.0), say=lambda line: None, sleep=lambda x: None)
    s.run(code, steps=1)
    return s, engine, [b["input"][-1]["content"][0]["text"] for b in post.bodies]


def test_an_edit_that_makes_the_program_too_large_is_written_again_and_never_repaired(tmp_path):
    s, engine, asks = stream_of(tmp_path / "a", post := Adder(long=True), OPENING)
    assert [b["text"]["format"]["name"] for b in post.bodies] == ["edits", "edits"], "the whole program is not sent back to be shortened"
    assert "characters in 3 layers; a program holds at most 3500 characters and 6 layers." in asks[0] and "was not played" not in asks[0]
    assert 'You just wrote the edit "add 1" and it was not played: the program would be' in asks[1] and "more than 4000" in asks[1]
    assert s.notes == ["add 2"] and "tone(502)" in engine.pushed[-1][0] and "xxxx" not in s.code

    six = OPENING + "".join(f'// more {i}\n$: s("hh*8").tone({600 + i})\n' for i in range(3))
    s, engine, asks = stream_of(tmp_path / "b", post := Adder(), six)
    assert "It has every layer it may have" in asks[0] and "the program would have 7 layers, more than 6" in asks[1]
    assert len(post.bodies) == 2 and s.notes == [] and len(engine.pushed) == 1, "a seventh layer twice: nothing changes, the music plays on"
    assert "7 layers" in s.last_failure and S.read_log(tmp_path / "b" / "run")[-1]["accepted"] is False


def test_a_session_that_is_over_the_limits_may_stay_as_large_while_it_is_told_to_shrink(tmp_path):
    seven = OPENING + "".join(f'// more {i}\n$: s("hh*8").tone({600 + i})\n' for i in range(4))
    assert "That is too much: this edit removes a layer" in S.room(seven) and "nearly full" in S.room("// x\n$: s(\"bd\")\n" + "//" + "y" * 3300)
    assert S.too_large(seven, seven) == [] and "8 layers, more than 7" in S.too_large(seven + '// one more\n$: s("bd")\n', seven)[0]
    s, engine, asks = stream_of(tmp_path, Writer(), seven)  # the edit rewrites layer 3: seven layers before and after
    assert s.notes == ["bass 1"] and "tone(401)" in engine.pushed[-1][0]


def test_cards_are_drawn_from_what_the_guide_leaves_out(tmp_path):
    from evercycle.probe import Card
    lib = {n: Card(n, [], set(), f"Does the thing that {n} does to a pattern.", "- `x` (number)", ex) for n, ex in {
        "aaa": ['s("bd").aaa(1)'], "bbb": ["nope()", 's("bd").bbb(2)'], "ccc": ["nope()"], "ddd": ['s("bd").ddd(4)'], "lpf": ['s("bd").lpf(400)'], "cpm": ["cpm(30)"]}.items()}
    deck = S.Deck(FakeEngine(), 2, lib, random.Random(1))
    assert {c.name for c in deck.pool} == {"aaa", "bbb", "ccc", "ddd"}, "the guide names lpf, and cpm is the tempo"
    drawn = deck.draw(OPENING) + deck.draw(OPENING)
    assert {c.name for c, _ in drawn[:3]} <= {"aaa", "bbb", "ddd"} and all("nope" not in e for _, e in drawn), "only examples that play"
    assert all(c.name != "aaa" for _ in range(6) for c, _ in deck.draw(OPENING + '$: s("bd").aaa(1)')), "nothing the program already uses"

    engine, post = FakeEngine(), Writer()
    writer = J.Judge(key="test", ledger=J.Ledger(tmp_path / "usage.jsonl", 5.0), post=post)
    s = S.Stream(engine, writer, tmp_path / "run", Direction(style="techno"), say=lambda line: None, sleep=lambda x: None, deck=deck)
    s.run(steps=1)
    ask = [b["input"][-1]["content"][0]["text"] for b in post.bodies if b["text"]["format"]["name"] == "edits"][0]
    rec = S.read_log(tmp_path / "run")[1]
    assert len(rec["cards"]) == 2 and all(f"- {n}: Does the thing" in ask for n in rec["cards"])
    s.shown = []
    assert "documentation" not in s._request(Direction(style="techno")), "without cards the request is what it was"


def test_a_long_chain_is_counted_and_the_writer_is_told_before_it_is_full():
    assert S.chain('// a (b)\n$: note("c2(3,8)").s("saw")\n  .every(2, x => x.fast(2).rev())\n  .gain(.5)') == 4, "not the calls inside a call, a string or a comment"
    short, long = '$: s("bd")' + ".gain(1)" * 18, '$: s("hh")' + ".gain(1)" * 24
    said = S.room(f"setcpm(30)\n\n{short}\n\n{long}")
    assert "Layer 2 chains 25 calls" in said and "Layer 1" not in said


def test_complexity_is_told_and_holds_only_the_layers_an_edit_touches():
    head, long, short = "setcpm(30)\n\n", '$: s("hh")' + ".gain(1)" * 13, '$: s("bd").gain(1)'
    before = f"{head}{long}\n\n{short}\n"
    said = S.room(before, 12)
    assert "at most 12 calls" in said and "Layer 1 chains 14 calls, which is over the limit" in said and "Layer 2" not in said
    assert S.room(before) == S.room(before, None) and "at most 12" not in S.room(before)
    assert S.too_long(before, before.replace(short, short + ".room(1)"), 12) == [], "the long layer was not touched"
    assert S.too_long(before, before.replace(long, long[:-8]), 12) == [], "13 calls are still over the limit and fewer than 14"
    assert "it had 14" in S.too_long(before, before.replace(long, long.replace("hh", "cp")), 12)[0], "as long as before"
    assert "layer 3 would chain 13 calls, more than 12" in S.too_long(before, before + "\n$: s(\"cp\")" + ".pan(1)" * 12, 12)[0]
    assert S.too_long(before, before + "\n$: s(\"cp\")" + ".pan(1)" * 12, None) == []


def test_touched_pairs_a_rewritten_layer_with_the_one_it_came_from():
    a, b, c = '$: s("bd*4").gain(1)', '$: note("c2 c3").s("sawtooth").lpf(400)', '$: s("hh*8").pan(0.3)'
    prog = lambda *layers: "setcpm(30)\n\n" + "\n\n".join(layers) + "\n"
    new = b.replace("400", "900")
    assert S.touched(prog(a, b, c), prog(a, new)) == [(2, new, b)], "one removed, one rewritten"
    assert S.touched(prog(a, b), prog(a, b, c)) == [(3, c, None)]


class Tuned:
    """A llama-server with an adapter: the tuned model writes edits that do not evaluate, the untuned one mends them."""

    spec, free, halted, strength = "llamacpp", True, False, 0.5

    def __init__(self, untuned_fails=0, tuned="nope"):
        self.asked, self.untuned_fails, self.tuned = [], untuned_fails, tuned

    def ask(self, kind, content, schema, instructions=None, prefix=None, strength=None):
        self.asked.append((kind, strength, content[0]["text"]))
        usage = {"usd": 0.0, "seconds": 1.0}
        if kind == "repair":
            return {"answer": {"code": OPENING.replace("tone(330)", "tone(999)")}, "usage": usage}
        fails = strength is None or self.untuned_fails > 0
        self.untuned_fails -= strength is not None
        if fails and self.tuned == "error":
            raise J.JudgeError("the answer was cut off at 3000 tokens")
        code = '// bass\n$: note("c2").tone(440)' + ((".gain(1)" * 12 if self.tuned == "long" else ".nope()") if fails else "")
        return {"answer": {"edits": [{"note": "bass", "changes": [{"layer": 3, "code": code}]}]}, "usage": usage}


def tuned_step(tmp_path, writer, **direction):
    engine = FakeEngine()
    s = S.Stream(engine, writer, tmp_path / "run", Direction(style="techno", updates=1.0, **direction), say=lambda line: None, sleep=lambda x: None)
    s.run(OPENING, steps=1)
    return s, S.read_log(tmp_path / "run")[1]


def test_a_refused_edit_goes_to_the_untuned_model_as_an_edit_before_any_repair(tmp_path):
    s, rec = tuned_step(tmp_path / "a", w := Tuned())
    assert [(k, x) for k, x, _ in w.asked] == [("edits", None), ("edits", 0.0)] and rec["accepted"] and "tone(440)" in s.code
    assert "nope is not a function" in w.asked[1][2] and "What you wrote:\n\n[3]" in w.asked[1][2] and "Write it again so that it plays" in w.asked[1][2]
    assert [t["by"] for t in rec["tries"]] == ["llamacpp adapter 0.5", "llamacpp untuned"] and rec["strength"] == 0.5
    assert ".nope()" in rec["tries"][0]["changes"][0]["code"] and rec["tries"][0]["failed"] and rec["tries"][1]["failed"] == []
    assert len(rec["sent_back"]) == 1 and w.asked[1][2] == rec["request"] + rec["tries"][1]["again"], "the log can rebuild what was asked"

    s, rec = tuned_step(tmp_path / "b", w := Tuned(untuned_fails=2))
    assert [(k, x) for k, x, _ in w.asked] == [("edits", None), ("edits", 0.0), ("edits", 0.0), ("repair", 0.0)] and rec["accepted"]
    assert rec["tries"][-1]["kind"] == "repair" and "tone(999)" in s.code


def test_an_edit_over_the_complexity_is_never_repaired_and_a_lost_answer_is_asked_for_again(tmp_path):
    s, rec = tuned_step(tmp_path / "a", w := Tuned(tuned="long"), complexity=10)
    assert "at most 10 calls" in w.asked[0][2] and "with fewer calls in that layer" in w.asked[1][2] and rec["accepted"] and rec["direction"]["complexity"] == 10
    s, rec = tuned_step(tmp_path / "b", w := Tuned(tuned="long", untuned_fails=9), complexity=10)
    assert [k for k, _, _ in w.asked] == ["edits"] * 3 and not rec["accepted"] and "14 calls" in rec["failed"][0]
    s, rec = tuned_step(tmp_path / "c", w := Tuned(tuned="error"))
    assert [x for _, x, _ in w.asked] == [None, 0.0] and rec["accepted"] and "cut off" in rec["tries"][0]["failed"][0] and "You just wrote" not in w.asked[1][2]


def test_the_adapter_can_be_left_to_mend_its_own_edits(tmp_path):
    engine, w = FakeEngine(), Tuned()
    s = S.Stream(engine, w, tmp_path / "run", Direction(style="techno", updates=1.0), say=lambda line: None, sleep=lambda x: None, mender="self")
    s.run(OPENING, steps=1)
    assert {x for _, x, _ in w.asked} == {None} and [k for k, _, _ in w.asked] == ["edits"] * 3 + ["repair"], "the adapter is never switched off"
    assert {t["by"] for t in S.read_log(tmp_path / "run")[1]["tries"]} == {"llamacpp adapter 0.5"}


def test_a_failed_call_of_the_llama_server_does_not_end_a_set(tmp_path):
    from evercycle.llamacpp import LlamaCpp

    cut = lambda url, body, timeout: (200, {"choices": [{"finish_reason": "length", "message": {"content": "{"}}]})
    s = S.Stream(FakeEngine(), LlamaCpp(post=cut), tmp_path / "run", Direction(style="techno", updates=1.0), say=(said := []).append, sleep=lambda x: None)
    s.run(OPENING, steps=2)
    assert sum("call failed" in line for line in said) == 2 and (tmp_path / "run" / "final.js").exists()
