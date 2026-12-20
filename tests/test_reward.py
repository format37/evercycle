import random

import numpy as np
import pytest

from evercycle import audio as A
from evercycle import reward as R
from evercycle.engine import EngineError, EngineProcess
from evercycle.features import estimate_key, symbolic
from evercycle.loop import SEED_CODE, Config, Session
from evercycle.propose import InfillProposer, RuleProposer


def hap(b, e, **kw):
    return {"b": b, "e": e, **kw}


def test_band():
    assert R.band(5, 2, 8, 4) == 1.0
    assert R.band(10, 2, 8, 4) == 0.5
    assert R.band(-10, 2, 8, 4) == 0.0


def test_key_estimate_c_minor():
    pc = np.zeros(12)
    for p, w in [(0, 4), (3, 2), (7, 3), (10, 1), (5, 1), (8, 1), (2, 1)]:
        pc[p] = w
    key, strength, inside = estimate_key(pc)
    assert key == "C:minor" and strength > 0.7 and inside == 1.0


def test_symbolic_features():
    haps = []
    for c in range(2):
        haps += [hap(c + i / 4, c + i / 4 + 0.25, s="bd") for i in range(4)]
        haps += [hap(c + i / 8, c + i / 8 + 0.125, s="hh") for i in range(8)]
        haps += [hap(c, c + 0.5, s="sawtooth", midi=36), hap(c + 0.5, c + 1, s="sawtooth", midi=43)]
    f = symbolic(haps, cps=0.5, cycles=2)
    assert f["events_per_cycle"] == 14 and f["voices"] == 3 and f["bass"] is True
    assert f["grid_fit"] == 1.0 and f["cycle_variation"] == 0.0 and f["bpm"] == 120
    assert f["polyphony_max"] == 3
    assert symbolic([], 0.5, 2)["events"] == 0


def test_audio_measures_and_loudness_map():
    sr = 44100
    t = np.arange(sr * 2) / sr
    tone = (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    x = np.stack([tone, tone], axis=1)
    m = A.measure(x, sr)
    assert -14 < m["rms_db"] < -13 and m["clip_frac"] == 0 and m["silence_frac"] == 0 and 150 < m["centroid_hz"] < 400
    assert A.measure(np.ones((sr, 2), dtype=np.float32), sr)["clip_frac"] == 1.0
    assert A.measure(np.zeros((sr, 2), dtype=np.float32), sr)["silence_frac"] == 1.0
    bright = np.stack([np.sin(2 * np.pi * 5000 * t)] * 2, axis=1).astype(np.float32)
    assert A.distance(A.profile(x, sr), A.profile(x * 0.1, sr)) < 1e-3  # level-independent
    assert A.distance(A.profile(x, sr), A.profile(bright, sr)) > 0.02


def test_gates_and_score_without_engine():
    bad = R.Rendered("x", False, "boom", "eval")
    assert R.score(bad).total == R.GATE_PENALTY
    sym = symbolic([hap(i / 8, i / 8 + 0.1, s="bd") for i in range(16)], 0.5, 2)
    ok = R.Rendered("$: s(\"bd*8\")\n", True, cps=0.5, cycles=2, sym=sym, n_layers=1)
    assert R.score(ok).ok
    unknown = R.Rendered("$: s(\"zz\")\n", True, cps=0.5, cycles=2, sym=sym, n_layers=1, unknown_sounds=["zz"])
    assert not R.score(unknown).ok
    assert R.edit_ratio("a\nb\nc\n", "a\nb\nc\n") == 0.0 and R.edit_ratio("a\nb\n", "x\ny\n") == 1.0


def test_rule_proposer_is_deterministic_and_changes_code():
    a = RuleProposer(seed=3).propose(SEED_CODE, 6, hint="vary", key="C:minor")
    b = RuleProposer(seed=3).propose(SEED_CODE, 6, hint="vary", key="C:minor")
    assert [p.code for p in a] == [p.code for p in b] and len(a) >= 4
    assert all(p.code != SEED_CODE for p in a)
    assert all(p.op == "add" for p in RuleProposer(seed=1).propose(SEED_CODE, 3, hint="grow") if p.op != "vary")


def test_infill_proposer_splices_model_output():
    seen = []

    def fake_infill(prefix, suffix, n):
        seen.append((prefix, suffix))
        return ['$: s("cp*2")'] * n

    grown = InfillProposer(fake_infill, seed=0).propose(SEED_CODE, 2, hint="grow", tags={"key": "C:minor"})
    prefix, suffix = seen[-1]
    assert prefix.startswith("// @key C:minor\n// @intent grow\n" + SEED_CODE) and suffix == ""
    role = prefix.rstrip("\n").splitlines()[-1]  # the controller's hint for the new layer
    assert role.startswith("// ")
    assert grown[0].op == "add" and grown[0].code == SEED_CODE + f"\n{role}\n" + '$: s("cp*2")\n'
    assert "@key" not in grown[0].code  # the tag header is for the model only

    class Model:
        def infill(self, prefix, suffix, n, kind="layer"):
            return {"layer": ['$: s("cp*2")'], "string": ["cp*2"], "chain": [".room(0.9)"]}[kind] * n

        def vary(self, prefix, old, suffix, n, strength=0.5, kind="layer"):
            return [old.rstrip("\n") + ".room(0.9)\n"] * n

    for seed in range(8):
        for p in InfillProposer(Model(), seed=seed).propose(SEED_CODE, 4, hint="vary"):
            assert p.op in ("vary", "rewrite") and p.code != SEED_CODE
            assert p.code.count("$:") == 3 and p.code.startswith("setcpm(126/4)")
            assert ("cp*2" in p.code) or (".room(0.9)" in p.code)
    dropped = InfillProposer(Model(), seed=0).propose(SEED_CODE, 2, hint="shrink")
    assert all(p.op == "drop" and p.code.count("$:") == 2 for p in dropped)


def test_styles_have_one_spelling_and_seeds():
    from evercycle.critics import beatless, canonical_style, style_prompt
    from evercycle.loop import seed_for

    assert canonical_style(" LoFi ") == "lo-fi" and canonical_style("Lo-Fi  Hip Hop") == "lo-fi" and canonical_style("DnB") == "drum and bass"
    assert canonical_style("Dark Minimal Techno") == "dark minimal techno" and canonical_style("") is None
    assert canonical_style("Retrowave") == "synthwave" and "1980s" in style_prompt("outrun") and any(m in seed_for("Synthwave", random.Random(0)) for m in ("LinnDrum", "OberheimDMX"))
    assert "vinyl crackle" in style_prompt("lofi") and "no drums" in style_prompt("Ambient") and style_prompt("polka") == "polka"
    assert beatless("Ambient") and not beatless("lo-fi") and not beatless(None)
    assert "setcpm(80/4)" in seed_for("lofi", random.Random(0)) or "setcpm(72/4)" in seed_for("lofi", random.Random(0))
    assert "// pad" in seed_for("ambient") and "bd" not in seed_for("ambient")
    assert seed_for("polka") == SEED_CODE


def test_a_beatless_style_gets_no_drum_layer():
    from evercycle.propose import DRUM_ROLES, missing_roles

    ambient = 'setcpm(70/4)\n\n// pad\n$: note("c3").s("sawtooth")\n\n// drone\n$: note("c2").s("sine")\n'
    assert not DRUM_ROLES & set(missing_roles(ambient, "ambient")) and "kick" in missing_roles(ambient, "techno") and "kick" in missing_roles(ambient)
    full = ambient + "".join(f"\n// {r}\n$: note(\"c4\")\n" for r in ("bass", "lead", "chord stab", "arpeggio", "texture"))
    assert missing_roles(full, "ambient") and not DRUM_ROLES & set(missing_roles(full, "ambient")), "with every role taken, any role but drums"
    asked = []

    def fake_infill(prefix, suffix, n):
        asked.append(prefix.rstrip("\n").splitlines()[-1])
        return ['$: note("e4").s("triangle")\n'] * n

    for seed in range(10):
        InfillProposer(fake_infill, seed=seed).propose(ambient, 4, hint="grow", tags={"style": "Ambient"})
        for p in RuleProposer(seed=seed).propose(ambient, 4, hint="grow", tags={"style": "ambient"}):
            assert p.op != "add" or p.note in ("add bass", "add lead", "add pad"), p.note
    assert asked and not {a.removeprefix("// ") for a in asked} & DRUM_ROLES
    assert any(p.note.startswith("add ") and p.note[4:] not in ("bass", "lead", "pad") for seed in range(10)
               for p in RuleProposer(seed=seed).propose(ambient, 4, hint="grow", tags={"style": "techno"})), "a dance style still gets drums"


def free_port() -> int:
    """A port nobody listens on: a fixed one collides with whatever else runs on the machine."""
    import socket

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def engine():
    try:
        with EngineProcess(port=free_port(), pages=2) as client:
            yield client
    except (EngineError, FileNotFoundError) as err:
        pytest.skip(f"engine unavailable: {err}")


def test_measure_and_score_with_engine(engine):
    r = R.measure(engine, SEED_CODE, cycles=2)
    assert r.ok and r.n_layers == 3 and r.sym["key"].startswith("C") and r.audio["rms_db"] > -40
    s = R.score(r)
    assert s.ok and 0.3 < s.total <= 1.0 and {"health", "quality"} <= set(s.terms)
    assert not R.score(R.measure(engine, '$: s("definitely_not_a_sound")', cycles=2)).ok
    assert not R.score(R.measure(engine, "fetch('http://example.com')", cycles=2)).ok


def test_every_seed_passes_the_gates(engine):
    from evercycle.loop import SEEDS_DIR

    seeds = sorted(SEEDS_DIR.glob("*.js"))
    assert {f.name.rsplit("-", 1)[0] for f in seeds} >= {"techno", "electro", "drum-and-bass", "ambient", "lo-fi", "synthwave"}
    for f in seeds:
        assert R.gates(R.measure(engine, f.read_text(), cycles=2)) == [], f.name


def test_session_runs_and_logs(engine, tmp_path):
    session = Session(engine, RuleProposer(seed=5), Config(candidates=4, render_top=2, render_cycles=2, seed=5), tmp_path)
    for _ in range(4):
        session.step()
    lines = (tmp_path / "steps.jsonl").read_text().splitlines()
    assert len(lines) == 4
    assert engine.check(session.current.code)["ok"]


def test_a_listening_model_can_choose_and_never_steps_down(engine, tmp_path):
    """select="enjoyment": the candidate the observer enjoys most is kept, and only when it is not below what plays."""
    def brightness(x, sr, prompt):  # stands in for Audiobox: it likes treble
        return {"CE": 5.0 + A.measure(x, sr)["centroid_hz"] / 1000.0}

    cfg = Config(candidates=4, render_top=3, render_cycles=2, seed=5, select="enjoyment")
    session = Session(engine, RuleProposer(seed=5), cfg, tmp_path, observers={"aesthetics": brightness})
    level = [session.current.observed["aesthetics"]["CE"]]
    for _ in range(6):
        rec = session.step()
        level.append(session.current.observed["aesthetics"]["CE"])
        heard = [c["observed"]["aesthetics"]["CE"] for c in rec["candidates"] if c["score"]["ok"] and c["score"].get("audible") and c.get("observed")]
        if rec["accepted"]:
            assert level[-1] == max(heard) and level[-1] >= level[-2]
        else:
            assert level[-1] == level[-2] and all(h < level[-2] for h in heard), "nothing as good was on offer"
    assert level == sorted(level) and level[-1] > level[0], "it only ever went up, and it did go up"


def test_in_key_reads_named_keys():
    from evercycle.features import in_key

    c_major_triad = [1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0]
    assert in_key(c_major_triad, "C:major") == 1.0
    assert abs(in_key(c_major_triad, "C:minor") - 2 / 3) < 1e-9  # the E is outside C minor
    assert in_key(c_major_triad, "F#:minor") < 0.4 and in_key(c_major_triad, "Fs:minor") == in_key(c_major_triad, "F#:minor")
    assert in_key(c_major_triad, "A:minor") == 1.0 and in_key(c_major_triad, "nonsense") is None
    assert in_key([0] * 12, "C:minor") is None


def test_infill_proposer_stops_adding_at_the_layer_limit():
    class Model:
        def infill(self, prefix, suffix, n, kind="layer"):
            return {"layer": ['$: s("cp*2")'], "string": ["cp*2"], "chain": [".room(0.9)"]}[kind] * n

        def vary(self, prefix, old, suffix, n, strength=0.5, kind="layer"):
            return [old.rstrip("\n") + ".room(0.9)\n"] * n

    props = InfillProposer(Model(), seed=0, max_layers=3).propose(SEED_CODE, 4, hint="grow")
    assert props and all(p.op != "add" and p.code.count("$:") == 3 for p in props)
    assert all(p.op == "add" for p in InfillProposer(Model(), seed=0, max_layers=4).propose(SEED_CODE, 4, hint="grow"))


def test_the_only_kick_layer_is_never_dropped():
    class Model:
        def infill(self, prefix, suffix, n, kind="layer"):
            return ['$: s("cp*2")'] * n

    for seed in range(12):
        for p in InfillProposer(Model(), seed=seed).propose(SEED_CODE, 3, hint="shrink"):
            assert p.op == "drop" and 's("bd*4")' in p.code
    two_kicks = SEED_CODE + '\n// second kick\n$: s("bd(3,8)")\n'
    dropped = {p.code for seed in range(12) for p in InfillProposer(Model(), seed=seed).propose(two_kicks, 4, hint="shrink")}
    assert any('s("bd*4")' not in c for c in dropped)  # with two kick layers either may go
