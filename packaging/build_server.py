"""Build the frozen language server for the platform this runs on (milestone 6, D7).

PyInstaller cannot cross-compile: run this on Linux for the Linux binary and on Windows
for the Windows one. Usage::

    uv run python packaging/build_server.py --dist client/server

The result is one file, ``gcode-proveout-server`` (``.exe`` on Windows). ncmacro brings
its profile and ledger files through its own PyInstaller hook (cnc-macro-test design 15).
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
NAME = "gcode-proveout-server"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dist", type=Path, required=True, help="output folder")
    parser.add_argument("--work", type=Path, default=HERE / "build", help="scratch folder")
    args = parser.parse_args(argv)
    command = [
        sys.executable, "-m", "PyInstaller", "--log-level", "WARN", "--noconfirm",
        "--onefile", "--name", NAME,
        "--distpath", str(args.dist), "--workpath", str(args.work), "--specpath", str(args.work),
        str(HERE / "server_entry.py"),
    ]  # fmt: skip
    return subprocess.run(command, check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
