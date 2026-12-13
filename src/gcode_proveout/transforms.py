"""Semantics-preserving text transforms: design 6. Pure: text and profile in, text out."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from ncmacro.lexer import Token, TokenKind
from ncmacro.nodes import Number
from ncmacro.parser import ParsedFile, parse
from ncmacro.profile import DialectProfile
from ncmacro.source import NcSyntaxError

from gcode_proveout.labels import m_codes, references, relabel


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
    expected = relabel(before.program, labels or {}, profile)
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


N_MAX = 99999
"""Largest N number (ledger ``n.max``, assumed; D5)."""

CROSS_FILE_WARNING = (
    "N numbers may also be named by other programs (an M99 P in a subprogram, setup "
    "sheets, restart notes); this command checks this file only"
)


@dataclass(frozen=True, slots=True)
class Renumbered:
    text: str
    mapping: Mapping[int, int]
    """Old N number -> new N number."""
    warnings: tuple[str, ...]


def _label_tokens(tokens: tuple[Token, ...]) -> dict[int, Token]:
    """File line -> the NUMBER token of that line's N label."""
    found: dict[int, Token] = {}
    previous: Token | None = None
    first_on_line = True
    for token in tokens:
        if token.kind is TokenKind.EOL:
            first_on_line = True
            previous = None
            continue
        if (
            token.kind is TokenKind.NUMBER
            and previous is not None
            and previous.kind is TokenKind.ADDRESS
            and previous.text == "N"
            and token.line not in found
        ):
            found[token.line] = token
        if token.kind is not TokenKind.SLASH or not first_on_line:
            first_on_line = False
        previous = token
    return found


def renumber(
    text: str, profile: DialectProfile, *, start: int = 10, step: int = 10
) -> Renumbered | Refused:
    """Renumber the existing N labels in file order; references follow (design 6)."""
    parsed = _parse(text, profile)
    if isinstance(parsed, Refused):
        return parsed
    program = parsed.program
    labelled = [line for line in program.lines if line.label is not None]
    seen: dict[int, int] = {}
    for line in labelled:
        assert line.label is not None
        if line.label in seen:
            return Refused(
                f"N{line.label} is on lines {seen[line.label]} and {line.span.line}; no edit made"
            )
        seen[line.label] = line.span.line
    refs = references(program, profile)
    for ref in refs:
        if ref.target is None:
            return Refused(
                f"line {ref.line}: computed {ref.kind} target; renumbering could break it; "
                "no edit made"
            )
        if ref.target not in seen:
            return Refused(
                f"line {ref.line}: {ref.kind} to N{ref.target}, which is not in "
                "this file; no edit made"
            )
    ends = any(
        (spec := profile.mcodes.get(number)) is not None and spec.role == "end"
        for number in m_codes(program, profile)
    )
    if not ends and any(ref.kind == "M99" for ref in refs):
        return Refused(
            "M99 P in a program without M30: in a subprogram it may jump to the caller's "
            "N numbers; no edit made"
        )
    last = start + step * (len(labelled) - 1) if labelled else start
    if last > N_MAX:
        return Refused(f"N{last} would exceed N{N_MAX}; no edit made")
    mapping = {
        line.label: start + step * i for i, line in enumerate(labelled) if line.label is not None
    }
    edits: dict[tuple[int, int], str] = {}
    for line_no, token in _label_tokens(parsed.tokens).items():
        old = int(token.text)
        edits[line_no, token.col] = str(mapping[old])
    for ref in refs:
        assert isinstance(ref.expr, Number)
        assert ref.target is not None
        edits[ref.expr.span.line, ref.expr.span.col] = str(mapping[ref.target])
    edited = "".join(t.ws + edits.get((t.line, t.col), t.text) for t in parsed.tokens)
    refused = check_equivalent(parsed, edited, profile, mapping)
    if refused is not None:
        return refused
    return Renumbered(edited, mapping, (CROSS_FILE_WARNING,))
