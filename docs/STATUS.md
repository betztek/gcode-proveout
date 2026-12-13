# Status

Last updated: 2026-12-13

## Milestone

**0 - scaffold: done, awaiting the owner's review** (with the decisions in
`DECISIONS-PENDING-REVIEW.md`). Work continues on milestone 1 in the owner's absence, on
branch `claude/project-thread-2sj2g7`; nothing is on `main`.

| # | Milestone | State |
|---|---|---|
| 0 | Scaffold | done, not reviewed |
| 1 | Transforms | not started |
| 2 | Diagnostics | not started |
| 3 | Program info | not started |
| 4 | Language server | not started |
| 5 | Client | not started |
| 6 | Packaging | not started |

## 2026-12-13: scope recovered and scaffold

Sources for the scope: the owner's request (highlighting, lint reused from ncmacro, tools
used, max travel per axis, renumbering and whitespace removal); cnc-macro-test
`docs/design.md` sections 14-15 (as of commit `8f317b0`; see below), which say the
extension runs ncmacro through a pygls language server frozen with PyInstaller.

Found: cnc-macro-test `main` (`a4553aa`) has lost design sections 14 and 15. They were
dropped by commit `7ff4381` (2026-12-01, "STATUS and design 13: fake stock..."); their last
full text is in `8f317b0`. Reported to the owner; a restore is proposed on a side branch
there.

Toolchain: Python 3.13, uv, pygls 3.0.0, lsprotocol 2025.0.0, ncmacro by git commit.
Client: Node 22, TypeScript 6.0 (typescript-eslint does not support 7 yet), VS Code API
1.91 (minimum for vscode-languageclient 12), esbuild, vitest. VS Code itself cannot be
downloaded here (host not allowed), so no extension-host integration tests in this
environment; the client is kept thin for that reason.

## Next step

Milestone 1: renumber and whitespace transforms, test-first, equivalence on the corpus.
