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
  line) and `remove` are separate commands. `remove` keeps referenced labels instead of
  refusing **(chosen, changed while building)**: it is just as safe and lets a CAM file
  lose its noise numbers while macro labels stay.
- The owner's macros use N numbers as meaningful labels (N900 alarm blocks, N1xx steps).
  Renumbering them is legal but destroys that convention, so the command shows a
  confirmation with the mapping count before applying. **(chosen)**
- Refuse when the file has `M99 P` and no `M30` (it may be a subprogram), because an `M99 P` in a subprogram may jump to the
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

**Answered 2026-12-13: Windows and Linux.** Milestone 6 builds a Windows x64 and a Linux
x64 server binary (PyInstaller cannot cross-compile; the Windows build needs a Windows
machine or CI runner).

## D8. Arc extents

`G02`/`G03` can bulge past their endpoints. Options: compute the arc's extreme points from
I J K or R (needs the Haas arc rules, manual 7.1.3, as ledger entries) or mark the plane's
axes "may exceed" **(chosen for now)**. Computing arcs is the next step once 7.1.3 is
checked against the PDF.

## D9. Extents scanner here vs. ncmacro's modal core

Update 2026-12-13, found after building: ncmacro milestone 6 *is* under way on
cnc-macro-test branch `claude/project-thread-herijn` (draft PR #8, stacked on #7, not
merged): `ncmacro.modal` (core, tracker, commands, unknown) and safety invariants. Once it is
on `main`, the scanner here should be replaced by it (bump the ncmacro pin), which also gets
G-code groups from the profile instead of the list in `info.py`.

Original options:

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

## D12. Implied-decimal warnings on CAM output

**Answered 2026-12-13 by the owner: S is exempt.** Manual 5.25 and 9.1.81 (PDF checked)
support it; ledger `s.integer_rpm`. F still warns (Setting 77, 9.1.47). 2026-12-14, owner asked whether R, Q etc. are always
ten-thousandths: the PDF search found Setting 162's list (X Y Z A B C E I J K U W, 9.1.81),
Setting 77 for F (9.1.47), G04 P10 = 10 ms vs P10. = 10 s (7.1.4 note) and the G65 table
(6.44, arguments only). Nothing for R, Q or other block words. Messages now say which case
applies; R and Q keep warning as "not covered". A one-line MDI test would settle R (machine
test candidate).

The `implied-decimal` rule follows ncmacro's `word.implied_decimal`: a nonzero literal
without a decimal point on a non-integer address (X, Y, Z, F, S, ...) warns. On the owner's
machine (Setting 162 Off) `X1` is 0.0001" (0.0025 mm), so the rule matters. It also fires on
`S1200` and `F50`, common in CAM output. Options: keep it for every non-integer address
**(chosen: follows the ledger)**, or exempt S. Exempting S needs a manual section on how
Setting 162 treats S.

## D13. M06 known by number

The ncmacro profile gives M06 no role, and its rule is "act by role, never by number". The
tools view uses M06 by number (ledger `tool.t_m06`, assumed) **(chosen)** and the finding is
recorded in cnc-macro-test STATUS: a `tool_change` role there would remove it.

## D14. No extension-host tests in this environment

VS Code cannot be downloaded here (host not on the network allowlist), so
`@vscode/test-electron` cannot run. The client is split so its logic is pure and
unit-tested; `extension.ts` is glue, untested until it runs on a machine with VS Code.
**(chosen)** Question: try it on the shop or home PC (`F5` from `client/`), or add a CI job
with VS Code later?

## D15. Info view refresh

On save and on switching editors, not on every keystroke **(chosen)**: the program info is a
deliberate look, and stale-while-typing is visible because the view refreshes on save.
Diagnostics do update on every change.

## D16. One .vsix per platform (claude, 2026-12-14, unreviewed)

Milestone 6. Options: one `.vsix` holding both binaries (about 27 MB), or a platform-specific
`.vsix` per target (`vsce --target linux-x64` / `win32-x64`) with the server at
`server/gcode-proveout-server[.exe]` **(chosen)**: half the size, and VS Code refuses a
`.vsix` built for another platform instead of starting a server that cannot run. Lookup
order in the client: `gcodeProveout.server.path`, then the bundled server, then the uv
development checkout. Undo: `bundledServerPath` in `client/src/serverCommand.ts`.

## D17. README and LICENSE copied into client/ (claude, 2026-12-14, unreviewed)

vsce packages the README and LICENSE of the extension folder (`client/`). Options: copy
them at package time (a build step that can be skipped), symlinks (break on Windows
checkouts), or committed copies kept equal to the repository's by a test **(chosen)**.
Edit the root files and copy them over; `npm run check` fails until they match.

## D18. Linux server executable bit (claude, 2026-12-14, unreviewed)

The `.vsix` stores the Linux server with mode 755 (checked with `unzip -Z`). Whether VS Code
keeps that mode when it installs a `.vsix` is **assumed**, not tested here (D14). If it does
not, the server fails to start with a permission error; the fix is a `chmod` in the client
before starting it. To check on the first install on Linux.
Related: the one-file binary unpacks itself to the temp folder on every start; a Linux
machine with `/tmp` mounted `noexec` would fail. Folder mode (`--onedir`) avoids both
issues at the cost of many files in the `.vsix`. Kept one-file until a machine shows a need.
