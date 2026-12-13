"""Renumber N words, mode existing: design 6."""

import pytest
from ncmacro.profile import load_profile

from gcode_proveout import transforms
from gcode_proveout.transforms import Refused, Renumbered, renumber

PROFILE = load_profile("haas_ngc_mill")


def _ok(text: str, **kw: int) -> Renumbered:
    result = renumber(text, PROFILE, **kw)
    assert isinstance(result, Renumbered), result
    return result


def test_labels_are_renumbered_in_file_order_and_gotos_follow() -> None:
    result = _ok("O1000\nN5 G00 X1.\nN7 #100 = 1.\nGOTO7\nM30\n")
    assert result.text == "O1000\nN10 G00 X1.\nN20 #100 = 1.\nGOTO20\nM30\n"
    assert result.mapping == {5: 10, 7: 20}


def test_start_and_step_are_settable() -> None:
    result = _ok("O1000\nN5 G00 X1.\nN7 G00 X2.\nM30\n", start=100, step=5)
    assert result.text == "O1000\nN100 G00 X1.\nN105 G00 X2.\nM30\n"


def test_if_goto_and_nested_if_goto_follow() -> None:
    text = "O1000\nN1 #1 = 1.\nIF [#1 GT 0] GOTO1\nIF [#1 GT 0] THEN IF [#1 LT 2] GOTO1\nM30\n"
    result = _ok(text)
    assert result.text == text.replace("N1 ", "N10 ").replace("GOTO1", "GOTO10")


def test_m97_p_and_m99_p_follow_in_a_main_program() -> None:
    text = "O1000\nM97 P100\nN50 M99 P100\nM30\nN100 G00 X1.\nM99\n"
    result = _ok(text)
    assert result.text == "O1000\nM97 P20\nN10 M99 P20\nM30\nN20 G00 X1.\nM99\n"


def test_m98_p_and_g65_p_are_program_numbers_and_stay() -> None:
    text = "O1000\nN1 M98 P1\nN2 G65 P2 X1.\nM30\n"
    assert _ok(text).text == "O1000\nN10 M98 P1\nN20 G65 P2 X1.\nM30\n"


def test_zero_padded_labels_and_references_are_rewritten_plain() -> None:
    result = _ok("O1000\nN05 G00 X1.\nGOTO005\nM30\n")
    assert result.text == "O1000\nN10 G00 X1.\nGOTO10\nM30\n"


def test_every_result_warns_about_references_from_other_files() -> None:
    result = _ok("O1000\nN5 G00 X1.\nM30\n")
    assert any("other programs" in w for w in result.warnings)


def test_a_computed_goto_is_refused() -> None:
    result = renumber("O1000\nN5 #1 = 5.\nGOTO#1\nM30\n", PROFILE)
    assert isinstance(result, Refused)
    assert "line 3" in result.reason


def test_a_computed_m97_p_is_refused() -> None:
    result = renumber("O1000\nN5 #1 = 5.\nM97 P#1\nM30\n", PROFILE)
    assert isinstance(result, Refused)


def test_a_reference_to_a_missing_label_is_refused() -> None:
    result = renumber("O1000\nN5 G00 X1.\nGOTO6\nM30\n", PROFILE)
    assert isinstance(result, Refused)
    assert "N6" in result.reason


def test_a_duplicate_label_is_refused() -> None:
    result = renumber("O1000\nN5 G00 X1.\nN5 G00 X2.\nM30\n", PROFILE)
    assert isinstance(result, Refused)
    assert "N5" in result.reason


def test_m99_p_in_a_subprogram_is_refused() -> None:
    # In a subprogram the target may be the caller's N (ledger n.m99p_caller).
    result = renumber("O2000\nN5 G00 X1.\nM99 P5\n", PROFILE)
    assert isinstance(result, Refused)
    assert "M99 P" in result.reason


def test_numbers_past_the_limit_are_refused() -> None:
    result = renumber("O1000\nN5 G00 X1.\nN6 G00 X2.\nM30\n", PROFILE, start=99990, step=10)
    assert isinstance(result, Refused)
    assert "99999" in result.reason


def test_a_file_without_labels_is_unchanged() -> None:
    assert _ok("O1000\nG00 X1.\nM30\n").text == "O1000\nG00 X1.\nM30\n"


def test_m_in_a_g65_block_is_an_argument_so_its_p_stays_a_program_number() -> None:
    # G65 P10 M99. passes #13 = 99; P10 is program O10, not N10 (g65.letter_map).
    text = "O1000\nN10 G65 P10 M99.\nM30\n"
    assert _ok(text, start=500).text == "O1000\nN500 G65 P10 M99.\nM30\n"


def test_m30_as_a_g65_argument_does_not_make_a_main_program() -> None:
    result = renumber("O2000\nN5 G65 P9 M30.\nM99 P5\n", PROFILE)
    assert isinstance(result, Refused)


def test_a_reference_the_rewrite_misses_is_caught_by_the_guard(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(transforms, "references", lambda *_args: [])
    result = renumber("O1000\nN5 G00 X1.\nGOTO5\nM30\n", PROFILE)
    assert result == Refused("the edit would change line 3; no edit made")
