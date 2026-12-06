# Derive native lexical data and recognition order from the pinned reference

Status: accepted, 2026-10-31; implementation pending.

Generate checked-in native keyword/type tables reproducibly from sqlparse 0.6.0, preserving first-dictionary-wins precedence, version provenance, and upstream licensing notices. Implement an ordered native recognizer with explicit contextual and delimiter handlers, preserving upstream first-match precedence rather than substituting a generic SQL lexer or longest-match tokenization. This accepts generation and rule-mapping maintenance to reduce drift from handwritten vocabulary and to make compatibility auditable.

## Considered options

- Extending handwritten keyword lists leaves an avoidable classification and precedence drift burden.
- Loading reference tables through Python at runtime adds initialization and snapshot coupling without solving lexical recognition semantics.
- Translating every rule mechanically into one regex engine cannot by itself preserve Python lookaround, Unicode, delimiter handling, or rule precedence.

## Consequences

- Verify generated-table drift and retain a rule-by-rule correspondence to the pinned reference.
- Do not turn every multiword dictionary key into a compound-token rule; recognition follows the reference lexer rules.
- Choose any regex dependency only after checking concrete rule semantics. Use native handlers where needed, including for failed delimiters that could otherwise cause repeated suffix scans.
- Keep scanning and splitting independent of Python callbacks. Port splitter transitions closely before measured structural optimization.

## Reference-derived data boundary (issue #9)

`src/keyword_tables.rs` is generated from the literal `KEYWORDS_*` dictionaries
and `KEYWORDS` in the pinned `benchmarks/acceptance-data/upstream/sqlparse/keywords.py`.
The module owns the typed classification enum, Unicode-aware lookup, and static
table; the scanner maps its classification enum to internal token kinds.
The generator reproduces `Lexer.default_initialization()` insertion order
(`KEYWORDS_COMMON`, Oracle, MySQL, PL/pgSQL, HQL, MS Access, Snowflake,
BigQuery, then `KEYWORDS`) and retains the first value for each uppercased key.
This data supplies word classification only; it does not add recognition rules
for multiword keys. Compound recognition remains governed by the separate,
ordered `SQL_REGEX`-corresponding recognizer and its contextual handlers.

Regenerate with `python3 scripts/generate_keyword_tables.py`; verify provenance
and byte-for-byte drift with `python3 scripts/generate_keyword_tables.py --check`.
The check requires the pinned 0.6.0 provenance and source checksum. Generated
content carries the source digest and the upstream BSD-3-Clause notice is kept
in `LICENSE-sqlparse` and the vendored upstream `LICENSE`.
