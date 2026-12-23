"""The Astra loop without the network and without the engine: a fake engine renders a tone per
layer, a fake API writes edits and prefers the highest pitch it is played."""

import base64
import json
import re

import numpy as np
import pytest

pytest.importorskip("pyloudnorm")

from evercycle import audio as A  # noqa: E402
from evercycle import evolve as E  # noqa: E402
from evercycle import judge as J  # noqa: E402

SR = E.RENDER_SR
SOUNDS = [{"name": "sawtooth", "kind": "synth", "n": 1}, {"name": "bd", "kind": "sample", "n": 8, "tag": "drum-machines"},
          {"name": "rolandtr909_bd", "kind": "sample", "n": 4, "tag": "drum-machines"}, {"name": "rolandtr909_hh", "kind": "sample", "n": 4, "tag": "drum-machines"},
          {"name": "breaks165", "kind": "sample", "n": 1, "tag": "pack:dirt"}, {"name": "fconga", "kind": "sample", "n": 0, "tag": "pack:fox"}]
OPENING = 'setcpm(120/4)\n// kick\n$: s("bd*4").tone(110)\n// hats\n$: s("hh*8").tone(220)\n// bass\n$: note("c2").tone(330)\n'


class FakeEngine:
    """Every layer sounds as the sine its `.tone(hz)` names; `nope` does not evaluate, `zzz` is an unknown sound."""

    def __init__(self):
        self.pushed, self.live = [], {}

    def sounds(self):
        return SOUNDS

    def controls(self):
        return dict(self.live)

    def push(self, code, quantize=4, note=None):
        self.pushed.append((code, quantize, note))

    def events(self, code, cycles=4, start=0):
        if "nope" in code:
            return {"ok": False, "stage": "eval", "error": "nope is not a function"}
        haps = [{"b": c + i / 4, "e": c + i / 4 + 0.25, "s": "bd"} for c in range(cycles) for i in range(4)]
        return {"ok": True, "cps": 0.5, "haps": haps, "unknownSounds": ["zzz"] if "zzz" in code else [], "invalidEvents": []}

    def render(self, code, cycles=4, start=0, sample_rate=SR, **kw):
        t = np.arange(int(0.25 * cycles * sample_rate)) / sample_rate
        tones = [float(hz) for hz in re.findall(r"\.tone\((\d+)\)", code)]
        x = sum(0.2 / len(tones) * np.sin(2 * np.pi * hz * t) for hz in tones)
        return {"ok": True, "wav": J.wav_bytes(np.repeat(x[:, None], 2, axis=1).astype(np.float32), sample_rate), "failedEvents": 0, "failures": []}


def crossings(x: np.ndarray) -> int:
    return int(np.sum(np.diff(np.sign(x[:, 0])) != 0))


class FakeAstra:
    """Answers by the name of the schema. As a writer it raises the tone of layer 3 by a different
    amount in each edit; as a listener it scores each clip by its pitch."""

    def __init__(self, edits=None, verdict="better"):
        self.bodies, self.edits, self.verdict = [], edits, verdict

    def __call__(self, body, key, timeout):
        self.bodies.append(body)
        kind = body["text"]["format"]["name"]
        usage = {"input_tokens": 3000, "input_tokens_details": {"cached_tokens": 2400, "cache_write_tokens": 0}, "output_tokens": 400}
        if kind == "program":
            answer = {"note": "three tones", "key": "C:minor", "code": OPENING}
        elif kind == "repair":
            answer = {"code": OPENING}
        elif kind == "edits":
            text = body["input"][-1]["content"][0]["text"]
            k = int(re.search(r"Write (\d+) edits", text)[1])
            base = 400 + 1000 * sum(b["text"]["format"]["name"] == "edits" for b in self.bodies)
            answer = {"edits": self.edits or [{"note": f"bass tone to {base + 100 * i}", "changes": [{"layer": 3, "code": f'// bass\n$: note("c2").tone({base + 100 * i})'}]}
                                              for i in range(k)]}
        else:
            clips = [A.decode_wav(base64.b64decode(p["audio_url"].split(",", 1)[1]))[0] for p in body["input"][0]["content"] if p["type"] == "input_audio"]
            labels = list(body["text"]["format"]["schema"]["properties"]["candidates"]["properties"])
            assert len(clips) == len(labels) + 1 and all(c.shape[1] == 1 for c in clips), "now and every candidate, in mono"
            axes = [k for k, v in body["text"]["format"]["schema"]["properties"]["candidates"]["properties"][labels[0]]["properties"].items() if v.get("type") == "integer"]
            pitch = {label: crossings(c) for label, c in zip(labels, clips[1:])}
            order = sorted(labels, key=lambda label: -pitch[label])
            score = {label: 9 - order.index(label) for label in labels}
            answer = {"now": {"heard": "three sines", "problems": ["static"], **{a: 4 for a in axes if a != "follows"}, "overall": 4},
                      "candidates": {label: {"heard": f"a tone of {pitch[label]} crossings", **{a: score[label] for a in axes}, "vs_now": self.verdict} for label in labels},
                      "ranking": order, "best": order[0], "reason": "the highest", "advice": "give the bass an envelope"}
        out = [{"type": "message", "content": [{"type": "output_text", "text": json.dumps(answer)}]}]
        return 200, {"status": "completed", "output": out, "usage": usage}, {}


def evolution(tmp_path, post, engine=None, budget=5.0, **kw):
    ledger = J.Ledger(tmp_path / "usage.jsonl", budget)
    writer, listener = (J.Judge(key="test", ledger=ledger, post=post) for _ in range(2))
    cfg = kw.pop("cfg", E.Config(iterations=2, seed=1))
    return E.Evolution(engine or FakeEngine(), writer, listener, tmp_path / "run" / "01-techno", kw.pop("direction", E.Direction(style="techno")), cfg,
                       say=lambda line: None, **kw)


def steps(ev):
    return [json.loads(line) for line in (ev.out / "steps.jsonl").read_text().splitlines()]


# ---------------------------------------------------------------------------------------- pieces


def test_apply_replaces_adds_and_removes_layers():
    code = E.tidy(OPENING)
    assert E.numbered(code).startswith("[0]\nsetcpm(120/4)\n\n[1]\n// kick\n$: s(\"bd*4\")")
    new = E.apply(code, [{"layer": 2, "code": "// hats\n$: s(\"hh*16\").tone(880)"}])
    assert ".tone(880)" in new and new.count("$:") == 3
    prefix, fill, suffix, kind = E.hole(code, new)
    assert prefix + fill + suffix == new and kind == "layer" and fill.startswith("$: s(\"hh*16\")") and prefix.endswith("// hats\n")
    both = E.apply(code, [{"layer": 9, "code": "// lead\n$: note(\"c4\").tone(990)"}, {"layer": 1, "code": ""}, {"layer": 0, "code": "setcpm(130/4)"}])
    assert both.startswith("setcpm(130/4)\n\n// hats") and both.rstrip().endswith(".tone(990)") and both.count("$:") == 3
    assert E.hole(code, both) is None, "more than one layer changed"
    for bad in ([], [{"layer": 0, "code": ""}], [{"layer": 7, "code": ""}], [{"layer": 1, "code": 's("bd")'}], [{"layer": 1, "code": '// kick\n$: s("bd*4").tone(110)'}],
                [{"layer": 1, "code": ""}, {"layer": 2, "code": ""}, {"layer": 3, "code": ""}], [{"layer": 2, "code": "$: a"}, {"layer": 2, "code": "$: b"}]):
        with pytest.raises(ValueError):
            E.apply(code, bad)


def test_tidy_puts_shared_values_first():
    assert E.tidy('```js\nsetcpm(30)\n$: s("bd")\nconst k = "c"\n$: note(k)\n```') == 'setcpm(30)\n\nconst k = "c"\n\n$: s("bd")\n\n$: note(k)\n'


def test_palette_names_only_what_the_engine_has():
    text = E.palette(SOUNDS)
    assert "RolandTR909: bd hh" in text and "breaks165" in text and "bd(8)" in text
    assert "RolandTR808" not in text and "fconga" not in text and "supersaw" not in text
    assert E.guide(SOUNDS).endswith(text + "\n") and "{" not in E.guide(SOUNDS).split("SOUNDS")[0].replace("${}", "")


def test_direction_takes_controls():
    d = E.Direction(style="techno").updated({"instruction": " open the filter ", "energy": 3, "change": "x", "style": "", "volume": 11})
    assert (d.style, d.instruction, d.energy, d.change) == (None, "open the filter", 1.0, 0.5) and d.asks
    assert not E.Direction(style="house").asks and "120-126 bpm" in E.Direction(style="house").style_line()
    assert "one number" in E.Direction(change=0.1).edit_size() and "two layers" in E.Direction(change=0.7).edit_size()


def test_new_styles_reach_writer_and_listener(tmp_path):
    lofi, ambient = E.Direction(style="LoFi", mood="dusty"), E.Direction(style="ambient")
    assert lofi.style_line().startswith("LoFi, dusty (lo-fi hip hop at 70-90 bpm") and "no drum beat" in ambient.style_line()
    assert "no drum beat by design" in ambient.for_listener() and "by design" not in lofi.for_listener()
    assert {"ambient", "lo-fi", "synthwave"} <= {b["style"] for b in E.BRIEFS} and set(E.LISTENING) <= set(E.STYLES)
    assert "84-118 bpm, 1980s" in E.Direction(style="retrowave").style_line()
    from evercycle.critics import STYLE_PROMPTS

    assert set(E.STYLES) - set(STYLE_PROMPTS) <= {"trance", "house", "edm"}, "a new style gets a prompt for the text-audio critic too"
    astra = FakeAstra()
    evolution(tmp_path, astra, direction=ambient, cfg=E.Config(iterations=1, seed=1)).run()
    opening = astra.bodies[0]["input"][1]["content"][0]["text"]
    assert "a pad or drone" in opening and "drums, a bass" not in opening and "Style: ambient (60-90 bpm" in opening
    pick = [b for b in astra.bodies if b["text"]["format"]["name"] == "pick"][0]
    assert "no drum beat by design" in pick["input"][0]["content"][-1]["text"]


def test_weights_choose_among_measures():
    a = {"overall": 8, "follows": 2, "mix": 10, "heard": "x"}
    assert E.weighted(a, {"overall": 1, "follows": 1}) == 5 and E.weighted(a, {"overall": 1, "follows": 0, "style_fit": 5}) == 8
    assert E.weighted({}, E.WEIGHTS) == 0.0


def test_pick_schema_is_strict():
    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "object":
                assert node["additionalProperties"] is False and sorted(node["required"]) == sorted(node["properties"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    s = E.pick_schema(["c1", "c2"], style=True, follows=True)
    walk(s)
    walk(E.EDITS_SCHEMA)
    assert "follows" in s["properties"]["candidates"]["properties"]["c1"]["properties"] and "follows" not in s["properties"]["now"]["properties"]
    assert "follows" not in E.pick_schema(["c1"], True, False)["properties"]["candidates"]["properties"]["c1"]["properties"]


# ------------------------------------------------------------------------------------------ the loop


def test_loop_keeps_what_the_listener_prefers(tmp_path):
    astra = FakeAstra()
    ev = evolution(tmp_path, astra)
    summary = ev.run()
    assert summary["stopped"] is None and len(summary["states"]) == 3 and summary["key"] == "C:minor"
    recs = steps(ev)
    assert [r["step"] for r in recs] == [0, 1, 2]
    for rec in recs[1:]:
        tones = {c["i"]: int(re.search(r"tone\((\d+)\)\n$", c["code"])[1]) for c in rec["candidates"]}
        best = max(tones, key=tones.get)
        assert [c["i"] for c in rec["candidates"] if c["chosen"]] == [best], "the highest tone, wherever it was played"
        assert rec["valid"] == 4 and rec["accepted"] and rec["code"] == rec["candidates"][best]["code"]
        assert sorted(c["label"] for c in rec["candidates"]) == ["c1", "c2", "c3", "c4"]
        for c in rec["candidates"]:
            assert "".join(c["hole"][:3]) == c["code"] and c["score"]["ok"] and c["astra"]["vs_now"] == "better"
    assert recs[2]["prev_code"] == recs[1]["code"]
    assert [c["label"] for c in recs[1]["candidates"]] != ["c1", "c2", "c3", "c4"], "the order is shuffled"
    # the writer: no top-level instructions, the guide as a cached developer message, then the request
    first = astra.bodies[0]
    assert "instructions" not in first and first["input"][0]["role"] == "developer"
    assert first["input"][0]["content"][0]["prompt_cache_breakpoint"] == {"mode": "explicit"} and "SOUNDS" in first["input"][0]["content"][0]["text"]
    assert all(b["input"][0]["content"][0]["text"] == first["input"][0]["content"][0]["text"] for b in astra.bodies if b["text"]["format"]["name"] != "pick")
    second = [b for b in astra.bodies if b["text"]["format"]["name"] == "edits"][1]["input"][1]["content"][0]["text"]
    assert "[3]\n// bass" in second and "Edits kept so far: 1. bass tone to 1700." in second
    assert "tried in the last step, heard and not kept (better than before): bass tone to 1400" in second
    assert "give the bass an envelope" in second and "Problems: static" not in second
    # the listener: the rubric, audio at one loudness, the style and no instruction to follow
    pick = [b for b in astra.bodies if b["text"]["format"]["name"] == "pick"][0]
    assert pick["instructions"] == J.INSTRUCTIONS and "follows" not in json.dumps(pick["text"]["format"]["schema"])
    assert "Style of the set: techno (126-140 bpm" in pick["input"][0]["content"][-1]["text"]
    for name in ("state-00.js", "state-02.wav", "final.js", "final.wav", "evolution.wav", "summary.json", "step-01-cand-0.wav"):
        assert (ev.out / name).exists(), name
    x, sr = A.decode_wav((ev.out / "evolution.wav").read_bytes())
    assert abs(len(x) / sr - (3 * 2.0 + 2 * E.GAP_S)) < 0.01
    page = E.report(ev.out.parent).read_text()
    assert "01-techno/final.wav" in page and "bass tone to 1700" in page and "8 of 8 edits passed" in (ev.out.parent / "README.md").read_text()
    assert round(sum(r["usd"] for r in ev.writer.ledger.rows()), 4) == round(summary["usd"], 4) > 0


def test_rejected_edits_are_not_heard_and_the_writer_is_told(tmp_path):
    edits = [{"note": "broken", "changes": [{"layer": 1, "code": "// kick\n$: s(\"bd\").nope().tone(500)"}]},
             {"note": "unknown sound", "changes": [{"layer": 2, "code": "// hats\n$: s(\"zzz\").tone(600)"}]},
             {"note": "nothing", "changes": [{"layer": 5, "code": ""}]},
             {"note": "fine", "changes": [{"layer": 3, "code": "// bass\n$: note(\"c2\").tone(700)"}]},
             {"note": "also fine", "changes": [{"layer": 4, "code": "// lead\n$: note(\"c5\").tone(900)"}]}]
    astra = FakeAstra(edits=edits)
    ev = evolution(tmp_path, astra, cfg=E.Config(iterations=1, candidates=5, seed=3))
    ev.run()
    rec = steps(ev)[1]
    assert rec["proposals"] == 5 and rec["valid"] == 2 and rec["note"] == "also fine"
    failed = {c["note"]: c["failed"] for c in rec["candidates"] if c["failed"]}
    assert "eval: nope is not a function" in failed["broken"][0] and "unknown sounds: zzz" in failed["unknown sound"][0] and "no layer 5" in failed["nothing"][0]
    assert all(c["astra"] is None and not c["score"]["ok"] for c in rec["candidates"] if c["failed"])
    assert len([b for b in astra.bodies if b["text"]["format"]["name"] == "edits"]) == 1, "two candidates are enough to choose from"
    assert ev.last["tried"][0] == {"note": "broken", "fate": "rejected by the engine", "why": "eval: nope is not a function"}


def test_an_edit_nobody_could_hear_is_not_a_candidate(tmp_path):
    edits = [{"note": "another note name, the same sound", "changes": [{"layer": 3, "code": "// bass\n$: note(\"c3\").tone(330)"}]},
             {"note": "a new tone", "changes": [{"layer": 3, "code": "// bass\n$: note(\"c2\").tone(700)"}]},
             {"note": "a lead", "changes": [{"layer": 4, "code": "// lead\n$: note(\"c5\").tone(900)"}]}]
    astra = FakeAstra(edits=edits)
    ev = evolution(tmp_path, astra, cfg=E.Config(iterations=2, candidates=3, seed=3))
    ev.run()
    recs = steps(ev)
    silent = recs[1]["candidates"][0]
    assert silent["failed"][0].startswith("no audible change: it moved the sound by 0.000") and silent["astra"] is None and silent["moved"] == 0.0
    assert recs[1]["valid"] == 2 and all(c["moved"] > ev.floor for c in recs[1]["candidates"][1:])
    kept = next(c for c in recs[1]["candidates"] if c["chosen"])
    assert recs[1]["moved"] == {"step": kept["moved"], "from_opening": kept["moved"]}
    # the writer cannot hear: the next request carries what was measured and what is asked
    ask = [b["input"][1]["content"][0]["text"] for b in astra.bodies if b["text"]["format"]["name"] == "edits"][1]
    assert f"How far each kept edit moved the sound (the share of the loudness map over time and frequency that changed): {kept['moved']:.3f}; the set is now" in ask
    assert "rejected by the engine: another note name, the same sound (no audible change" in ask and "heard and not kept (better than before): a new tone (moved the sound by 0." in ask
    assert "should move the sound by 0.050 or more, and an edit under 0.005 is thrown away unheard" in ask and "An edit may remove a layer" in ask
    summary = json.loads((ev.out / "summary.json").read_text())
    assert summary["states"][0]["from_opening"] == 0.0 and summary["states"][1]["moved"] == round(kept["moved"], 4)
    assert "Distance travelled: a kept edit moved the sound by" in (E.report(ev.out.parent).parent / "README.md").read_text()


def test_the_same_is_not_kept_while_another_is_better(tmp_path):
    class Lukewarm(FakeAstra):
        """Scores the highest tone best and calls it the same as before; the others are better."""

        def __call__(self, body, key, timeout):
            status, res, headers = super().__call__(body, key, timeout)
            if body["text"]["format"]["name"] == "pick":
                answer = json.loads(res["output"][0]["content"][0]["text"])
                for label, c in answer["candidates"].items():
                    c["vs_now"] = "same" if label == answer["best"] else self.verdict
                res["output"][0]["content"][0]["text"] = json.dumps(answer)
            return status, res, headers

    ev = evolution(tmp_path, Lukewarm(), cfg=E.Config(iterations=1, seed=1))
    ev.run()
    rec = steps(ev)[1]
    tones = sorted(rec["candidates"], key=lambda c: -c["astra_score"])
    assert tones[0]["astra"]["vs_now"] == "same" and not tones[0]["chosen"] and tones[1]["chosen"] and tones[1]["astra"]["vs_now"] == "better"
    ev = evolution(tmp_path / "all-same", FakeAstra(verdict="same"), cfg=E.Config(iterations=1, seed=1))
    ev.run()
    rec = steps(ev)[1]
    assert rec["accepted"] and max(rec["candidates"], key=lambda c: c["astra_score"])["chosen"], "with nothing better, the best of the same still moves the set on"


def test_too_few_candidates_are_asked_for_again(tmp_path):
    class Once(FakeAstra):
        def __call__(self, body, key, timeout):
            n = sum(b["text"]["format"]["name"] == "edits" for b in self.bodies)
            self.edits = [{"note": "broken", "changes": [{"layer": 1, "code": "$: nope()"}]}] * 4 if n == 0 else None
            return super().__call__(body, key, timeout)

    astra = Once()
    ev = evolution(tmp_path, astra, cfg=E.Config(iterations=1, seed=3))
    ev.run()
    rec = steps(ev)[1]
    asks = [b["input"][1]["content"][0]["text"] for b in astra.bodies if b["text"]["format"]["name"] == "edits"]
    assert len(asks) == 2 and "These edits were just rejected" in asks[1] and "Write 4 edits" in asks[1]
    assert "- broken: eval: nope is not a function" in asks[1] and "the same program as another candidate" in asks[1]
    assert rec["proposals"] == 8 and rec["valid"] == 4 and rec["accepted"]


def test_script_and_live_controls_reach_writer_and_listener(tmp_path):
    astra, engine = FakeAstra(), FakeEngine()
    ev = evolution(tmp_path, astra, engine=engine, live=True, script={"2": {"instruction": "drop the hats", "energy": 0.2, "change": 0.9}})
    assert not ev.direction(1).asks and ev.direction(2).instruction == "drop the hats"
    engine.live = {"style": "acid trance", "change": 0.1}
    d = ev.direction(2)
    assert (d.style, d.instruction, d.energy, d.change) == ("acid trance", "drop the hats", 0.2, 0.1), "the player's controls lie over the script"
    engine.live = {}
    ev.run()
    asks = [b["input"][1]["content"][0]["text"] for b in astra.bodies if b["text"]["format"]["name"] == "edits"]
    assert "drop the hats" not in asks[0] and 'above everything else: "drop the hats"' in asks[1] and "Energy asked for: 0.20" in asks[1] and "large:" in asks[1]
    picks = [b for b in astra.bodies if b["text"]["format"]["name"] == "pick"]
    assert "follows" not in json.dumps(picks[0]["text"]["format"]["schema"]) and "follows" in picks[1]["text"]["format"]["schema"]["properties"]["candidates"]["properties"]["c1"]["properties"]
    assert '"drop the hats"' in picks[1]["input"][0]["content"][-1]["text"]
    assert [q for _, q, _ in engine.pushed] == [0, 4, 4] and engine.pushed[-1][0] == (ev.out / "final.js").read_text()


def test_elitist_keeps_the_playing_version(tmp_path):
    ev = evolution(tmp_path, FakeAstra(verdict="worse"), cfg=E.Config(iterations=1, elitist=True, seed=1))
    summary = ev.run()
    rec = steps(ev)[1]
    assert len(summary["states"]) == 1 and not rec["accepted"] and rec["code"] == rec["prev_code"] and not any(c["chosen"] for c in rec["candidates"])
    assert summary["states"][0]["said"]["advice"] == "give the bass an envelope"


def test_updates_owe_a_change_every_other_step(tmp_path):
    engine = FakeEngine()
    engine.live = {"updates": 0.5}  # read from the player: every second step must end in a change
    ev = evolution(tmp_path, FakeAstra(verdict="worse"), engine=engine, cfg=E.Config(iterations=4, seed=1), live=True)
    ev.run()
    recs = steps(ev)[1:]
    assert [r["accepted"] for r in recs] == [False, True, False, True] and all(r["updates"] == 0.5 for r in recs)
    engine.live = {"updates": 0}
    assert [E.Direction().updated({"complexity": v}).complexity for v in (12.0, 3, 99, "x", True, None)] == [12, 5, 25, None, None, None]
    assert E.Direction().updated(engine.live).updates == 0.0 and E.Direction().updated({"updates": 7}).updates == 1.0


def test_budget_stops_the_example_and_keeps_what_exists(tmp_path):
    ev = evolution(tmp_path, FakeAstra(), budget=0.16)  # the opening fits; what is left cannot cover the most the next call may cost
    summary = ev.run()
    assert "budget" in summary["stopped"] and len(summary["states"]) == 1 and (ev.out / "final.js").exists()
    assert len(ev.writer.ledger.rows()) == 1, "the refused call was never sent" 


def test_expected_cost_counts_every_call(tmp_path):
    ledger = J.Ledger(tmp_path / "usage.jsonl", 5.0)
    j = J.Judge(key="test", ledger=ledger)
    est = E.expected(j, j, E.guide(SOUNDS), E.Config(iterations=3), examples=10)
    assert est["calls"] == 70 and 0.05 < est["example"] < 1.0 and est["total"] > 10 * est["example"] > 0
