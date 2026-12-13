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
| `axis.g53_one_shot` | `G53` applies to its block only; coordinates are machine coordinates | info: extents | Supports: manual 7.1 G53. PDF not checked. |
