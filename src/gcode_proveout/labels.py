"""N labels and the references to them (ledger `n.references`). Pure."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace

from ncmacro.nodes import Block, Goto, If, Line, Number, Program, Statement


def _goto(goto: Goto, mapping: Mapping[int, int]) -> Goto:
    target = goto.target
    if isinstance(target, Number) and int(target.text) in mapping:
        return replace(goto, target=replace(target, text=str(mapping[int(target.text)])))
    return goto


def _statement(stmt: Statement | Goto, mapping: Mapping[int, int]) -> Statement | Goto:
    if isinstance(stmt, Goto):
        return _goto(stmt, mapping)
    if isinstance(stmt, If):
        body = _statement(stmt.body, mapping)
        assert isinstance(body, Goto | If | Block)
        return replace(stmt, body=body)
    if isinstance(stmt, Block) and stmt.goto is not None:
        return replace(stmt, goto=_goto(stmt.goto, mapping))
    return stmt


def _line(line: Line, mapping: Mapping[int, int]) -> Line:
    label = mapping.get(line.label, line.label) if line.label is not None else None
    statement = line.statement
    if statement is not None:
        new = _statement(statement, mapping)
        assert not isinstance(new, Goto)
        statement = new
    return replace(line, label=label, statement=statement)


def relabel(program: Program, mapping: Mapping[int, int]) -> Program:
    """The program with labels and literal references renamed by ``mapping``."""
    return replace(program, lines=tuple(_line(line, mapping) for line in program.lines))
