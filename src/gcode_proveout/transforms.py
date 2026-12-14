"""Semantics-preserving text transforms: design 6. Pure: text and profile in, text out."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from ncmacro.lexer import Token, TokenKind
from ncmacro.parser import ParsedFile, parse
from ncmacro.profile import DialectProfile
from ncmacro.source import NcSyntaxError

from gcode_proveout.labels import Reference, m_codes, references, relabel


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
    *,
    line_labels: Sequence[int | None] | None = None,
) -> Refused | None:
    """None when ``after_text`` is the same program as ``before``.

    ``labels`` renames references (and labels); ``line_labels``, if given, is the label
    every non-blank line of ``before`` must carry afterwards. A line left with no label,
    statement or comment is blank and drops out.
    """
    after = _parse(after_text, profile)
    if isinstance(after, Refused):
        return Refused(f"the edit would not parse ({after.reason}); no edit made")
    if (before.leading_tape_marker, before.trailing_tape_marker) != (
        after.leading_tape_marker,
        after.trailing_tape_marker,
    ):
        return Refused("the edit would change the % tape markers; no edit made")
    expected = relabel(before.program, labels or {}, profile)
    if line_labels is not None:
        lines = tuple(
            replace(line, label=label)
            for line, label in zip(expected.lines, line_labels, strict=True)
        )
        lines = tuple(
            line
            for line in lines
            if line.label is not None
            or line.statement is not None
            or line.leading
            or line.trailing
            or line.block_delete
        )
        expected = replace(expected, lines=lines)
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


def _validate(parsed: ParsedFile, profile: DialectProfile) -> list[Reference] | Refused:
    """The references, or why labels cannot be changed safely in this file."""
    program = parsed.program
    seen: dict[int, int] = {}
    for line in program.lines:
        if line.label is None:
            continue
        if line.label in seen:
            return Refused(
                f"N{line.label} is on lines {seen[line.label]} and {line.span.line}; no edit made"
            )
        seen[line.label] = line.span.line
    refs = references(program, profile)
    for ref in refs:
        if ref.target is None:
            return Refused(
                f"line {ref.line}: computed {ref.kind} target; changing labels could break "
                "it; no edit made"
            )
        if ref.target not in seen:
            return Refused(
                f"line {ref.line}: {ref.kind} to N{ref.target}, which is not in this file; "
                "no edit made"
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
    return refs


def _relabel(
    parsed: ParsedFile,
    profile: DialectProfile,
    new_labels: Sequence[int | None],
) -> Renumbered | Refused:
    """Give the i-th non-blank line label ``new_labels[i]``; references follow."""
    refs = _validate(parsed, profile)
    if isinstance(refs, Refused):
        return refs
    lines = parsed.program.lines
    mapping = {
        line.label: new
        for line, new in zip(lines, new_labels, strict=True)
        if line.label is not None and new is not None
    }
    for ref in refs:
        assert ref.target is not None
        if ref.target not in mapping:
            return Refused(f"line {ref.line}: N{ref.target} is referenced; no edit made")
    biggest = max((n for n in new_labels if n is not None), default=0)
    if biggest > N_MAX:
        return Refused(f"N{biggest} would exceed N{N_MAX}; no edit made")
    by_line = dict(zip((line.span.line for line in lines), new_labels, strict=True))
    label_tokens = _label_tokens(parsed.tokens)
    out: list[str] = []
    ref_edits = {
        (ref.expr.span.line, ref.expr.span.col): str(mapping[ref.target])
        for ref in refs
        if ref.target is not None
    }
    skip_ws = False
    tokens = parsed.tokens
    for i, token in enumerate(tokens):
        new = by_line.get(token.line)
        label_number = label_tokens.get(token.line)
        is_label_letter = (
            label_number is not None and i + 1 < len(tokens) and tokens[i + 1] is label_number
        )
        ws = "" if skip_ws else token.ws
        skip_ws = False
        if is_label_letter and new is None:
            out.append(ws)  # drop the N; keep indentation
            continue
        if token is label_number:
            if new is None:
                skip_ws = True
                continue
            out.append(ws + str(new))
            continue
        if (
            new is not None
            and label_number is None
            and token.kind is not TokenKind.SLASH
            and _first_statement_token(tokens, i)
        ):
            out.append(f"{ws}N{new} {token.text}")
            continue
        out.append(ws + ref_edits.get((token.line, token.col), token.text))
    edited = "".join(out)
    refused = check_equivalent(parsed, edited, profile, mapping, line_labels=new_labels)
    if refused is not None:
        return refused
    return Renumbered(edited, mapping, (CROSS_FILE_WARNING,))


def _first_statement_token(tokens: Sequence[Token], i: int) -> bool:
    """Whether tokens[i] starts the line's content after an optional block delete."""
    j = i - 1
    if j >= 0 and tokens[j].kind is TokenKind.SLASH and tokens[j].line == tokens[i].line:
        j -= 1
    return j < 0 or tokens[j].kind is TokenKind.EOL or tokens[j].line != tokens[i].line


def renumber(
    text: str, profile: DialectProfile, *, start: int = 10, step: int = 10
) -> Renumbered | Refused:
    """Renumber the existing N labels in file order; references follow (design 6)."""
    parsed = _parse(text, profile)
    if isinstance(parsed, Refused):
        return parsed
    new: list[int | None] = []
    for line in parsed.program.lines:
        new.append(
            start + step * sum(1 for n in new if n is not None) if line.label is not None else None
        )
    return _relabel(parsed, profile, new)


def number_all(
    text: str, profile: DialectProfile, *, start: int = 10, step: int = 10
) -> Renumbered | Refused:
    """An N label on every line with a statement or a label, in file order (design 6)."""
    parsed = _parse(text, profile)
    if isinstance(parsed, Refused):
        return parsed
    new: list[int | None] = []
    count = 0
    for line in parsed.program.lines:
        if line.statement is not None or line.label is not None:
            new.append(start + step * count)
            count += 1
        else:
            new.append(None)
    return _relabel(parsed, profile, new)


def remove_labels(text: str, profile: DialectProfile) -> Renumbered | Refused:
    """Drop every N label that nothing in the file references (design 6)."""
    parsed = _parse(text, profile)
    if isinstance(parsed, Refused):
        return parsed
    refs = _validate(parsed, profile)
    if isinstance(refs, Refused):
        return refs
    kept = {ref.target for ref in refs}
    new = [line.label if line.label in kept else None for line in parsed.program.lines]
    result = _relabel(parsed, profile, new)
    if isinstance(result, Renumbered):
        return Renumbered(result.text, {}, result.warnings)
    return result
