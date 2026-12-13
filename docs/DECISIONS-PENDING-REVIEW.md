# Decisions pending the owner's review

Each entry: the question, the options, the reasoning, the choice made so work could go on.
An entry stays here until the owner answers; then it moves to `design.md` (accepted) or is
reworked (rejected). Recommended option is marked **(chosen)**.

## D1. Architecture: Python server on ncmacro, or a TypeScript-only extension?

- A **(chosen)**: thin TypeScript client plus a Python language server (pygls) that
  imports ncmacro. This is what cnc-macro-test design section 15 (2026-11-27, owner's
  update) already says the extension will do.
- B: all TypeScript, reimplementing the lexer. Simpler to ship, but two lexers to keep in
  agreement, which design 14 there rejected.

Reasoning: A reuses the fail-closed parser, profile and ledger; the cost is shipping a
Python binary (milestone 6, PyInstaller, which ncmacro already tests for).

## D2. How the server gets ncmacro

- A **(chosen)**: git dependency pinned to a commit of cnc-macro-test `main`
  (`a4553aa`, 2026-12-08). Bumped on purpose, with the corpus tests rerun.
- B: path dependency on a sibling clone. Breaks on any other machine.
- C: publish ncmacro to PyPI. Not before it is open-sourced; the owner's call.

Note: cnc-macro-test is private, so installing needs GitHub access until it goes public.

## D3. Which files the extension claims

- A **(chosen)**: `.nc` only (the owner's programs and the Haas default), language id
  `haas-ngc`. Others (`.tap`, `.ngc`, `.gcode`) through `files.associations`.
- B: all common G-code extensions. Would apply Haas rules to files from other controls.

## D4. Renumbering rules

Questions: start and step; which lines get N; what to do about references the command
cannot see.

- Start 10, step 10 **(chosen)**, both settable. Haas CAM posts commonly use 1/1 or 10/10;
  10/10 leaves room for hand edits.
- Mode `existing` is the default **(chosen)**: only lines that already carry N are
  renumbered, references in the file are rewritten. Modes `all` (number every statement
  line) and `remove` (drop unreferenced N) are separate commands.
- The owner's macros use N numbers as meaningful labels (N900 alarm blocks, N1xx steps).
  Renumbering them is legal but destroys that convention, so the command shows a
  confirmation with the mapping count before applying. **(chosen)**
- Refuse when the file has `M99 P` and looks like a subprogram (contains `M99` without P
  as a return, or has no `M30`), because an `M99 P` in a subprogram may jump to the
  caller's N (manual 8.1.42, example; assumed). **(chosen)** Alternative: allow with a
  warning.
- Cross-file references (another program's `M99 P` targeting this file): cannot be seen;
  every run warns. **(chosen)** Alternative: scan the workspace folder for `M98 P<this
  O-number>` callers. Deferred until wanted.

## D5. Largest N number

The manual copy checked so far gives no N range. Options: refuse above 99999 (five
digits, a common Fanuc-family limit; assumed) **(chosen)**, or no limit. Ledger entry
`n.max` (assumed). Needs a manual section or a machine test.

## D6. Files that do not parse

ncmacro's parser stops at the first error (its design 14 decision: no recovery yet).

- A **(chosen)**: show that one error; tree-based lint and the info view report "file did
  not parse: line n"; token-level rules still run if the lexer succeeds.
- B: write a recovering parser here. Rejected: a second parser is what design 14/15 there
  avoids. If real use shows the need, it goes into ncmacro (line-by-line recovery).

Effect: CAM programs with lower-case letters, `;`, or constructs ncmacro does not accept
get a single error and no info. That is fail-closed but may be noisy; real files will tell.

## D7. Shipping the server

- A **(chosen)**, milestone 6: PyInstaller binary per platform inside the `.vsix`
  (Windows x64 first: the owner's shop PC is assumed Windows; question below).
- Development: `gcodeProveout.server.path` or `uv run gcode-proveout-server`.

Question for the owner: which OS runs VS Code at the shop and at home?

## D8. Arc extents

`G02`/`G03` can bulge past their endpoints. Options: compute the arc's extreme points from
I J K or R (needs the Haas arc rules, manual 7.1.3, as ledger entries) or mark the plane's
axes "may exceed" **(chosen for now)**. Computing arcs is the next step once 7.1.3 is
checked against the PDF.

## D9. Extents scanner here vs. ncmacro's modal core

ncmacro milestone 6 (not started) builds the modal core. Options:

- A **(chosen)**: a small static scanner in this repository that understands only G00,
  G01, G02, G03, G17, G90, G91, G53, G54-G59, G154, and marks everything else unknown.
  Replaced by `ncmacro.modal` when it exists.
- B: wait for ncmacro milestone 6. Delays the feature the owner asked for.
- C: build `ncmacro.modal` now in cnc-macro-test. Jumps that project's milestone order.

## D10. Severity of "code not in profile"

The Haas profile defines only the G and M codes the macros use. A CAM program (G02, G41,
G81, G187...) would light up. Options: warning "not checked by this extension"
**(chosen)**, information, or error. Error would match ncmacro's run behavior but the
editor is not running the program.

## D11. Info panel location

Tree view in the Explorer side bar **(chosen)**, refreshed on save and on switching
editors. Alternatives: a webview panel, hover text. Tree view is native and works on a
narrow window.
