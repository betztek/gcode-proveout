"""Program info, tools: design 7."""

from ncmacro.profile import load_profile

from gcode_proveout.info import ToolChange, analyze

PROFILE = load_profile("haas_ngc_mill")


def _tools(text: str) -> list[ToolChange]:
    return list(analyze(text, PROFILE).tools)


def _gaps(text: str) -> list[tuple[int, str]]:
    return [(g.line, g.message) for g in analyze(text, PROFILE).gaps]


def test_t_and_m06_in_one_block_with_its_comment() -> None:
    (change,) = _tools("O1000\nT3 M06 (1/2 FLAT EM)\nG43 H3 Z1.\nM30\n")
    assert change == ToolChange(line=2, tool=3, comment="1/2 FLAT EM", h=(3,), d=())


def test_m06_uses_the_last_t_before_it() -> None:
    (change,) = _tools("O1000\nT5\nM06\nM30\n")
    assert (change.line, change.tool) == (3, 5)


def test_h_and_d_words_belong_to_the_tool_in_the_spindle() -> None:
    text = "O1000\nT1 M06\nG43 H1 Z1.\nT2 M06\nG43 H12 Z1.\nG41 D12 X0.\nM30\n"
    first, second = _tools(text)
    assert (first.tool, first.h, first.d) == (1, (1,), ())
    assert (second.tool, second.h, second.d) == (2, (12,), (12,))


def test_a_computed_tool_is_listed_as_unknown_with_a_gap() -> None:
    (change,) = _tools("O1000\n#1 = 4.\nT#1 M06\nM30\n")
    assert change.tool is None
    assert (3, "T#1: computed tool number, not resolved") in _gaps("O1000\n#1 = 4.\nT#1 M06\nM30\n")


def test_m06_with_no_t_before_it_is_unknown() -> None:
    (change,) = _tools("O1000\nM06\nM30\n")
    assert change.tool is None


def test_t_in_a_g65_call_is_an_argument_and_the_call_is_a_gap() -> None:
    text = "O1000\nG65 P8010 T1 F50 S1200 Q.05\nM30\n"
    assert _tools(text) == []
    assert (2, "G65 P8010: called program not followed; it may change tools or move") in _gaps(text)


def test_m98_and_m97_calls_are_gaps() -> None:
    gaps = _gaps("O1000\nM98 P100\nM97 P10\nM30\nN10 M99\n")
    assert (2, "M98 P100: called program not followed; it may change tools or move") in gaps
    assert (3, "M97 P10: called program not followed; it may change tools or move") in gaps


def test_a_file_that_does_not_parse_has_no_info_and_says_why() -> None:
    info = analyze("O1000\nG00 X1. (OPEN\nM30\n", PROFILE)
    assert info.error is not None
    assert info.error.startswith("line 2:")
    assert info.tools == ()
