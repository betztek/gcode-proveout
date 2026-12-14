# gcode-proveout

VS Code extension (MIT) for Haas NGC mill G-code and macro programs: syntax highlighting,
lint diagnostics, a program info panel (tools used, commanded extents per axis) and
G-code manipulation commands (renumber N words, remove whitespace). The checks come from
`ncmacro` (repository betztek/cnc-macro-test), which this project imports and never
reimplements (cnc-macro-test `docs/design.md` sections 14-15). First target: Haas NGC mill,
software 100.24.000.1111, inch. Later: the controls ncmacro adds profiles for.

A wrong answer from this tool can end in a crashed machine. A lint pass, an info panel or a
transform must never suggest a program is safe. Act accordingly.

## Read first, every session

1. `docs/STATUS.md` - current milestone, what is blocked, the next concrete step.
2. `docs/design.md` - the design. Do not deviate without asking.
3. `docs/DECISIONS-PENDING-REVIEW.md` - questions decided without the owner; open until the owner
   answers. Do not build further on an answer the owner has rejected.
4. `docs/behavior-ledger.md` - control behaviors this extension relies on beyond ncmacro's
   ledger, each verified (manual section or the owner's machine result) or assumed.
5. Check for unmerged branches (`git branch -r`).

## Commands

```
uv sync --locked                 # Python server (the SessionStart hook does this)
uv run pytest                    # server tests
uv run ruff check                # lint
uv run ruff format --check       # format check
uv run mypy                      # type check (strict)
npm --prefix client ci           # client install
npm --prefix client run check    # client: tsc --noEmit, eslint, unit tests, grammar tests
```

All checks, both halves, must pass before a commit.

## Layout

- `src/gcode_proveout/` - Python language server (pygls) and the pure modules it serves:
  `lint`, `info` (tools, extents), `transforms`. Pure modules take text and a profile and
  return data; only `server.py` imports pygls.
- `client/` - TypeScript VS Code extension: activation, commands, the info view, the
  TextMate grammar (`client/syntaxes/`). Thin: no G-code logic in TypeScript beyond the
  grammar.
- `tests/` - Python tests. `client/test/` - client unit and grammar tests.

## Decisions (do not reopen without a concrete reason; say so first)

- The server is Python and imports `ncmacro` (pinned by git commit in `pyproject.toml`).
  Lexing, parsing, profiles and the semantics ledger come from ncmacro. If something the
  extension needs belongs in ncmacro (a parser feature, a profile entry, a ledger entry),
  report it for that repository instead of working around it here.
- Highlighting is a static TextMate grammar; a test keeps its keyword and function lists
  equal to the ncmacro profile.
- Python >= 3.11, pytest, hypothesis, ruff, mypy strict. Client: TypeScript strict, eslint,
  vitest, vscode-tmgrammar-test.

## Safety rules

- **Fail closed.** Anything the analysis cannot resolve (a variable, a code it does not
  model, a call into another program, incremental moves from an unknown point) is shown as
  unknown at its location. Never a number that looks complete when it is not.
- **No safety claims.** No "OK", green check or "no problems" wording that could read as
  "safe to run". Diagnostics say what was checked; the info panel says what it covers.
- **Transforms never change semantics.** Every transform re-parses its own output and
  refuses (no edit) unless the result is equal to the input after the intended change
  (design 6). Tests prove it on the corpus and on generated programs.
- **Verified-semantics rule.** Every control behavior a feature relies on has a ledger
  entry (ncmacro's or `docs/behavior-ledger.md`), verified or assumed. Never mark a
  behavior verified on reasoning or on Fanuc documentation. Only the owner promotes.
- Never state a control behavior without a source: cite the manual section or mark it
  assumed.

## Working rules

- Red-green TDD, strictly: one failing test, see it fail for the expected reason, least
  code to pass, green, refactor. Never write implementation and its tests in the same
  step. Commit at green, small and often. Where a test passes on first run, break the code
  on purpose once to prove the test can fail.
- Exceptions, stated in the commit: throwaway spikes (delete, rebuild test-first) and pure
  data files (grammar, package manifest), covered by a test written first.
- Stop at the end of each milestone, show the result, wait for approval. Side branches
  only; never push or merge to `main` without the owner's yes.
- Ask before guessing a requirement or a control behavior. When the owner is away, record
  the question, the options, the reasoning and the choice in
  `docs/DECISIONS-PENDING-REVIEW.md` and proceed on the recommended option.
- Never copy Haas or Renishaw documents into this repository. Cite by section number only.
  The manual copy is in the macro repository (`Documentation/` on `master`); check a
  citation against the original PDF there before relying on it.
- The owner's macros (betztek/Mill-squaring-macros) may be used as test corpus through
  `NCMACRO_CORPUS` (a clone with `master` and `production`); never copy them here beyond
  small purpose-written fixtures.
- A blocked network request: report the domain and the reason.
- Docs for shop users: imperial with metric in parentheses. Leave G-code untouched.
- The README must keep saying that the extension does not replace a prove-out.
- Update `docs/STATUS.md` at the end of every session and push. Unpushed work is lost.
