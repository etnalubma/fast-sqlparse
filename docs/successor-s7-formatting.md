# Milestone 2 S7 lexical formatting and output

S7 adds a staged `fast_sqlparse.format()` entry point for the lexical-only
options `keyword_case`, `identifier_case`, and `truncate_strings`, plus SQL,
Python, and PHP output selection. It validates the complete reference option
mapping in sqlparse 0.6.1 order, preserving coercion, mutation, unknown keys,
and the `indent_char`/`indent_tabs` interaction. `formatter.validate_options`
and `formatter.build_filter_stack` are directly callable. The latter configures
the S7 lexical filters and output serializers; group-dependent filter
construction and output effects are S8 work.

Owned filters are under `fast_sqlparse.filters`. `OutputFilter` supports
construction, subclassing, and the `_process(stream, varname, has_nl)` seam.
Python serialization escapes backslashes before quotes; PHP serialization
escapes backslashes, quotes, then dollar signs. Serializer instances retain
variable numbering across statements. `SerializerUnicode` retains the reference
unquoted-newline and trailing-whitespace behavior.

Options requiring grouping (`strip_comments`, `strip_whitespace`, operator
spacing, reindentation, and right margin) are currently explicitly staged for
S8 and raise `NotImplementedError` through `format()` when active. The complete
validation contract still applies to those options. Full grouped-format output
and failure compatibility is not claimed by S7.

## Evidence

On Linux x86-64 / CPython 3.12.14 with the locked sqlparse 0.6.1 reference:

- `PYTHONPATH=python uv run --locked --no-sync pytest -q tests/test_successor_formatting.py`
  — **10 passed**. Coverage includes exact output differentials for Unicode and
  multiple statements with interacting supported options, option mapping
  mutation/error order (including mutations visible before a later failure), direct stack configuration, staged grouped-option
  behavior, the output subclass/lazy-error seam, serializer escaping and state.
- Targeted adapted upstream lexical formatting tests — **9 passed**. These cover
  keyword and identifier casing, quoted identifiers, invalid casing, and string
  truncation.
- `uv run --locked --no-sync python -m benchmarks.successor_tests check` —
  verified archive provenance, all **21 source mappings**, and **540** retained
  upstream baseline IDs.
- `uv run --locked --no-sync ruff check python/fast_sqlparse/__init__.py
  python/fast_sqlparse/formatter.py python/fast_sqlparse/filters
  tests/test_successor_formatting.py` — passed.
- `python3 scripts/dev.py check` — passed. Ruff, rustfmt, Clippy, 17 Rust tests,
  generated-keyword drift verification, rebuilt full pytest (**729 passed**),
  and strict frozen native acceptance (**12/12 exact outputs and native routes**)
  all passed, including the final validation-order regression.

A small diagnostic compared one 123-byte, two-statement input with two long
string literals under combined keyword case, identifier case, truncation, and
Python serialization options. Exact output matched the pinned reference before
measurement. On that invocation, 200 complete calls took 0.0663 s for the
reference and 0.0736 s for the owned path. `tracemalloc` reported 15,758 bytes
peak for the reference and 15,806 bytes for the owned path. These are single-run
diagnostics, not a performance claim or stable benchmark; `tracemalloc` does not
account for native allocations. S7 is Python-owned and does not claim native
formatter acceleration.

The diagnostic used the following equivalent command (timings vary by host):

```bash
PYTHONPATH=python uv run --locked --no-sync python -c "import timeit,tracemalloc,fast_sqlparse,sqlparse; q=chr(39); sql='select '+q+'long-value-to-truncate'+q+' as value from table where foo = 123; select '+q+'another-long-value'+q+' from other where bar = 456'; opts={'keyword_case':'upper','identifier_case':'lower','truncate_strings':8,'output_format':'python'}; expected=sqlparse.format(sql, **opts); actual=fast_sqlparse.format(sql, **opts); assert actual == expected; print('input_bytes',len(sql.encode())); print('reference_seconds_200',timeit.timeit(lambda: sqlparse.format(sql, **opts),number=200)); print('owned_seconds_200',timeit.timeit(lambda: fast_sqlparse.format(sql, **opts),number=200)); tracemalloc.start(); fast_sqlparse.format(sql, **opts); print('owned_peak_bytes',tracemalloc.get_traced_memory()[1]); tracemalloc.stop(); tracemalloc.start(); sqlparse.format(sql, **opts); print('reference_peak_bytes',tracemalloc.get_traced_memory()[1]); tracemalloc.stop()"
```

## Reproduction

```bash
uv sync --locked --no-install-project
PYTHONPATH=python uv run --locked --no-sync pytest -q tests/test_successor_formatting.py
PYTHONPATH=python uv run --locked --no-sync pytest -q \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_format.py::TestFormat::test_keywordcase \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_format.py::TestFormat::test_keywordcase_invalid_option \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_format.py::TestFormat::test_identifiercase \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_format.py::TestFormat::test_identifiercase_invalid_option \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_format.py::TestFormat::test_identifiercase_quotes \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_format.py::test_truncate_strings \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_format.py::test_truncate_strings_invalid_option2
uv run --locked --no-sync python -m benchmarks.successor_tests check
uv run --locked --no-sync ruff check python/fast_sqlparse/__init__.py \
  python/fast_sqlparse/formatter.py python/fast_sqlparse/filters \
  tests/test_successor_formatting.py
```

S8 remains responsible for grouped formatting, filter-module extension coverage,
interacting grouped options, and resource/performance evidence for full formatting.
