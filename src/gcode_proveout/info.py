"""Program info: tools used and commanded extents (design 7). Pure, static, one file.

Never follows a call or a jump. Anything not understood is a ``Gap`` at its line; a report
with gaps is incomplete, and the view says so.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from ncmacro.nodes import (
    Block,
    Comment,
    Do,
    End,
    Expr,
    Goto,
    If,
    Line,
    Number,
    Statement,
    Unary,
    While,
    Word,
)
from ncmacro.parser import parse
from ncmacro.printer import print_expr
from ncmacro.profile import DialectProfile
from ncmacro.source import NcSyntaxError

from gcode_proveout.labels import is_macro_call, references

TOOL_CHANGE_M = 6
"""M06 (ledger ``tool.t_m06``, assumed). The profile gives M06 no role yet."""

CALL_ROLES = frozenset({"sub_call", "local_sub_call"})


@dataclass(frozen=True, slots=True)
class ToolChange:
    line: int
    tool: int | None
    """None: computed or not known."""
    comment: str
    h: tuple[int, ...] = ()
    d: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class Gap:
    line: int
    message: str


@dataclass(frozen=True, slots=True)
class Extent:
    frame: str
    axis: str
    low: float
    low_line: int
    high: float
    high_line: int


@dataclass(frozen=True, slots=True)
class ProgramInfo:
    tools: tuple[ToolChange, ...] = ()
    extents: tuple[Extent, ...] = ()
    gaps: tuple[Gap, ...] = ()
    error: str | None = None


def _blocks(stmt: Statement | Goto) -> list[Block]:
    if isinstance(stmt, If):
        return _blocks(stmt.body)
    return [stmt] if isinstance(stmt, Block) else []


def _int_literal(word: Word) -> int | None:
    operand = word.operand
    if isinstance(operand, Number):
        return int(float(operand.text))
    return None


def _written(word: Word) -> str:
    operand = word.operand
    if isinstance(operand, Number):
        return f"{word.letter}{operand.text}"
    return f"{word.letter}{print_expr(operand)}"


def _comment(line: Line) -> str:
    comments: tuple[Comment, ...] = line.trailing or line.leading
    return comments[0].text if comments else ""


@dataclass
class _Tools:
    profile: DialectProfile
    changes: list[ToolChange] = field(default_factory=list)
    gaps: list[Gap] = field(default_factory=list)
    pending: int | None = None
    pending_comment: str = ""

    def block(self, block: Block, line: Line) -> None:
        number = line.span.line
        words = [item for item in block.items if isinstance(item, Word)]
        if is_macro_call(block, self.profile):
            program = next((_written(w) for w in words if w.letter == "P"), "P?")
            self.gaps.append(Gap(number, f"G65 {program}: {_NOT_FOLLOWED}"))
            return
        m_numbers = [_int_literal(w) for w in words if w.letter == "M"]
        for word in words:
            if word.letter == "M":
                spec = self.profile.mcodes.get(_int_literal(word) or -1)
                if spec is not None and spec.role in CALL_ROLES:
                    target = next((_written(w) for w in words if w.letter == "P"), "P?")
                    self.gaps.append(Gap(number, f"{_written(word)} {target}: {_NOT_FOLLOWED}"))
            if word.letter == "T":
                self.pending = _int_literal(word)
                self.pending_comment = _comment(line)
                if self.pending is None:
                    self.gaps.append(
                        Gap(number, f"{_written(word)}: computed tool number, not resolved")
                    )
        if TOOL_CHANGE_M in m_numbers:
            comment = _comment(line) or self.pending_comment
            self.changes.append(ToolChange(number, self.pending, comment))
        for word in words:
            if word.letter in ("H", "D") and self.changes:
                value = _int_literal(word)
                if value is None:
                    self.gaps.append(Gap(number, f"{_written(word)}: computed, not resolved"))
                    continue
                last = self.changes[-1]
                if word.letter == "H" and value not in last.h:
                    self.changes[-1] = replace(last, h=(*last.h, value))
                if word.letter == "D" and value not in last.d:
                    self.changes[-1] = replace(last, d=(*last.d, value))


_NOT_FOLLOWED = "called program not followed; it may change tools or move"


AXES = "XYZABC"
NO_WORK_OFFSET = "(no work offset in program)"
MACHINE = "G53 machine"
MOTION = {0: "G00", 1: "G01", 2: "G02", 3: "G03"}
NEUTRAL = frozenset({17, 20, 40, 43, 49, 103})
"""G codes that change nothing the extents depend on (profile codes; manual 7.1)."""


def _value(expr: Expr) -> float | None:
    """A literal coordinate, or None when it is computed or its decimal point is missing."""
    sign = 1.0
    if isinstance(expr, Unary) and isinstance(expr.operand, Number):
        sign = -1.0 if expr.op == "-" else 1.0
        expr = expr.operand
    if not isinstance(expr, Number):
        return None
    if not expr.has_decimal and float(expr.text) != 0:
        return None
    return sign * float(expr.text)


@dataclass
class _Extents:
    profile: DialectProfile
    found: dict[tuple[str, str], list[float | int]] = field(default_factory=dict)
    gaps: list[Gap] = field(default_factory=list)
    motion: str | None = None
    absolute: bool | None = None
    frame: str = NO_WORK_OFFSET
    pos: dict[str, float | None] = field(default_factory=dict)
    started: bool = False

    def forget(self) -> None:
        self.motion = None
        self.absolute = None
        self.pos = {}

    def record(self, frame: str, axis: str, value: float, line: int) -> None:
        if not self.started:
            self.started = True
            self.gaps.append(
                Gap(
                    line,
                    "travel to the first position, from wherever the machine was "
                    "before this line, is not included",
                )
            )
        entry = self.found.get((frame, axis))
        if entry is None:
            self.found[frame, axis] = [value, line, value, line]
            return
        if value < entry[0]:
            entry[0], entry[1] = value, line
        if value > entry[2]:
            entry[2], entry[3] = value, line

    def block(self, block: Block, line: int) -> None:
        words = [item for item in block.items if isinstance(item, Word)]
        if is_macro_call(block, self.profile):
            self.forget()
            return
        for word in words:
            if word.letter == "M":
                spec = self.profile.mcodes.get(_int_literal(word) or -1)
                if spec is not None and spec.role in CALL_ROLES:
                    self.forget()
                    return
        g_codes: list[int] = []
        for word in words:
            if word.letter != "G":
                continue
            code = _int_literal(word)
            if code is None:
                self.gaps.append(
                    Gap(
                        line,
                        f"{_written(word)}: computed G code; positions "
                        "not counted until G00/G01/G02/G03",
                    )
                )
                self.forget()
                return
            g_codes.append(code)
        known = NEUTRAL | set(MOTION) | {4, 28, 53, 54, 55, 56, 57, 58, 59, 80, 90, 91, 154}
        for code in g_codes:
            if code not in known:
                self.gaps.append(
                    Gap(
                        line,
                        f"G{code:02d} is not classified; positions not "
                        "counted until G00/G01/G02/G03",
                    )
                )
                self.motion = None
                return
        if 80 in g_codes:
            self.gaps.append(Gap(line, "G80: motion mode after it is not tracked"))
            self.motion = None
        for code in g_codes:
            if code in (90, 91):
                self.absolute = code == 90
            elif 54 <= code <= 59:
                self.frame, self.pos = f"G{code}", {}
            elif code == 154:
                p_word = next((w for w in words if w.letter == "P"), None)
                number = _int_literal(p_word) if p_word is not None else None
                if number is None:
                    self.gaps.append(Gap(line, "G154 without a literal P: frame not known"))
                    self.frame = "G154 (unknown P)"
                else:
                    self.frame = f"G154 P{number}"
                self.pos = {}
            elif code in MOTION:
                self.motion = MOTION[code]
        axis_words = [w for w in words if w.letter in AXES]
        if 4 in g_codes:
            return
        if 28 in g_codes:
            self.gaps.append(Gap(line, "G28: return to machine zero; positions not counted"))
            for word in axis_words:
                self.pos[word.letter] = None
            return
        if not axis_words:
            return
        if self.motion is None:
            self.gaps.append(Gap(line, "motion mode not known here; positions not counted"))
            for word in axis_words:
                self.pos[word.letter] = None
            return
        machine = 53 in g_codes
        for word in axis_words:
            value = _value(word.operand)
            if value is None:
                self.gaps.append(Gap(line, f"{_written(word)}: value not resolved"))
                self.pos[word.letter] = None
                continue
            if machine:
                if self.absolute is False:
                    self.gaps.append(Gap(line, f"G53 with G91: {_written(word)} not counted"))
                else:
                    self.record(MACHINE, word.letter, value, line)
                self.pos[word.letter] = None
                continue
            if self.absolute is None:
                self.gaps.append(Gap(line, f"{_written(word)}: G90/G91 not known here"))
                self.pos[word.letter] = None
                continue
            if not self.absolute:
                current = self.pos.get(word.letter)
                if current is None:
                    self.gaps.append(
                        Gap(line, f"{_written(word)}: incremental from an unknown position")
                    )
                    continue
                value = current + value
            self.pos[word.letter] = value
            self.record(self.frame, word.letter, value, line)
        if self.motion in ("G02", "G03"):
            self.gaps.append(Gap(line, "arc may extend beyond its endpoints (not computed)"))


def _extents(
    parsed_lines: tuple[Line, ...], profile: DialectProfile, targets: set[int]
) -> _Extents:
    ext = _Extents(profile)
    for line in parsed_lines:
        number = line.span.line
        stmt = line.statement
        if (line.label is not None and line.label in targets) or isinstance(stmt, While | Do | End):
            if ext.started or ext.motion is not None:
                ext.gaps.append(
                    Gap(
                        number,
                        "a jump or loop can arrive here; state from other paths is not tracked",
                    )
                )
            ext.forget()
        if stmt is None:
            continue
        for block in _blocks(stmt):
            ext.block(block, number)
        conditional = isinstance(stmt, If) or line.block_delete
        ends = any(
            isinstance(w, Word)
            and w.letter == "M"
            and (spec := profile.mcodes.get(_int_literal(w) or -1)) is not None
            and spec.role in ("end", "return")
            for block in _blocks(stmt)
            for w in block.items
        )
        if conditional or ends:
            ext.forget()
    return ext


def analyze(text: str, profile: DialectProfile) -> ProgramInfo:
    try:
        parsed = parse(text, profile)
    except NcSyntaxError as exc:
        return ProgramInfo(error=f"line {exc.line}: {exc.message}")
    tools = _Tools(profile)
    for line in parsed.program.lines:
        if line.statement is None:
            continue
        for block in _blocks(line.statement):
            tools.block(block, line)
    targets = {r.target for r in references(parsed.program, profile) if r.target is not None}
    ext = _extents(parsed.program.lines, profile, targets)
    extents = tuple(
        Extent(frame, axis, float(v[0]), int(v[1]), float(v[2]), int(v[3]))
        for (frame, axis), v in ext.found.items()
    )
    gaps = sorted({*tools.gaps, *ext.gaps}, key=lambda g: (g.line, g.message))
    return ProgramInfo(tools=tuple(tools.changes), extents=extents, gaps=tuple(gaps))
