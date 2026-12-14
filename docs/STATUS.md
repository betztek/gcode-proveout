# Status

Last updated: 2026-12-14 (overnight sprint)

## Milestone

**Milestones 0-5 merged to `main` 2026-12-14 at the owner's request (PR #1).** D7 and D12
are answered; the other decisions in `DECISIONS-PENDING-REVIEW.md` stay open until the
owner says otherwise. Next: milestone 6 (packaging), on the owner's go.

| # | Milestone | State |
|---|---|---|
| 0 | Scaffold | done, merged 2026-12-14 |
| 1 | Transforms | done, merged 2026-12-14 |
| 2 | Diagnostics | done, merged 2026-12-14 |
| 3 | Program info | done, merged 2026-12-14 |
| 4 | Language server | done, merged 2026-12-14 |
| 5 | Client | done, merged 2026-12-14; never run inside VS Code (D14) |
| 6 | Packaging | built 2026-12-14 on PR #2 (Linux binary and `.vsix`); Windows binary needs a Windows machine; not signed off |

Checks: 172 Python tests (corpus included, NCMACRO_CORPUS or sibling clone with
`production` and `master` fetched), ruff, ruff format, mypy strict; client tsc, eslint,
13 vitest tests, tmgrammar fixture. All green at the last commit.

## What exists

- `transforms`: remove whitespace (optionally blank lines); renumber existing N; number every
  block; remove unreferenced N. Every edit re-parsed and compared with the original tree
  (labels mapped); refusal otherwise. Corpus: all 16 parsing files transform; whitespace is
  fuzzed by respacing; renumbering is stable and reversible; number-all then remove equals
  remove.
- `lint`: syntax, unknown-code, multiple-m (verified), g65-implied-decimal (verified),
  implied-decimal (assumed), goto-missing (assumed), undefined-variable. The corpus lints
  clean except head O0001/O0002 (the known nested parenthesis).
- `info`: tools (M06 with T, comment, H/D) and commanded extents per frame and axis, with
  gaps for everything not resolved. On the owner's macros it is mostly gaps (variables);
  running them through the ncmacro interpreter is the later route.
- `server`: pygls 3 over stdio; diagnostics, two commands, `gcodeProveout/programInfo`.
- `client`: grammar, language `haas-ngc` for `.nc`, commands with modal confirmation,
  Explorer view "G-code Program Info".

## 2026-12-14: milestone 6 (overnight sprint, PR #2)

- `packaging/build_server.py`: PyInstaller one-file server (13.1 MB on Linux).
  `uv run pytest -m packaging` builds it and talks LSP to it over stdio (initialize,
  diagnostics, shutdown).
- Client: bundled server lookup (D16); `.vscodeignore`; `npm --prefix client run
  package:linux` / `package:windows`; `test/vsix.test.ts` lists what vsce ships.
- README: install notes. D16-D18 new in the decisions file.
- A Linux x64 `.vsix` was built and inspected (`unzip -Z`); never installed in VS Code
  (D14). The Windows `.vsix` is not built: no Windows machine or CI runner here.

## 2026-12-13 (later): owner's answers

- D7: Windows and Linux. D12: S exempt from `implied-decimal` (manual 5.25, 9.1.81,
  PDF checked; ledger `s.integer_rpm`, assumed until the owner promotes it). Finding for
  ncmacro: its `word.implied_decimal` still makes `S1200` a tool error; the same citations
  apply there.

## Owner's to-do

- **Review PR #2 (milestone 6)**: decisions A-C in its description (D16-D18 here).
- **Windows build**: on a Windows PC with uv, Node.js and Git (and read access to
  cnc-macro-test): `uv sync --locked`, `uv run python packaging/build_server.py --dist
  client/server`, `npm --prefix client ci`, `npm --prefix client run package:windows`. Or
  allow a CI runner: that needs a repository secret with a token for cnc-macro-test
  (Settings > Secrets and variables > Actions), an owner item.
- **First install on Linux**: check that the server starts (D18, executable bit).

- **Machine test: R and Q without a decimal point in a block** (`behavior-ledger.md`,
  "Machine tests wanted"). The conformance trip does not cover it: `R1`/`Q1` appear only as
  G65 arguments there. Until tested, lint warns on `R1`/`Q1` as "not covered".

## Found in other repositories

- cnc-macro-test `main`: commit `7ff4381` dropped the end of `docs/design.md` (section 13
  rows, sections 14 and 15). Branch `claude/project-thread-herijn` (PR #8) already restores
  them; my duplicate restore (PR #9) was closed. Its branch here,
  `claude/project-thread-2sj2g7` in cnc-macro-test, is superseded apart from three findings
  for ncmacro: M06 has no profile role; a duplicate N blocks all editor diagnostics (no
  recovery); `G 00` with a space parses, which the ledger does not cover.
- ncmacro milestone 6 (`ncmacro.modal`) is on PR #8, unmerged: the extents scanner here
  should move onto it once merged (D9).
- A G65 block's `M` is an argument: an early renumber draft would have rewritten
  `G65 P10 M99.`'s program number. Caught by a test before commit.

## Next step

1. Owner reviews PR #2 (milestone 6) and D1-D18; builds the Windows `.vsix` (Owner's to-do).
2. After sign-off: arc extents (D8, manual 7.1.3 checked against the PDF), extents through
   `ncmacro.modal` once cnc-macro-test PR 8/12 merge (D9; PR 12 adds a per-line trace and an
   M06 `tool_change` role, which answers D13), workspace scan for cross-file N references (D4).
3. Bump the ncmacro pin when PR 12 lands: `S1200` is then whole RPM there too (`s.integer_rpm`).
