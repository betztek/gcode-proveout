"""Program info, commanded extents: design 7."""

from ncmacro.profile import load_profile

from gcode_proveout.info import Extent, analyze

PROFILE = load_profile("haas_ngc_mill")
HEAD = "O1000\nG90 G54 G00 X0. Y0.\n"


def _extents(text: str) -> dict[tuple[str, str], tuple[float, int, float, int]]:
    return {
        (e.frame, e.axis): (e.low, e.low_line, e.high, e.high_line)
        for e in analyze(text, PROFILE).extents
    }


def _gap_lines(text: str) -> list[int]:
    return [g.line for g in analyze(text, PROFILE).gaps]


def test_absolute_endpoints_per_axis_with_their_lines() -> None:
    text = HEAD + "G01 X3. Y-1.5 F20.\nX-2.\nM30\n"
    ext = _extents(text)
    assert ext["G54", "X"] == (-2.0, 4, 3.0, 3)
    assert ext["G54", "Y"] == (-1.5, 3, 0.0, 2)


def test_the_move_from_before_the_first_position_is_always_a_gap() -> None:
    gaps = analyze(HEAD + "M30\n", PROFILE).gaps
    assert gaps[0].line == 2
    assert "before" in gaps[0].message


def test_frames_are_kept_apart() -> None:
    text = HEAD + "G55 X5.\nG154 P3 X7.\nM30\n"
    ext = _extents(text)
    assert ext["G55", "X"] == (5.0, 3, 5.0, 3)
    assert ext["G154 P3", "X"] == (7.0, 4, 7.0, 4)
    assert ext["G54", "X"] == (0.0, 2, 0.0, 2)


def test_g53_is_machine_coordinates_for_its_block_only() -> None:
    text = HEAD + "G53 G00 Z0.\nX1.\nM30\n"
    ext = _extents(text)
    assert ext["G53 machine", "Z"] == (0.0, 3, 0.0, 3)
    assert ext["G54", "X"] == (0.0, 2, 1.0, 4)


def test_incremental_moves_add_to_a_known_position() -> None:
    text = HEAD + "G91 G01 X1. F10.\nX1.\nG90\nM30\n"
    assert _extents(text)["G54", "X"] == (0.0, 2, 2.0, 4)


def test_incremental_from_an_unknown_position_is_a_gap_and_not_counted() -> None:
    text = "O1000\nG91 G01 X1. F10.\nM30\n"
    assert ("G54", "X") not in _extents(text)
    assert 2 in _gap_lines(text)


def test_motion_mode_distance_mode_and_frame_unknown_at_start() -> None:
    text = "O1000\nX1.\nG00 X2.\nG90 X3.\nM30\n"
    ext = _extents(text)
    assert ext["(no work offset in program)", "X"] == (3.0, 4, 3.0, 4)
    assert {2, 3} <= set(_gap_lines(text))


def test_a_variable_axis_value_is_a_gap() -> None:
    text = HEAD + "X#100\nM30\n"
    assert _extents(text)["G54", "X"] == (0.0, 2, 0.0, 2)
    assert 3 in _gap_lines(text)


def test_a_literal_without_decimal_point_is_ambiguous_so_a_gap() -> None:
    text = HEAD + "X1\nM30\n"
    assert _extents(text)["G54", "X"] == (0.0, 2, 0.0, 2)
    assert 3 in _gap_lines(text)


def test_arc_endpoints_count_and_the_bulge_is_a_gap() -> None:
    text = HEAD + "G02 X2. Y0. I1. J0. F10.\nM30\n"
    assert _extents(text)["G54", "X"] == (0.0, 2, 2.0, 3)
    assert any("arc" in g.message for g in analyze(text, PROFILE).gaps if g.line == 3)


def test_an_unclassified_g_code_stops_counting_until_a_motion_code() -> None:
    text = HEAD + "G81 Z-.5 R.1 F5.\nX1.\nG80\nG00 X3.\nM30\n"
    ext = _extents(text)
    assert ext["G54", "X"] == (0.0, 2, 3.0, 6)
    assert ext.get(("G54", "Z")) is None
    assert {3, 4} <= set(_gap_lines(text))


def test_g04_x_is_a_dwell_not_a_position() -> None:
    assert _extents(HEAD + "G04 X2.\nM30\n")["G54", "X"] == (0.0, 2, 0.0, 2)


def test_g28_is_a_gap_and_positions_become_unknown() -> None:
    text = HEAD + "G91 G28 Z0.\nG01 X1. F5.\nM30\n"
    assert 3 in _gap_lines(text)
    assert ("G54", "Z") not in _extents(text)


def test_a_jump_target_makes_positions_unknown() -> None:
    text = HEAD + "N10 G91 X1.\nGOTO10\nM30\n"
    assert _extents(text)["G54", "X"] == (0.0, 2, 0.0, 2)
    assert 3 in _gap_lines(text)


def test_a_g65_block_is_a_call_not_a_move() -> None:
    text = HEAD + "G65 P8000 X6. Y4. Z2.5\nM30\n"
    assert _extents(text)["G54", "X"] == (0.0, 2, 0.0, 2)


def test_extent_type_is_frozen_data() -> None:
    e = Extent("G54", "X", 0.0, 1, 1.0, 2)
    assert e.high - e.low == 1.0
