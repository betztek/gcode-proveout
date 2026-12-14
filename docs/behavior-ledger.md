# Behavior ledger (extension)

Control behaviors this extension relies on that ncmacro's ledger
(`cnc-macro-test/docs/semantics-ledger.md`) does not cover. Same rules: **verified** needs
a Haas manual section checked against the original PDF, or the owner's on-machine result;
Fanuc documentation and reasoning do not count; only the owner promotes. Manual =
Haas Mill NGC Operator's Manual, 2025 edition. Citations are section numbers only.

Behaviors used from ncmacro's ledger: `block.one_m_code`, `g65.implied_decimal`,
`word.implied_decimal`, `goto.missing`, `goto.search_order`, `lex.no_space_keywords`,
`comment.first_close`.

## Assumed

| ID | Behavior as relied on | Used by | Notes |
|---|---|---|---|
| `n.references` | N numbers are referenced only by `GOTOn` (also in `IF`), `M97 Pn` and `M99 Pn` within one program | renumber | Supports: manual 6.93, 6.95, 8.1.40, 8.1.42. Not checked against the PDF yet. Other references (setup sheets, restart) are outside the file. |
| `n.m99p_caller` | `M99 Pn` in a subprogram jumps to N n of the calling program | renumber (refusal) | Supports: manual 8.1.42 example. Ambiguous in the Markdown copy; PDF not checked. |
| `n.max` | The largest N number is 99999 | renumber | No source found yet (D5). |
| `n.any_statement` | An N number may precede any statement, including `IF`, `WHILE`, assignments | renumber mode `all` | ncmacro's grammar accepts it; the control is not checked. |
| `tool.t_m06` | `M06` changes to the tool in the block's T word, else the last T commanded | info: tools | Supports: manual 5.24, 8.1.5. PDF not checked. |
| `g65.t_argument` | In a `G65` block, T is an argument, not a tool call | info: tools | Follows from `g65.letter_map` (verified in ncmacro). |
| `axis.modal_motion` | An axis word with no G code in the block moves in the last motion mode (G00 G01 G02 G03) | info: extents | Supports: manual 7.1 group 01 description. PDF not checked. |
| `s.integer_rpm` | `S1200` and `S1200.` both mean 1200 RPM; S needs no decimal point | lint (`implied-decimal` skips S) | Supports: manual 5.25 (Snnnn = nnnn RPM) and 9.1.81 (Setting 162 lists X Y Z A B C E I J K U W, not S). Both checked against the original PDF 2026-12-13. Owner agrees (2026-12-13) but has not run it; promotion is the owner's call. ncmacro's `word.implied_decimal` still treats `S1200` as a tool error. |
| `word.decimal_by_letter` | How a block word without a decimal point reads, by letter: X Y Z A B C E I J K U W follow Setting 162 (Off: `X10` = X.0010, 0.0254 mm; On: `X10` = X10.); F follows Setting 77 (Default: `F10` = F.0010); S is whole RPM; G04 `P10` = 10 ms, `P10.` = 10 s; R, Q and other letters: **not stated** | lint `implied-decimal` messages | Manual 9.1.81, 9.1.47, 5.25, 7.1.4 note, all checked against the PDF 2026-12-13/14. G65 arguments have their own table (6.44, `g65.implied_decimal`, verified in ncmacro). The owner's machine: 162 Off, 77 Default (photos 2026-12-08). R and Q: **machine test wanted** (below). |
| `axis.g53_one_shot` | `G53` applies to its block only; coordinates are machine coordinates | info: extents | Supports: manual 7.1 G53. PDF not checked. |

## Machine tests wanted

| Behavior | Question | Why it matters | Status |
|---|---|---|---|
| `word.decimal_by_letter` (R, Q) | Does a block `R1` (canned-cycle R plane) or `Q1` (peck) without a decimal point read as 1. or .0001, with Setting 162 Off? | A CAM file or hand edit with `R1` could put the R plane 0.0001" (0.0025 mm) above Z zero instead of 1" (25.4 mm) | Not in the conformance trip: the trip passes `R1`/`Q1` only as G65 arguments (O00100 line 227), where 6.44 already answers. Owner asked 2026-12-14 to be reminded. A test without cutting could run `G81 Z-1. R1 F5.` in the control's graphics mode and read where the R plane is drawn (assumed approach; check that graphics mode honors the same reading). |
