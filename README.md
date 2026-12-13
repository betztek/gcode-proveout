# gcode-proveout

A VS Code extension for Haas NGC mill G-code and macro programs: highlighting, lint
diagnostics, a program info view (tools used, commanded extents per axis) and G-code
transforms (renumber N words, remove whitespace). The checks come from
[ncmacro](https://github.com/betztek/cnc-macro-test).

**Status: early (milestone 0).** See `docs/STATUS.md` and `docs/design.md`.

## The extension does not replace a prove-out

Diagnostics check a short list of rules, several of which rest on assumed control behavior
(each message says which). The info view shows commanded positions in program coordinates:
not machine travel, not tool length, not cutter radius, not work offset values, and it lists
what it could not resolve. No diagnostics means only that none of these rules fired. Prove
out every program on the machine with the care you would use without this tool: single
block, rapid override down, hand on feed hold.

Transforms refuse to edit when they cannot prove the edited program means the same as the
original, but they see one file only. Another program can refer to this file's N numbers.

## Development

```
uv sync --locked
uv run pytest && uv run ruff check && uv run ruff format --check && uv run mypy
npm --prefix client ci && npm --prefix client run check
```

The server depends on ncmacro by git commit; cnc-macro-test must be reachable.

License: MIT.
