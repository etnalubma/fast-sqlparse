# Issue #12: contextual, compound, and Unicode lexer evidence

Reference: sqlparse 0.6.0, vendored under `benchmarks/acceptance-data/upstream/`.
The native scanner follows the ordered `SQL_REGEX` recognition families in
`keywords.py`; this document records the implemented portion and finite evidence,
not a claim of universal lexer equivalence.

## Rule mapping

| Reference rule family | Native behavior |
| --- | --- |
| Special `CASE`, `IN`, `VALUES`, `USING`, `FROM`, `AS` keyword before contextual identifiers | Shared ordered recognition applies Python-compatible case folding and the rule's ending word boundary before contextual or generic identifier spans. |
| `(@|##|#)[A-ZÀ-Ü]\w+` and `\\\w+` | Existing prefix/command handlers retain their prior ordering. |
| `[A-ZÀ-Ü]\w*(?=\s*\.(?!\d))` | Contextual name classification consumes the word only; spaces and punctuation remain separate tokens. A following dot plus digit does not trigger the contextual override. |
| `(?<=\.)[A-ZÀ-Ü]\w*` and `[A-ZÀ-Ü]\w*(?=\()` | Words after member-access dots and immediately before opening parentheses classify as names, subject to the special-keyword precedence above. |
| Ordered compound phrase regexes | Explicit alternatives cover joins, END/IF closers, IF EXISTS, NOT NULL, order/null modifiers, UNION ALL, CREATE [OR REPLACE], DOUBLE PRECISION, GROUP/ORDER BY, PRIMARY KEY, HANDLER FOR, GO counts, LATERAL VIEW functions, comparison phrases, and AT/WITH' time-zone literals. Original bytes/code points, internal whitespace, and case are retained in token values. |
| Python `re` `\w`, `\d`, `\s`, `IGNORECASE` | Character sets are captured from the running Python runtime; compound matching includes Python's special case-insensitive `ſ`, `K`, `İ`, and `ı` folds. Unicode symbols outside the runtime word class remain errors rather than identifiers. |
| Quoted text, embedded NUL, dollar delimiters | Scanning is byte-span based without input normalization; dollar quote tags permit `_` or the reference's Unicode-aware initial class, followed by word continuations. |

Phrase matching preserves the reference's grammar quirks; for example, the join
regex allows at most one join-type modifier, so `LEFT OUTER STRAIGHT JOIN` is
not merged into one token. Compound recognition is attempted only after the
earlier contextual-name family has had precedence.
ASCII and non-ASCII input use the same special-keyword/contextual/compound
entry point. Contextual identifiers consume their own `\w*` span rather than
the generic identifier rule's `$`/`#` continuations. Compound alternatives
return the first applicable match; boundaries belong to each reference rule,
without an added left-word boundary. GO counts require exactly one whitespace
character, and timezone casts require whitespace before the quoted zone.

## Verification

On CPython 3.12.14 / Linux with the release native extension:

- `uv run pytest -q tests/test_context_unicode.py`: **54 passed**. This includes
  **31** focused canonical-token inputs, **256** generated token-sequence inputs
  (seeds 12012 and 21201; 128 cases each), **2,520** compound-boundary inputs,
  **680** identifier/context-boundary inputs, **207** applicable shared corpus
  inputs, **96** placeholder-boundary inputs, and **40** control-whitespace
  comparisons (20 inputs checked in both strip modes): **3,830** complete
  ordered canonical-token comparisons. All pass.
  **242** public split comparisons assert actual backend `native`: 10 original
  focused comparisons, 192 placeholder comparisons, and 40 control-whitespace
  comparisons, all covering both strip modes.
- `uv run pytest -q`: **181 passed** after the second review fixes.
- `uv run maturin develop --release`: release extension built and installed
  editable on CPython 3.12 / Linux.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`,
  `uv run ruff check .`, and `uv run python scripts/generate_keyword_tables.py
  --check`: all passed; generated keyword tables are current for sqlparse 0.6.0.
- `cargo test`: passed (the crate currently has zero Rust unit/doc tests;
  behavioral coverage uses the native Python diagnostic/public seams).
- Applicable vendored reference tests:
  `uv run pytest -q benchmarks/acceptance-data/upstream/tests/test_tokenize.py benchmarks/acceptance-data/upstream/tests/test_keywords.py benchmarks/acceptance-data/upstream/tests/test_regressions.py`:
  **170 passed, 1 xpassed**. These upstream tests exercise the reference suite;
  native differential evidence is reported separately above and in the native
  tokenizer tests.

The shared differential gate consumes `benchmarks.verification.verification_cases()`:
224 inputs, with 207 canonical comparisons and 17 explicitly enumerated
issue-11-owned exclusions in `DELIMITER_OWNED_CASES`. Those exclusions cover
hints, failed quote/comment boundaries, and overlapping dollar delimiters;
they are not dynamically selected based on comparison results. The corpus
includes extracted pinned upstream inputs and shared generated delimiter/context
interactions. The separate upstream test run above remains reference-only evidence.

Retained review regressions cover underscore-prefixed dollar quotes, Unicode
digits after dots, special-keyword case folds, Unicode-initial joins and the
reference's unusual `×` initial, timezone spacing, GO spacing, `$`/`#` contextual
continuations, compounds adjacent to hexadecimal tokens, bare `END` optional-
suffix boundaries, long-s placeholder suffixes, and Python control whitespace
U+001C–U+001F. Statement extraction now trims with the same runtime whitespace
predicate as tokenization instead of Rust's narrower default. No unexplained
mismatches remain in the issue verification corpus; the 17 delimiter-owned
cases remain integration limitations rather than passing lexical evidence.

The public-split routing assertions cover inputs already enabled by the
current dispatcher. Delimiter/comment input, procedural and GO state, non-ASCII
whitespace splitting, unbalanced parentheses, and unmatched quote boundaries
remain guarded where the split dispatcher does not yet establish equivalence;
their tokenization cases do not count as native split evidence. The shared
delimiter workstream owns quote/comment/malformed-delimiter handler changes.

No performance or platform support claim is made by this issue evidence.
