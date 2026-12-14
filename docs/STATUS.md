# Status

Last updated: 2026-12-14

## Milestone

**Milestones 0-5 built in one session, none reviewed yet.** The owner was away; per the
project's autonomy rule, work went on and every open question is in
`DECISIONS-PENDING-REVIEW.md` (D1-D15). Branch `claude/project-thread-2sj2g7`; nothing is
on `main`. Stop here: milestone 6 (packaging) waits for the owner's review of 0-5.

| # | Milestone | State |
|---|---|---|
| 0 | Scaffold | done, not reviewed |
| 1 | Transforms | done, not reviewed |
| 2 | Diagnostics | done, not reviewed |
| 3 | Program info | done, not reviewed |
| 4 | Language server | done, not reviewed |
| 5 | Client | done, not reviewed; never run inside VS Code (D14) |
| 6 | Packaging | not started |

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

## 2026-12-13 (later): owner's answers

- D7: Windows and Linux. D12: S exempt from `implied-decimal` (manual 5.25, 9.1.81,
  PDF checked; ledger `s.integer_rpm`, assumed until the owner promotes it). Finding for
  ncmacro: its `word.implied_decimal` still makes `S1200` a tool error; the same citations
  apply there.

## Owner's to-do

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

1. Owner reviews D1-D15 and milestones 0-5; tries the extension with `F5` from `client/`
   (needs uv and the cnc-macro-test git access) or waits for milestone 6.
2. Milestone 6: PyInstaller server binary (OS per D7), `.vsix`, install notes.
3. Candidates after that: arc extents (D8, manual 7.1.3 checked against the PDF), running a
   macro through the ncmacro interpreter for resolved extents, workspace scan for
   cross-file N references (D4).
