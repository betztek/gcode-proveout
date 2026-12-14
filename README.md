# gcode-proveout

A VS Code extension for Haas NGC mill G-code and macro programs: highlighting, lint
diagnostics, a program info view (tools used, commanded extents per axis) and G-code
transforms (renumber N words, remove whitespace). The checks come from
[ncmacro](https://github.com/betztek/cnc-macro-test).

**Status: early, not yet reviewed.** See `docs/STATUS.md` and `docs/design.md`.

## What the diagnostics check

| Rule | What it means | Rests on |
|---|---|---|
| `syntax` | ncmacro cannot read the file (first error only) | ncmacro grammar |
| `unknown-code` | G or M code the Haas profile does not define: not checked | profile |
| `multiple-m` | two M codes in a block | verified on the owner's machine (alarm 339) |
| `g65-implied-decimal` | `G65 ... X6` passes 0.0006 | verified, manual 6.44 |
| `implied-decimal` | `X10`, `F50`, `R1` without a decimal point; the message says how the letter reads (X Y Z A B C E I J K U W: Setting 162, Off = `X10` is X.0010; F: Setting 77; R, Q: not stated in the manual). S is exempt (whole RPM) | manual 9.1.81, 9.1.47, 5.25 |
| `goto-missing` | GOTO, M97 P, M99 P to an N not in the file | assumed |
| `undefined-variable` | `#n` outside the Haas variable map | profile |

Not checked, among much else: motion, feeds and speeds, tool lengths, work offsets, travel
limits, what a macro does when it runs.

## The extension does not replace a prove-out

Diagnostics check a short list of rules, several of which rest on assumed control behavior
(each message says which). The info view shows commanded positions in program coordinates:
not machine travel, not tool length, not cutter radius, not work offset values, and it lists
what it could not resolve. No diagnostics means only that none of these rules fired. Prove
out every program on the machine with the care you would use without this tool: single
block, rapid override down, hand on feed hold.

Transforms refuse to edit when they cannot prove the edited program means the same as the
original, but they see one file only. Another program can refer to this file's N numbers.

## Install

The extension ships as one `.vsix` file per platform, with the language server inside: no
Python needed. In VS Code: Extensions view, `...` menu, **Install from VSIX...**, pick the
file. Or from a terminal: `code --install-extension gcode-proveout-linux-x64-0.0.1.vsix`.
Open any `.nc` file; the language shows as Haas NGC G-code in the status bar.

Building the `.vsix` (on the platform it is for; PyInstaller cannot cross-compile):

```
uv sync --locked
uv run python packaging/build_server.py --dist client/server
npm --prefix client ci
npm --prefix client run package:linux      # or package:windows, on Windows
```

On Windows the same commands work in PowerShell with uv, Node.js and Git installed; the
server comes out as `client/server/gcode-proveout-server.exe`. To use a server built
elsewhere, set `gcodeProveout.server.path`.

## Development

```
uv sync --locked
uv run pytest && uv run ruff check && uv run ruff format --check && uv run mypy
npm --prefix client ci && npm --prefix client run check
```

The server depends on ncmacro by git commit; cnc-macro-test must be reachable.

License: MIT.
