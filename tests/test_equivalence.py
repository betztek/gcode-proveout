"""The guard every transform passes its output through: design 6."""

import pytest
from ncmacro.parser import parse
from ncmacro.profile import load_profile

from gcode_proveout import transforms
from gcode_proveout.transforms import Refused, check_equivalent, remove_whitespace

PROFILE = load_profile("haas_ngc_mill")
BEFORE = "O1000\nN10 G00 X1.\nGOTO10\nM30\n"


def test_same_program_with_other_spacing_is_equivalent() -> None:
    before = parse(BEFORE, PROFILE)
    assert check_equivalent(before, "O1000\nN10G00X1.\nGOTO 10\nM30\n", PROFILE) is None


def test_a_changed_value_is_refused_at_its_line() -> None:
    before = parse(BEFORE, PROFILE)
    result = check_equivalent(before, "O1000\nN10 G00 X2.\nGOTO10\nM30\n", PROFILE)
    assert result == Refused("the edit would change line 2; no edit made")


def test_a_number_spelling_change_is_refused() -> None:
    # 1. and 1.0 have one value, but the spelling is what implied-decimal rules read.
    before = parse(BEFORE, PROFILE)
    result = check_equivalent(before, "O1000\nN10 G00 X1.0\nGOTO10\nM30\n", PROFILE)
    assert isinstance(result, Refused)


def test_an_edit_that_does_not_parse_is_refused() -> None:
    before = parse(BEFORE, PROFILE)
    result = check_equivalent(before, "O1000\nN10 G00 X1. (\nGOTO10\nM30\n", PROFILE)
    assert isinstance(result, Refused)
    assert "would not parse" in result.reason


def test_a_lost_tape_marker_is_refused() -> None:
    before = parse("%\n" + BEFORE + "%\n", PROFILE)
    result = check_equivalent(before, BEFORE, PROFILE)
    assert isinstance(result, Refused)


def test_blank_lines_do_not_count() -> None:
    # ncmacro's tree holds non-blank lines only: a blank line is not part of the program.
    before = parse(BEFORE, PROFILE)
    assert check_equivalent(before, BEFORE.replace("\n", "\n\n"), PROFILE) is None


def test_label_mapping_is_applied_to_the_original() -> None:
    before = parse(BEFORE, PROFILE)
    after = "O1000\nN20 G00 X1.\nGOTO20\nM30\n"
    assert check_equivalent(before, after, PROFILE, labels={10: 20}) is None
    assert isinstance(check_equivalent(before, after, PROFILE), Refused)


def test_remove_whitespace_goes_through_the_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(transforms, "_strip", lambda *_args, **_kw: "O1000\nM30\n")
    result = remove_whitespace(BEFORE, PROFILE)
    assert isinstance(result, Refused)
