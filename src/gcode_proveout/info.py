"""Program info: tools used and commanded extents (design 7). Pure, static, one file.

Never follows a call or a jump. Anything not understood is a ``Gap`` at its line; a report
with gaps is incomplete, and the view says so.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from ncmacro.nodes import Block, Comment, Goto, If, Line, Number, Statement, Word
from ncmacro.parser import parse
from ncmacro.printer import print_expr
from ncmacro.profile import DialectProfile
from ncmacro.source import NcSyntaxError

from gcode_proveout.labels import is_macro_call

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
    return ProgramInfo(tools=tuple(tools.changes), gaps=tuple(tools.gaps))
