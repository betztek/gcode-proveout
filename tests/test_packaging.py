"""The frozen server works with no Python installed (milestone 6, D7).

Slow (PyInstaller build), so it is opt-in: ``uv run pytest -m packaging``. Run it before
signing off a milestone or building a ``.vsix``. The binary is built by the same script the
release uses (``packaging/build_server.py``) and then spoken to over stdio, as VS Code does.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
from pathlib import Path
from typing import IO, Any

import pytest

pytestmark = pytest.mark.packaging

ROOT = Path(__file__).parent.parent
BUILD = ROOT / "packaging" / "build_server.py"
EXE = "gcode-proveout-server.exe" if sys.platform == "win32" else "gcode-proveout-server"


def _send(stream: IO[bytes], message: dict[str, Any]) -> None:
    body = json.dumps(message).encode()
    stream.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
    stream.flush()


def _receive(stream: IO[bytes]) -> dict[str, Any]:
    length = 0
    while (line := stream.readline()) not in (b"\r\n", b""):
        name, _, value = line.decode().partition(":")
        if name.lower() == "content-length":
            length = int(value)
    assert length, "server closed the stream"
    message: dict[str, Any] = json.loads(stream.read(length))
    return message


def _until(stream: IO[bytes], predicate: Any) -> dict[str, Any]:
    for _ in range(50):
        message = _receive(stream)
        if predicate(message):
            return message
    raise AssertionError("expected message never arrived")


def test_the_frozen_server_answers_initialize_and_publishes_diagnostics(
    tmp_path: Path,
) -> None:
    pytest.importorskip("PyInstaller")
    build = subprocess.run(
        [sys.executable, str(BUILD), "--dist", str(tmp_path / "dist"),
         "--work", str(tmp_path / "work")],
        capture_output=True, text=True, check=False,
    )  # fmt: skip
    assert build.returncode == 0, build.stderr[-2000:]
    binary = tmp_path / "dist" / EXE
    assert binary.is_file()

    server = subprocess.Popen(
        [str(binary)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
    )
    watchdog = threading.Timer(120, server.kill)  # a hung server fails the test, not the run
    watchdog.start()
    assert server.stdin is not None
    assert server.stdout is not None
    try:
        params: dict[str, Any] = {"processId": None, "rootUri": None, "capabilities": {}}
        _send(server.stdin, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": params})
        init = _until(server.stdout, lambda m: m.get("id") == 1)
        assert init["result"]["serverInfo"]["name"] == "gcode-proveout"
        _send(server.stdin, {"jsonrpc": "2.0", "method": "initialized", "params": {}})
        uri = "file:///tmp/O1234.nc"
        text = "%\nO1234\nG00 X1. Q\nM30\n%\n"
        document = {"uri": uri, "languageId": "haas-ngc", "version": 1, "text": text}
        _send(
            server.stdin,
            {"jsonrpc": "2.0", "method": "textDocument/didOpen",
             "params": {"textDocument": document}},
        )  # fmt: skip
        published = _until(
            server.stdout, lambda m: m.get("method") == "textDocument/publishDiagnostics"
        )
        assert published["params"]["uri"] == uri
        codes = [d.get("code") for d in published["params"]["diagnostics"]]
        assert codes == ["syntax"]
        _send(server.stdin, {"jsonrpc": "2.0", "id": 3, "method": "gcodeProveout/programInfo",
                             "params": {"uri": uri}})  # fmt: skip
        info = _until(server.stdout, lambda m: m.get("id") == 3)
        assert "Not a safety check" in info["result"]["scope"]
        _send(server.stdin, {"jsonrpc": "2.0", "id": 2, "method": "shutdown"})
        _until(server.stdout, lambda m: m.get("id") == 2)
        _send(server.stdin, {"jsonrpc": "2.0", "method": "exit"})
        assert server.wait(timeout=20) == 0
    finally:
        watchdog.cancel()
        if server.poll() is None:
            server.kill()
            server.wait()
