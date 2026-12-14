# Design

Draft 2026-12-13, not yet approved by the owner. As built through milestone 5 the same day. Open choices are in
`DECISIONS-PENDING-REVIEW.md` (D-numbers below refer to it).

## 1. What the extension does

For Haas NGC mill programs opened in VS Code:

1. **Highlighting** of G-code and Haas macro syntax.
2. **Diagnostics**: syntax errors from ncmacro's parser and a small set of lint rules,
   each tied to a ledger behavior and showing whether it is verified or assumed.
3. **Program info** view: the tools the program changes to, and the commanded extents
   (minimum and maximum) per axis, per coordinate frame, with every gap listed.
4. **Transforms**: renumber N words, add or remove N words, remove optional whitespace.
   Each refuses rather than risk a change in meaning.

Not in scope: simulation, backplot, material removal, machine travel limits (until ncmacro
models them, design 14 there), running macros (later, through the ncmacro interpreter),
Fanuc or other controls (later, through ncmacro profiles).

## 2. Architecture

```
VS Code  --LSP (stdio)-->  gcode_proveout.server (pygls)
client/                      |-- lint        (diagnostics)
  grammar, commands,         |-- info        (tools, extents)
  info tree view             |-- transforms  (renumber, whitespace)
                             +-- ncmacro     (lexer, parser, profile, ledger)
```

- The client is thin TypeScript: it starts the server, registers commands, applies the
  `WorkspaceEdit` the server returns, and renders the info view from a custom request
  (`gcodeProveout/programInfo`). No G-code logic in TypeScript except the grammar.
- The server is Python because ncmacro is (cnc-macro-test design 15: the extension
  imports the package; it is not reimplemented). Pure modules take source text and a
  `DialectProfile` and return plain data; only `server.py` imports pygls. Tests run the
  pure modules directly and the server through pygls's in-process client.
- Server lookup (D7, D16): setting `gcodeProveout.server.path`; otherwise the frozen binary
  shipped in the platform's `.vsix` at `server/gcode-proveout-server[.exe]`; otherwise, in
  development, `uv run gcode-proveout-server`. The binary is built by
  `packaging/build_server.py` (PyInstaller one-file, on the platform it is for) and tested
  over stdio by `uv run pytest -m packaging`.
- Language id `haas-ngc` for `.nc` files (D3); other extensions through VS Code's
  `files.associations`.

## 3. ncmacro dependency

Pinned by git commit in `pyproject.toml` `[tool.uv.sources]` (D2). The extension uses:
`tokenize` (lossless tokens, the basis of every transform), `parse` (syntax tree, label
table, first located error), `load_profile("haas_ngc_mill")` (G and M codes, keywords,
functions, variables, G65 letters and implied decimals), `load_ledger` (behavior status
and evidence, shown in diagnostics).

Error recovery: ncmacro's parser stops at the first error (its design 14). Diagnostics
that need the tree are not produced for a file with a syntax error; the error itself is
the diagnostic, and the info view says the file did not parse (D6). Token-level checks
still run when the lexer succeeds.

Findings that belong in ncmacro are reported there, not patched around here.

## 4. Highlighting

Static TextMate grammar `client/syntaxes/haas-ngc.tmLanguage.json`. Scopes: comments
(first `)` closes, so a nested parenthesis shows the rest of the line as code, as the
control reads it), tape marker, program number, N labels, block delete, G and M codes,
axis and other address words, `#` variables, macro keywords (IF THEN GOTO WHILE WH DO END),
operators (EQ NE GT LT GE LE AND OR XOR MOD), functions, brackets, numbers.

A Python test reads the grammar and the ncmacro profile and requires the grammar's keyword,
operator and function lists to equal the profile's, so a profile change cannot leave
highlighting claiming `FUP` is a function. Grammar behavior is tested with
`vscode-tmgrammar-test` fixtures.

## 5. Diagnostics

Every rule has an id, a severity, and the ledger behavior it depends on. The message ends
with the behavior's status, for example `[verified: manual 6.44]` or `[assumed]`.

| Rule | Severity | Depends on |
|---|---|---|
| `syntax` - ncmacro lexer or parser error | error | ncmacro grammar |
| `unknown-code` - G or M code the profile does not define | warning: "not checked by this extension" | profile |
| `multiple-m` - more than one M code in a non-G65 block | error | `block.one_m_code` (verified) |
| `g65-implied-decimal` - literal without a decimal point on a scaled G65 letter, nonzero | warning: "passes as 0.0001" | `g65.implied_decimal` (verified) |
| `implied-decimal` - literal without a decimal point on a non-integer address in a block, nonzero | warning | `word.implied_decimal` (assumed; Settings 77, 162) |
| `goto-missing` - GOTO, M97 P, M99 P to an N number that is not in the file | error | `goto.missing` (assumed) |
| `undefined-variable` - a literal `#n` outside the profile's variable table | warning | profile variable map |

A duplicate N number is already a load error in ncmacro (ledger `goto.search_order`), so it
shows as `syntax`. "No diagnostics" is never reported as a pass. Rules are listed in the README with what each
does not check.

## 6. Transforms

All transforms work on ncmacro's lossless token stream, so comments, CRLF, zero padding and
spacing that is not touched stay byte for byte.

**Equivalence check (all transforms).** Before returning an edit, the transform parses its
output and compares the syntax tree with the input's, ignoring spans. For whitespace
removal the trees must be equal. For renumbering they must be equal after applying the
label mapping to the input's labels and references. Any parse error or difference: no edit,
an error message saying why. Tests check this on every corpus file and on generated
programs (hypothesis).

**Renumber N words** (start, step; defaults 10 and 10, D4). Mode `existing` renumbers only
lines that already carry N, in file order, and rewrites the references in the same file:
`GOTOn`, `IF [...] GOTOn`, `M97 Pn`, `M99 Pn` (manual 6.93, 8.1.40, 8.1.42). Refused when:
- any computed reference (`GOTO#1`, `GOTO[...]`, `M97 P#1`, `M99 P#1`) is present;
- an N number is duplicated (ncmacro refuses the file anyway) or a referenced one is
  missing;
- a new number exceeds the N limit (D5);
- the file has an `M99 P` and no M code with role `end` (M30): it may be a subprogram, and
  an `M99 P` there may target the caller's N numbers (manual 8.1.42 example), see D4.

M words in a `G65` block are arguments (`G65 P10 M99.` passes #13), so they never make a P
word a label reference.

Every run warns that other programs (an `M99 P` in a subprogram, setup sheets, a program
restart note) may name this file's N numbers; the command cannot see them.

Mode `all` numbers every line that has a statement (not the O line, `%`, blank or
comment-only lines). Mode `remove` deletes the N words nothing in the file references and
keeps the referenced ones; it refuses when a computed target exists (it could name any
label).

**Remove whitespace.** Removes spaces and tabs between tokens, never inside comments, and
trailing whitespace. Option to also remove blank lines. Relies on `lex.no_space_keywords`
(assumed), shown in the command's message. Comments, the O line and `%` lines are kept.

## 7. Program info

Static analysis of one file in the program frame. Never follows a call.

**Tools.** Each `M06` block, the tool it changes to (the T word in the block, else the last
T before it, `manual 5.24, 8.1.5` - assumed until checked), the line, the comment on the T
or M06 line, and any `H` and `D` words used while that tool is active. A `T#n` is listed as
"computed". T in a `G65` block is an argument, not a tool. A call (`G65`, `M98`, `M97`) is
listed as "may change tools: not followed".

**Extents.** For each axis letter (X Y Z A B C), the minimum and maximum commanded
absolute coordinate in each frame (`G54`..`G59`, `G154 Pn`, machine `G53`), with the lines
where they occur. A block contributes only if every modal and word in it is understood:

- positioning in `G90` with a known motion mode `G00` or `G01` (both in the profile);
- `G02`/`G03` arcs: endpoints are counted, but the arc may bulge past them, so the plane's
  axes are marked "may exceed" with the line (arc extents are D8);
- `G91` incremental: the axis becomes unknown from that block on;
- any axis word that is a variable or expression, any call, any G code the extension does
  not classify (canned cycles, `G28`, `G52`, `G92`, `G10`, `G04` with `X`), and any word
  after a code that changes meaning of axis words: marked unknown at that line, not counted.

The view heads every result with what it is: commanded positions in program coordinates,
without tool length, cutter radius or work offset values; not machine travel and not a
safety check. If any gap exists, the extent is shown as "at least" this range.

Design note: ncmacro's milestone 6 will build the modal core (`ncmacro.modal`). This
extents scanner is a deliberately small stand-in, to be replaced by the modal core when it
exists (D9).

## 8. Milestones

| # | Milestone | Done when |
|---|---|---|
| 0 | Scaffold | both halves build; checks pass; CLAUDE.md, STATUS, design, decisions |
| 1 | Transforms | renumber and whitespace pure modules, equivalence proven on corpus and generated programs |
| 2 | Diagnostics | lint rules of section 5 in a pure module |
| 3 | Program info | tools and extents pure module |
| 4 | Language server | pygls server: diagnostics, commands, info request; tested in process |
| 5 | Client | grammar, commands, info view; unit and grammar tests |
| 6 | Packaging | PyInstaller server binary, `.vsix`, install notes |
