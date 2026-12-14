"""Lint rules: design 5."""

from ncmacro.profile import load_profile

from gcode_proveout.lint import Diagnostic, check

PROFILE = load_profile("haas_ngc_mill")


def _rules(text: str) -> list[tuple[str, int]]:
    return [(d.rule, d.line) for d in check(text, PROFILE)]


def _one(text: str, rule: str) -> Diagnostic:
    found = [d for d in check(text, PROFILE) if d.rule == rule]
    assert len(found) == 1, check(text, PROFILE)
    return found[0]


def test_a_syntax_error_is_one_located_error() -> None:
    d = _one("O1000\nG00 X1. (A (B) C)\nM30\n", "syntax")
    assert (d.severity, d.line, d.col) == ("error", 2, 17)
    assert "[ncmacro grammar]" in d.message


def test_a_clean_program_gets_no_diagnostics() -> None:
    assert _rules("O1000\nG00 G90 X1. Y2.\nM30\n") == []


def test_a_code_the_profile_does_not_define_is_a_warning_not_a_pass() -> None:
    d = _one("O1000\nG02 X1. Y1. R.5 F10.\nM30\n", "unknown-code")
    assert (d.severity, d.line, d.col, d.end_col) == ("warning", 2, 1, 4)
    assert "G02" in d.message
    assert "not checked" in d.message


def test_m_in_a_g65_block_is_an_argument_not_a_code() -> None:
    assert _rules("O1000\nG65 P8005 H2. D1. M1.\nM30\n") == []


def test_two_m_codes_in_a_block_is_an_error_with_verified_evidence() -> None:
    d = _one("O1000\nM05 M09\nM30\n", "multiple-m")
    assert (d.severity, d.line, d.col) == ("error", 2, 5)
    assert "[verified: machine 2026-12-08]" in d.message


def test_g65_letter_without_decimal_point_says_what_it_passes() -> None:
    d = _one("O1000\nG65 P8000 X6 Y4. Z2.5 T1\nM30\n", "g65-implied-decimal")
    assert (d.severity, d.line, d.col, d.end_col) == ("warning", 2, 11, 13)
    assert "X6 passes as 0.0006" in d.message
    assert "[verified: haas-mill-ngc-2025 6.44]" in d.message


def test_g65_zero_without_decimal_point_is_accepted() -> None:
    assert _rules("O1000\nG65 P8000 X6. Y4. Z2.5 U0\nM30\n") == []


def test_block_literal_without_decimal_point_is_flagged_as_assumed() -> None:
    d = _one("O1000\nG01 X1 F50.\nM30\n", "implied-decimal")
    assert (d.line, d.col) == (2, 5)
    assert "[assumed: word.implied_decimal]" in d.message


def test_negative_literal_without_decimal_point_is_flagged() -> None:
    assert ("implied-decimal", 2) in _rules("O1000\nG01 Z-1 F5.\nM30\n")


def test_integer_addresses_need_no_decimal_point() -> None:
    assert _rules("O1000\nT1 M06\nG43 H1 Z1.\nM30\n") == []


def test_goto_to_a_missing_label_is_an_error() -> None:
    d = _one("O1000\nN10 #100 = 1.\nGOTO20\nM30\n", "goto-missing")
    assert (d.severity, d.line) == ("error", 3)
    assert "N20" in d.message


def test_m97_to_a_missing_label_is_an_error() -> None:
    assert ("goto-missing", 2) in _rules("O1000\nM97 P100\nM30\n")


def test_duplicate_label_is_ncmacros_load_error_at_the_second() -> None:
    # ncmacro refuses duplicate N (ledger goto.search_order), so no separate rule.
    d = _one("O1000\nN10 G00 X1.\nN10 G00 X2.\nM30\n", "syntax")
    assert (d.severity, d.line) == ("error", 3)


def test_variable_outside_the_map_is_a_warning() -> None:
    d = _one("O1000\n#250 = 1.\nM30\n", "undefined-variable")
    assert (d.line, d.col) == (2, 1)
    assert "#250" in d.message


def test_legacy_and_ngc_numbers_in_the_map_are_accepted() -> None:
    assert _rules("O1000\n#600 = 1.\n#10600 = #5221\nM30\n") == []


def test_hash_zero_is_the_empty_value_not_an_undefined_variable() -> None:
    assert _rules("O1000\nIF [#1 EQ #0] GOTO10\nN10 M30\n") == []


def test_s_without_decimal_point_is_rpm_so_not_flagged() -> None:
    # Setting 162 lists X Y Z A B C E I J K U W, not S; Snnnn is nnnn RPM (manual 9.1.81,
    # 5.25; PDF checked 2026-12-13). Ledger s.integer_rpm.
    assert _rules("O1000\nM03 S1200\nM30\n") == []


def test_f_without_decimal_point_is_still_flagged() -> None:
    # F follows Setting 77 (9.1.47), not 162: on the owner's machine F10 = F0.0010.
    assert ("implied-decimal", 2) in _rules("O1000\nG01 X1. F10\nM30\n")


def _implied(text: str) -> str:
    return _one(text, "implied-decimal").message


def test_setting_162_letters_say_what_they_read_as_with_162_off() -> None:
    message = _implied("O1000\nG01 X10 F5.\nM30\n")
    assert "X10 = X0.0010 with Setting 162 Off" in message
    assert "manual 9.1.81" in message


def test_f_names_setting_77() -> None:
    message = _implied("O1000\nG01 X1. F10\nM30\n")
    assert "Setting 77" in message
    assert "9.1.47" in message


def test_letters_outside_both_settings_say_the_manual_does_not_cover_them() -> None:
    message = _implied("O1000\nG81 Z-.5 R1 F5.\nM30\n")
    assert "R1" in message
    assert "not covered" in message
