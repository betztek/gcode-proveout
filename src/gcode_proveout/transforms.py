"""Semantics-preserving text transforms: design 6. Pure: text and profile in, text out."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from ncmacro.lexer import TokenKind
from ncmacro.parser import ParsedFile, parse
from ncmacro.profile import DialectProfile
from ncmacro.source import NcSyntaxError

from gcode_proveout.labels import relabel


@dataclass(frozen=True, slots=True)
class Refused:
    """The transform made no edit, and why."""

    reason: str


def _parse(text: str, profile: DialectProfile) -> ParsedFile | Refused:
    try:
        return parse(text, profile)
    except NcSyntaxError as exc:
        return Refused(f"line {exc.line}: {exc.message}")


def check_equivalent(
    before: ParsedFile,
    after_text: str,
    profile: DialectProfile,
    labels: Mapping[int, int] | None = None,
) -> Refused | None:
    """None when ``after_text`` is the same program as ``before`` (labels renamed)."""
    after = _parse(after_text, profile)
    if isinstance(after, Refused):
        return Refused(f"the edit would not parse ({after.reason}); no edit made")
    if (before.leading_tape_marker, before.trailing_tape_marker) != (
        after.leading_tape_marker,
        after.trailing_tape_marker,
    ):
        return Refused("the edit would change the % tape markers; no edit made")
    expected = relabel(before.program, labels or {})
    if expected == after.program:
        return None
    for old, new in zip(expected.lines, after.program.lines, strict=False):
        if old != new:
            return Refused(f"the edit would change line {old.span.line}; no edit made")
    return Refused("the edit would change the program; no edit made")


def _strip(parsed: ParsedFile, *, blank_lines: bool) -> str:
    out: list[str] = []
    line_empty = True
    for token in parsed.tokens:
        if token.kind is TokenKind.EOL:
            if not (blank_lines and line_empty):
                out.append(token.text)
            line_empty = True
        else:
            out.append(token.text)
            line_empty = line_empty and token.text == ""
    return "".join(out)


def remove_whitespace(
    text: str, profile: DialectProfile, *, blank_lines: bool = False
) -> str | Refused:
    """Spaces and tabs between tokens removed; comments untouched (design 6)."""
    parsed = _parse(text, profile)
    if isinstance(parsed, Refused):
        return parsed
    edited = _strip(parsed, blank_lines=blank_lines)
    return check_equivalent(parsed, edited, profile) or edited
