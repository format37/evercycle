"""Collected sessions: loading files that went through a chat window, and preparing states to play."""

import json

from evercycle import sessions as S

GOOD = {
    "format": "evercycle-sessions/1", "collected": "2026-12-20", "collector": "test",
    "sessions": [{
        "id": "someone-a-piece", "artist": "Someone", "title": "A piece",
        "source": {"url": "https://example.org/v", "kind": "video", "published": None},
        "permission": None, "language": "strudel", "dialect": "vanilla", "style": "trance", "bpm": 140, "key": "g:minor",
        "setup": "samples('http://localhost:5432')\nregister('o', (orbit, pat) => pat.orbit(orbit))\nsetCpm(140/4)",
        "sample_sources": [], "unknown_names": ["tbd"], "transcription": {"method": "on-screen-text", "confidence": "medium", "notes": ""},
        "states": [
            {"t": 5, "code": '$: s("tbd:2!4")', "note": "kick"},
            {"t": 9, "code": '$: s("tbd:2!4")', "note": "nothing changed"},
            {"t": 20, "code": '$: s("tbd:2!4")\n$: n("0 2").scale("g:minor").s("supersaw").midi("IAC Bus (1)")', "note": "add a lead"},
        ],
    }],
}


def damaged(doc: dict) -> str:
    """What a chat window does to the file: quotes inside strings lose their escaping, links
    become markdown, and a note may wrap onto several lines."""
    text = json.dumps(doc, indent=0)
    text = text.replace('\\"', '"').replace('"https://example.org/v"', '"[https://example.org/v](https://example.org/v)"')
    return text.replace('"note": "add a lead"', '"note": "add\n\na lead"')


def test_a_clean_file_loads_as_it_is(tmp_path):
    f = tmp_path / "a.json"
    f.write_text(json.dumps(GOOD))
    doc, repaired = S.load(f)
    assert doc == GOOD and not repaired


def test_a_damaged_file_is_repaired_without_changing_code(tmp_path):
    f = tmp_path / "a.json"
    f.write_text("Here is the file:\n" + damaged(GOOD) + "\nLet me know if you need more.")
    doc, repaired = S.load(f)
    assert repaired
    got, want = doc["sessions"][0], GOOD["sessions"][0]
    assert [s["code"] for s in got["states"]] == [s["code"] for s in want["states"]]
    assert [s["t"] for s in got["states"]] == [5, 9, 20]
    assert got["setup"] == want["setup"] and got["source"]["url"] == "https://example.org/v"
    assert got["states"][2]["note"] == "add\n\na lead"


def test_problems_and_normalise():
    doc = json.loads(json.dumps(GOOD))
    found = S.problems(doc)
    assert any("key 'g:minor'" in p for p in found) and any("identical" in p for p in found)
    done = S.normalise(doc)
    assert doc["sessions"][0]["key"] == "G:minor" and len(doc["sessions"][0]["states"]) == 2 and len(done) == 2
    assert S.problems(doc) == []
    doc["sessions"][0]["states"][1]["t"] = 1
    assert any("does not increase" in p for p in S.problems(doc))


def test_playable_drops_what_the_engine_stands_in_for():
    s = GOOD["sessions"][0]
    code = S.playable(s, s["states"][2]["code"])
    assert code.startswith("setCpm(140/4)\n") and "samples(" not in code and "register(" not in code
    assert ".midi(" not in code and '.s("supersaw")' in code and 's("tbd:2!4")' in code
    swapped = S.playable(s, s["states"][2]["code"], {"tbd": "RolandTR909_bd"})
    assert 's("RolandTR909_bd:2!4")' in swapped
    # only sound names are swapped, and only whole names
    other = S.playable({"setup": ""}, '$: s("tbdx tbd").note("tbd")', {"tbd": "bd"})
    assert other == '$: s("tbdx bd").note("tbd")'
