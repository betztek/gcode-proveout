"""Renumber modes `all` and `remove`: design 6."""

from ncmacro.profile import load_profile

from gcode_proveout.transforms import Refused, Renumbered, number_all, remove_labels

PROFILE = load_profile("haas_ngc_mill")


def test_number_all_labels_every_statement_line_and_keeps_references() -> None:
    text = "O1000 (T)\n(SETUP)\nG00 X1.\n  N7 #100 = 1.\n/ M01\nGOTO7\n\nM30\n"
    result = number_all(text, PROFILE)
    assert isinstance(result, Renumbered)
    assert result.text == (
        "O1000 (T)\n(SETUP)\nN10 G00 X1.\n  N20 #100 = 1.\n/ N30 M01\nN40 GOTO20\n\nN50 M30\n"
    )
    assert result.mapping == {7: 20}


def test_number_all_keeps_a_label_only_line_labelled() -> None:
    result = number_all("O1000\nN430\nGOTO430\nM30\n", PROFILE, start=1, step=1)
    assert isinstance(result, Renumbered)
    assert result.text == "O1000\nN1\nN2 GOTO1\nN3 M30\n"


def test_number_all_refuses_what_renumber_refuses() -> None:
    assert isinstance(number_all("O1000\nN5 #1=5.\nGOTO#1\nM30\n", PROFILE), Refused)


def test_remove_drops_unreferenced_labels_and_keeps_referenced_ones() -> None:
    text = "O1000\nN10 G00 X1.\nN20 #100 = 1.\nN30\nGOTO20\nM30\n"
    result = remove_labels(text, PROFILE)
    assert isinstance(result, Renumbered)
    assert result.text == "O1000\nG00 X1.\nN20 #100 = 1.\n\nGOTO20\nM30\n"
    assert result.mapping == {}


def test_remove_refuses_when_a_computed_target_could_name_any_label() -> None:
    result = remove_labels("O1000\nN5 #1 = 5.\nGOTO#1\nM30\n", PROFILE)
    assert isinstance(result, Refused)
