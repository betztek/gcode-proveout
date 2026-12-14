"""N labels and the references to them (ledger `n.references`). Pure.

References: ``GOTOn`` (alone, in a block, in ``IF``), and the P word of a block with the
M code whose profile role is ``local_sub_call`` (M97) or ``return`` (M99): manual 6.93,
6.95, 8.1.40, 8.1.42.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace

from ncmacro.nodes import Block, Expr, Goto, If, Line, Number, Program, Statement, Word
from ncmacro.profile import DialectProfile

LABEL_ROLES = {"local_sub_call": "M97", "return": "M99"}


@dataclass(frozen=True, slots=True)
class Reference:
    kind: str
    """``GOTO``, ``M97`` or ``M99``."""
    line: int
    """1-based file line."""
    target: int | None
    """The N number, or None when it is computed (a variable or expression)."""
    expr: Expr


def is_macro_call(block: Block, profile: DialectProfile) -> bool:
    """A G65 block: its other words are arguments (ledger ``g65.letter_map``)."""
    for item in block.items:
        if isinstance(item, Word) and item.letter == "G" and isinstance(item.operand, Number):
            spec = profile.gcodes.get(int(float(item.operand.text)))
            if spec is not None and spec.role == "macro_call":
                return True
    return False


def _m_role(block: Block, profile: DialectProfile) -> str | None:
    if is_macro_call(block, profile):
        return None
    for item in block.items:
        if isinstance(item, Word) and item.letter == "M" and isinstance(item.operand, Number):
            spec = profile.mcodes.get(int(float(item.operand.text)))
            if spec is not None and spec.role in LABEL_ROLES:
                return LABEL_ROLES[spec.role]
    return None


def _literal(expr: Expr) -> int | None:
    if isinstance(expr, Number) and expr.text.isdigit():
        return int(expr.text)
    return None


def _statement_refs(
    stmt: Statement | Goto, line: int, profile: DialectProfile
) -> Iterator[Reference]:
    if isinstance(stmt, Goto):
        yield Reference("GOTO", line, _literal(stmt.target), stmt.target)
    elif isinstance(stmt, If):
        yield from _statement_refs(stmt.body, line, profile)
    elif isinstance(stmt, Block):
        kind = _m_role(stmt, profile)
        if kind is not None:
            for item in stmt.items:
                if isinstance(item, Word) and item.letter == "P":
                    yield Reference(kind, line, _literal(item.operand), item.operand)
        if stmt.goto is not None:
            yield from _statement_refs(stmt.goto, line, profile)


def references(program: Program, profile: DialectProfile) -> list[Reference]:
    """Every reference to an N label in the program, in file order."""
    refs: list[Reference] = []
    for line in program.lines:
        if line.statement is not None:
            refs.extend(_statement_refs(line.statement, line.span.line, profile))
    return refs


def _number(expr: Expr, mapping: Mapping[int, int]) -> Expr:
    target = _literal(expr)
    if target is not None and target in mapping:
        assert isinstance(expr, Number)
        return replace(expr, text=str(mapping[target]))
    return expr


def _statement(
    stmt: Statement | Goto, mapping: Mapping[int, int], profile: DialectProfile
) -> Statement | Goto:
    if isinstance(stmt, Goto):
        return replace(stmt, target=_number(stmt.target, mapping))
    if isinstance(stmt, If):
        body = _statement(stmt.body, mapping, profile)
        assert isinstance(body, Goto | If | Block)
        return replace(stmt, body=body)
    if isinstance(stmt, Block):
        items = stmt.items
        if _m_role(stmt, profile) is not None:
            items = tuple(
                replace(item, operand=_number(item.operand, mapping))
                if isinstance(item, Word) and item.letter == "P"
                else item
                for item in items
            )
        goto = stmt.goto
        if goto is not None:
            goto = replace(goto, target=_number(goto.target, mapping))
        return replace(stmt, items=items, goto=goto)
    return stmt


def _line(line: Line, mapping: Mapping[int, int], profile: DialectProfile) -> Line:
    label = mapping.get(line.label, line.label) if line.label is not None else None
    statement = line.statement
    if statement is not None:
        new = _statement(statement, mapping, profile)
        assert not isinstance(new, Goto)
        statement = new
    return replace(line, label=label, statement=statement)


def relabel(program: Program, mapping: Mapping[int, int], profile: DialectProfile) -> Program:
    """The program with labels and literal references renamed by ``mapping``."""
    lines = tuple(_line(line, mapping, profile) for line in program.lines)
    return replace(program, lines=lines)


def _blocks(stmt: Statement | Goto) -> Iterator[Block]:
    if isinstance(stmt, If):
        yield from _blocks(stmt.body)
    elif isinstance(stmt, Block):
        yield stmt


def m_codes(program: Program, profile: DialectProfile) -> set[int]:
    """The literal M code numbers the program uses (G65 arguments excluded)."""
    found: set[int] = set()
    for line in program.lines:
        if line.statement is None:
            continue
        for block in _blocks(line.statement):
            if is_macro_call(block, profile):
                continue
            for item in block.items:
                if (
                    isinstance(item, Word)
                    and item.letter == "M"
                    and isinstance(item.operand, Number)
                ):
                    found.add(int(float(item.operand.text)))
    return found
