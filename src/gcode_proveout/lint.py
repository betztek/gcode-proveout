"""Lint rules: design 5. Pure: text and profile in, diagnostics out.

Each rule names the ledger behavior it rests on and says in its message whether that
behavior is verified or assumed. No diagnostics means only that no rule fired.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, fields, is_dataclass

from ncmacro.ledger import Ledger, load_ledger
from ncmacro.nodes import Block, Goto, If, Number, Program, Statement, Unary, VarRef, Word
from ncmacro.parser import parse
from ncmacro.profile import DialectProfile
from ncmacro.source import NcSyntaxError

from gcode_proveout.labels import is_macro_call, references

AXIS_LIKE_EXEMPT = frozenset("NOS")
"""N and O are not values; S is whole RPM (manual 5.25; not in Setting 162, 9.1.81).
Ledger `s.integer_rpm` (assumed)."""


@dataclass(frozen=True, slots=True)
class Diagnostic:
    rule: str
    severity: str
    """``error``, ``warning`` or ``information``."""
    line: int
    col: int
    end_col: int
    message: str


def _status(ledger: Ledger, behavior: str) -> str:
    b = ledger[behavior]
    if b.status != "verified" or not b.evidence:
        return f"[assumed: {behavior}]"
    e = b.evidence[0]
    where = f"{e.doc} {e.ref}" if e.kind == "manual" else f"machine {e.date}"
    return f"[verified: {where}]"


def _walk(node: object) -> Iterator[object]:
    yield node
    if isinstance(node, tuple):
        for item in node:
            yield from _walk(item)
    elif is_dataclass(node) and not isinstance(node, type):
        for f in fields(node):
            if f.name != "span":
                yield from _walk(getattr(node, f.name))


def _blocks(stmt: Statement | Goto) -> Iterator[Block]:
    if isinstance(stmt, If):
        yield from _blocks(stmt.body)
    elif isinstance(stmt, Block):
        yield stmt


def _literal(word: Word) -> tuple[Number, bool] | None:
    """The word's literal number and whether it is negative, if it is a literal."""
    operand = word.operand
    negative = False
    if isinstance(operand, Unary) and isinstance(operand.operand, Number):
        negative = operand.op == "-"
        operand = operand.operand
    return (operand, negative) if isinstance(operand, Number) else None


SETTING_162_LETTERS = frozenset("XYZABCEIJKUW")
"""Letters Setting 162 governs (manual 9.1.81, PDF checked 2026-12-13)."""


def _implied_meaning(letter: str, written: str, literal: Number, negative: bool) -> str:
    if letter in SETTING_162_LETTERS:
        value = int(literal.text) * 0.0001
        sign = "-" if negative else ""
        return (
            f"{written} = {letter}{sign}{value:.4f} with Setting 162 Off, {letter}{sign}"
            f"{int(literal.text)}. with it On (manual 9.1.81)"
        )
    if letter == "F":
        return "its feed depends on Setting 77 Scale Integer F (manual 9.1.47)"
    return (
        "the manual's settings (162, 77) do not cover this letter, so how it reads is not covered"
    )


def _diag(rule: str, severity: str, word: Word | VarRef, message: str) -> Diagnostic:
    span = word.span
    return Diagnostic(rule, severity, span.line, span.col, span.end_col, message)


def _block_rules(block: Block, profile: DialectProfile, ledger: Ledger) -> Iterator[Diagnostic]:
    words = [item for item in block.items if isinstance(item, Word)]
    macro_call = is_macro_call(block, profile)
    m_words = []
    for word in words:
        lit = _literal(word)
        if (
            word.letter in ("G", "M")
            and lit is not None
            and not (macro_call and word.letter == "M")
        ):
            code = int(float(lit[0].text))
            table = profile.gcodes if word.letter == "G" else profile.mcodes
            if code not in table:
                yield _diag(
                    "unknown-code",
                    "warning",
                    word,
                    f"{word.letter}{lit[0].text} is not defined in the {profile.id} profile; "
                    "not checked by this extension",
                )
        if word.letter == "M" and not macro_call:
            m_words.append(word)
        if lit is None or lit[0].has_decimal or float(lit[0].text) == 0:
            continue
        literal, negative = lit
        if macro_call and word.letter in profile.g65.implied_decimal:
            scale = profile.g65.implied_decimal[word.letter]
            if scale != 1.0:
                value = (-1 if negative else 1) * int(literal.text) * scale
                written = f"{word.letter}{'-' if negative else ''}{literal.text}"
                yield _diag(
                    "g65-implied-decimal",
                    "warning",
                    word,
                    f"{written} passes as {value:.4f}".rstrip("0").rstrip(".")
                    + f"; write {written}. for whole units "
                    + _status(ledger, "g65.implied_decimal"),
                )
        elif (
            not macro_call
            and word.letter not in profile.syntax.integer_addresses
            and word.letter not in AXIS_LIKE_EXEMPT
        ):
            written = f"{word.letter}{'-' if negative else ''}{literal.text}"
            yield _diag(
                "implied-decimal",
                "warning",
                word,
                f"{written} has no decimal point; "
                + _implied_meaning(word.letter, written, literal, negative)
                + " "
                + _status(ledger, "word.implied_decimal"),
            )
    for extra in m_words[1:]:
        yield _diag(
            "multiple-m",
            "error",
            extra,
            "more than one M code in a block " + _status(ledger, "block.one_m_code"),
        )


def _program_rules(
    program: Program, profile: DialectProfile, ledger: Ledger
) -> Iterator[Diagnostic]:
    seen: dict[int, int] = {}
    for line in program.lines:
        if line.label is not None:
            seen[line.label] = line.span.line
        if line.statement is not None:
            for block in _blocks(line.statement):
                yield from _block_rules(block, profile, ledger)
    for ref in references(program, profile):
        if ref.target is not None and ref.target not in seen:
            span = ref.expr.span
            yield Diagnostic(
                "goto-missing",
                "error",
                span.line,
                span.col,
                span.end_col,
                f"{ref.kind} to N{ref.target}, which is not in this program "
                + _status(ledger, "goto.missing"),
            )
    for node in _walk(program.lines):
        if isinstance(node, VarRef) and isinstance(node.target, int) and node.target != 0:
            canonical = profile.variables.canonical(node.target)
            if profile.variables.find(canonical) is None:
                yield _diag(
                    "undefined-variable",
                    "warning",
                    node,
                    f"#{node.target} is not in the {profile.id} variable map",
                )


def check(text: str, profile: DialectProfile, ledger: Ledger | None = None) -> list[Diagnostic]:
    """Diagnostics for one program file, in file order."""
    ledger = ledger or load_ledger(profile.id)
    try:
        parsed = parse(text, profile)
    except NcSyntaxError as exc:
        return [
            Diagnostic(
                "syntax",
                "error",
                exc.line,
                exc.col,
                exc.col + 1,
                f"{exc.message} [ncmacro grammar]",
            )
        ]
    found = list(_program_rules(parsed.program, profile, ledger))
    return sorted(found, key=lambda d: (d.line, d.col))
