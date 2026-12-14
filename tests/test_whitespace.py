"""Remove whitespace: design 6."""

from ncmacro.profile import load_profile

from gcode_proveout.transforms import Refused, remove_whitespace

PROFILE = load_profile("haas_ngc_mill")


def test_spaces_between_words_are_removed() -> None:
    result = remove_whitespace("O1000\nG00 G90 X1. Y2.\nM30\n", PROFILE)
    assert result == "O1000\nG00G90X1.Y2.\nM30\n"


def test_a_file_that_does_not_parse_is_refused_with_the_location() -> None:
    result = remove_whitespace("O1000\nG00 X1. (OPEN\nM30\n", PROFILE)
    assert isinstance(result, Refused)
    assert result.reason.startswith("line 2:")


def test_comment_text_keeps_its_spaces() -> None:
    result = remove_whitespace("O1000\nG00 X1.  (MOVE  TO X1)\nM30\n", PROFILE)
    assert result == "O1000\nG00X1.(MOVE  TO X1)\nM30\n"


def test_line_endings_and_zero_padding_are_kept() -> None:
    result = remove_whitespace("%\r\nO01000 \r\n  G00 X01.0 \r\nM30\r\n%\r\n", PROFILE)
    assert result == "%\r\nO01000\r\nG00X01.0\r\nM30\r\n%\r\n"


def test_blank_lines_are_kept_unless_asked() -> None:
    text = "O1000\n\nG00 X1.\n   \nM30\n"
    assert remove_whitespace(text, PROFILE) == "O1000\n\nG00X1.\n\nM30\n"
    assert remove_whitespace(text, PROFILE, blank_lines=True) == "O1000\nG00X1.\nM30\n"
