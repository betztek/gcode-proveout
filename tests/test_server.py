"""The language server end to end, over stdio, as VS Code would talk to it: design 2."""

from __future__ import annotations

import asyncio
import sys
from collections.abc import AsyncIterator
from typing import Any

import pytest
import pytest_asyncio
from lsprotocol import types
from pygls.lsp.client import LanguageClient

URI = "file:///shop/O1000.nc"


class Client(LanguageClient):
    def __init__(self) -> None:
        super().__init__("test-client", "0")
        self.diagnostics: asyncio.Queue[types.PublishDiagnosticsParams] = asyncio.Queue()


@pytest_asyncio.fixture
async def client() -> AsyncIterator[Client]:
    c = Client()

    @c.feature(types.TEXT_DOCUMENT_PUBLISH_DIAGNOSTICS)
    def _publish(params: types.PublishDiagnosticsParams) -> None:
        c.diagnostics.put_nowait(params)

    await c.start_io(sys.executable, "-m", "gcode_proveout.server")
    await c.initialize_async(
        types.InitializeParams(capabilities=types.ClientCapabilities(), process_id=None)
    )
    c.initialized(types.InitializedParams())
    yield c
    await c.shutdown_async(None)
    c.exit(None)
    await c.stop()  # type: ignore[no-untyped-call]  # pygls 3.0 leaves it untyped


def _open(client: Client, text: str) -> None:
    client.text_document_did_open(
        types.DidOpenTextDocumentParams(
            text_document=types.TextDocumentItem(
                uri=URI, language_id="haas-ngc", version=1, text=text
            )
        )
    )


async def _command(client: Client, name: str, *args: Any) -> Any:
    return await client.workspace_execute_command_async(
        types.ExecuteCommandParams(command=name, arguments=list(args))
    )


@pytest.mark.asyncio
async def test_opening_a_file_publishes_located_diagnostics(client: Client) -> None:
    _open(client, "O1000\nM05 M09\nM30\n")
    params = await asyncio.wait_for(client.diagnostics.get(), 10)
    (diag,) = params.diagnostics
    assert diag.code == "multiple-m"
    assert diag.source == "gcode-proveout"
    assert diag.severity == types.DiagnosticSeverity.Error
    assert diag.range.start == types.Position(line=1, character=4)


@pytest.mark.asyncio
async def test_renumber_command_returns_the_new_text_and_warnings(client: Client) -> None:
    _open(client, "O1000\nN5 G00 X1.\nGOTO5\nM30\n")
    result = await _command(client, "gcodeProveout.renumber", URI, {"mode": "existing"})
    assert result["status"] == "edit"
    assert result["text"] == "O1000\nN10 G00 X1.\nGOTO10\nM30\n"
    assert result["warnings"]


@pytest.mark.asyncio
async def test_a_refused_transform_says_why_and_returns_no_text(client: Client) -> None:
    _open(client, "O1000\nN5 #1 = 5.\nGOTO#1\nM30\n")
    result = await _command(client, "gcodeProveout.renumber", URI, {"mode": "existing"})
    assert result["status"] == "refused"
    assert "computed" in result["message"]
    assert "text" not in result


@pytest.mark.asyncio
async def test_remove_whitespace_command(client: Client) -> None:
    _open(client, "O1000\n G00 X1. \n\nM30\n")
    result = await _command(client, "gcodeProveout.removeWhitespace", URI, {"blankLines": True})
    assert result == {
        "status": "edit",
        "text": "O1000\nG00X1.\nM30\n",
        "warnings": [
            "relies on an assumed control behavior: spaces between words are optional "
            "[assumed: lex.no_space_keywords]"
        ],
    }


@pytest.mark.asyncio
async def test_program_info_request(client: Client) -> None:
    _open(client, "O1000\nT2 M06 (DRILL)\nG90 G54 G00 X1. Y2.\nM30\n")
    info = await client.protocol.send_request_async("gcodeProveout/programInfo", {"uri": URI})
    assert info.tools[0].tool == 2
    assert info.tools[0].comment == "DRILL"
    assert {(e.frame, e.axis, e.low, e.high) for e in info.extents} == {
        ("G54", "X", 1.0, 1.0),
        ("G54", "Y", 2.0, 2.0),
    }
    assert info.gaps
    assert "Not machine travel" in info.scope
