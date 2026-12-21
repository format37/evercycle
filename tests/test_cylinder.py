from evercycle import cylinder as C

V0 = 'setcpm(170/4)\nconst prog = "<0 3>"\n// pad\n$: n(prog).scale("C:minor").s("sine")\n\n// muted\n_$: s("hh*8")\n'
V1 = 'setcpm(170/4)\n// kick\n$: s("bd*4").bank("RolandTR909");\n// bass\nbass: note("c2")\n'


def test_cpm_reads_both_forms():
    assert C.cpm("setcpm(170/4)\n$: s('bd')") == 42.5 and C.cpm("setcps(0.5)") == 30.0 and C.cpm("$: s('bd')") is None
    assert C.cpm("setcpm(__import__('os'))") is None


def test_section_scopes_declarations_and_drops_muted_layers():
    one = C.section(V0)
    assert one.startswith("(() => {") and 'const prog = "<0 3>"' in one and "// pad" in one and "hh*8" not in one and "setcpm" not in one
    two = C.section(V1)
    assert two.startswith("stack(") and "$:" not in two and "bass:" not in two and ";" not in two and 'note("c2")' in two


def test_lengths_follow_the_log_on_four_cycle_lines():
    vs = [{"code": V0, "t": 0.0}, {"code": V1, "t": 30.0}, {"code": V0, "t": 31.0}]
    assert C.lengths(vs, tail=16) == [20, 4, 16]  # 30 s at 42.5 cycles a minute is 21.25 cycles
    assert C.lengths(vs, bars=8) == [8, 8, 8]


def test_cylinder_arranges_each_version_from_its_own_cycle():
    vs = [{"code": V0, "version": 3, "note": "pad", "at_cycle": 100}, {"code": V1, "version": 4, "note": "kick"}]
    text = C.cylinder(vs, [8, 16], "test", [{"id": "dirt", "repo": "tidalcycles/Dirt-Samples", "ref": "abc"}])
    assert "samples('github:tidalcycles/Dirt-Samples/abc')" in text and "setcpm(170/4)" in text
    assert "[8, v03.early(100)]," in text and "[16, v04.early(108)]," in text and "const v04 = stack(" in text
