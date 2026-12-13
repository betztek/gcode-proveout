"""The language server (pygls): design 2. Thin: all logic lives in the pure modules."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from lsprotocol import types
from ncmacro.ledger import load_ledger
from ncmacro.profile import load_profile
from pygls.lsp.server import LanguageServer

from gcode_proveout import __version__
from gcode_proveout.info import analyze
from gcode_proveout.lint import Diagnostic, check
from gcode_proveout.transforms import (
    Refused,
    Renumbered,
    number_all,
    remove_labels,
    remove_whitespace,
    renumber,
)

PROFILE = load_profile("haas_ngc_mill")
LEDGER = load_ledger(PROFILE.id)
SOURCE = "gcode-proveout"
SCOPE = (
    "Commanded positions in program coordinates, per work offset. Not machine travel: no "
    "tool length, cutter radius or work offset values. Not a safety check. Calls and jumps "
    "are not followed; every gap is listed."
)
WHITESPACE_WARNING = (
    "relies on an assumed control behavior: spaces between words are optional "
    f"[{LEDGER['lex.no_space_keywords'].status}: lex.no_space_keywords]"
)
SEVERITY = {
    "error": types.DiagnosticSeverity.Error,
    "warning": types.DiagnosticSeverity.Warning,
    "information": types.DiagnosticSeverity.Information,
}

server = LanguageServer(
    SOURCE, __version__, text_document_sync_kind=types.TextDocumentSyncKind.Full
)


def to_lsp(d: Diagnostic) -> types.Diagnostic:
    """ncmacro positions are 1-based line and column; LSP is 0-based (ASCII only)."""
    return types.Diagnostic(
        range=types.Range(
            start=types.Position(line=d.line - 1, character=d.col - 1),
            end=types.Position(line=d.line - 1, character=max(d.end_col, d.col + 1) - 1),
        ),
        message=d.message,
        severity=SEVERITY[d.severity],
        code=d.rule,
        source=SOURCE,
    )


def _text(ls: LanguageServer, uri: str) -> str:
    return ls.workspace.get_text_document(uri).source


def _publish(ls: LanguageServer, uri: str) -> None:
    diagnostics = [to_lsp(d) for d in check(_text(ls, uri), PROFILE, LEDGER)]
    ls.text_document_publish_diagnostics(
        types.PublishDiagnosticsParams(uri=uri, diagnostics=diagnostics)
    )


@server.feature(types.TEXT_DOCUMENT_DID_OPEN)
def did_open(ls: LanguageServer, params: types.DidOpenTextDocumentParams) -> None:
    _publish(ls, params.text_document.uri)


@server.feature(types.TEXT_DOCUMENT_DID_CHANGE)
def did_change(ls: LanguageServer, params: types.DidChangeTextDocumentParams) -> None:
    _publish(ls, params.text_document.uri)


def _result(result: str | Renumbered | Refused, warnings: list[str]) -> dict[str, Any]:
    if isinstance(result, Refused):
        return {"status": "refused", "message": result.reason}
    if isinstance(result, Renumbered):
        return {"status": "edit", "text": result.text, "warnings": list(result.warnings)}
    return {"status": "edit", "text": result, "warnings": warnings}


def _options(args: tuple[Any, ...]) -> tuple[str, dict[str, Any]]:
    uri = str(args[0])
    options = args[1] if len(args) > 1 and isinstance(args[1], dict) else {}
    return uri, options


@server.command("gcodeProveout.renumber")
def renumber_command(ls: LanguageServer, *args: Any) -> dict[str, Any]:
    uri, options = _options(args)
    text = _text(ls, uri)
    mode = options.get("mode", "existing")
    start, step = int(options.get("start", 10)), int(options.get("step", 10))
    if mode == "existing":
        return _result(renumber(text, PROFILE, start=start, step=step), [])
    if mode == "all":
        return _result(number_all(text, PROFILE, start=start, step=step), [])
    if mode == "remove":
        return _result(remove_labels(text, PROFILE), [])
    return {"status": "refused", "message": f"unknown mode {mode!r}; no edit made"}


@server.command("gcodeProveout.removeWhitespace")
def remove_whitespace_command(ls: LanguageServer, *args: Any) -> dict[str, Any]:
    uri, options = _options(args)
    result = remove_whitespace(
        _text(ls, uri), PROFILE, blank_lines=bool(options.get("blankLines", False))
    )
    return _result(result, [WHITESPACE_WARNING])


@server.feature("gcodeProveout/programInfo")
def program_info(ls: LanguageServer, params: Any) -> dict[str, Any]:
    uri = params["uri"] if isinstance(params, dict) else params.uri
    info = analyze(_text(ls, uri), PROFILE)
    return {**asdict(info), "scope": SCOPE}


def main() -> None:
    server.start_io()


if __name__ == "__main__":
    main()
