# Milestone 2 S5 owned statement pipeline

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

S5 adds successor-owned `StatementSplitter` and `FilterStack` infrastructure
under `fast_sqlparse.engine`. Segmentation operates on lexer token pairs and
constructs owned `sql.Statement` objects with owned `sql.Token` children; it
does not split into strings and retokenize. `FilterStack` exposes preprocess,
statement and postprocess stages with the reference ordering and mutation versus
replacement behavior. Both public engine exports and their submodule paths refer
to the same class objects.

The S5 path is intentionally ungrouped. Grouping is resolved only if
`enable_grouping()` is requested; that implementation remains S6. The default
pipeline has no grouping import dependency. A private trailing-semicolon filter
keeps the stack's `strip_semicolon` constructor behavior without requiring the
later owned `filters` package. The public `fast_sqlparse.split()` implementation
and its upstream-configuration observation are unchanged.

The owned engine sources retain the sqlparse BSD copyright/license notices.
Their pinned reference paths, local ownership notes and SHA-256 hashes are
recorded in the [source-adoption manifest](../benchmarks/successor-reference-0.6.1/source-adoption.json).

## Local evidence

On Linux x86-64 / CPython 3.12.14 with pinned sqlparse 0.6.1:

- `python3 scripts/dev.py native-test tests/test_successor_engine.py
  tests/test_successor_tests.py -q` — **40 passed**. The run rebuilt the dev
  extension and verified checkout identity/native routing before pytest. The
  engine tests verify package/submodule class identity and owned module origin;
  11 segmentation inputs cover multi-statement boundaries, whitespace/comments,
  parentheses, malformed quotes/comments, procedural blocks, GO and empty input.
  Additional checks cover bytes/encoding/type failures, lazy iteration timing,
  preprocess/statement/postprocess ordering, mutable filter state, mutation and
  replacement results, lazy recursion-error translation, and a custom-filter
  differential against reference `FilterStack`.
- Fresh installed wheel:
  `fast_sqlparse-0.1.0-cp312-cp312-manylinux_2_34_x86_64.whl`, SHA-256
  `6a51b4fab179321184405a96a22677b174b4599d918274c65aaf7a6f96f09b42`, built
  from this checkout with the dev profile and installed in
  `/path/to/work/s5-installed-20261106` alongside sqlparse 0.6.1. The installed
  `tests/test_successor_engine.py` run passed **25 tests** and checked engine
  module origin in the installed package.
- Adapted upstream split-preservation selection, run both in the checkout and
  the installed environment: **26 passed, 23 deselected**. These cases exercise
  the unchanged public split behavior; they are not evidence that public split
  uses the S5-owned splitter.
- `uv run --locked --no-sync python -m benchmarks.successor_tests check` —
  verified retained source/test artifacts, 21 source mappings and all 540
  upstream baseline IDs, including adopted engine source hashes.
- `uv run --locked --no-sync ruff check python/fast_sqlparse/engine
  tests/test_successor_engine.py` — passed.
- `python3 scripts/dev.py check` — passed: Ruff, rustfmt, Clippy, 17 Rust
  tests, generated keyword-table verification, rebuilt full pytest (**719
  passed**) and strict frozen native acceptance (**12/12 exact token and split
  results, 12 native routes, zero mismatches/fallbacks**).

## Reproduction

From the repository root, after `uv sync --locked --no-install-project`:

```bash
python3 scripts/dev.py native-test tests/test_successor_engine.py tests/test_successor_tests.py -q
uv run --locked --no-sync python -m benchmarks.successor_tests check
uv run --locked --no-sync ruff check python/fast_sqlparse/engine tests/test_successor_engine.py
uv run --locked --no-sync maturin build --locked --profile dev --out /path/to/work/s5-wheels-20261106
uv venv --python .venv/bin/python /path/to/work/s5-installed-20261106
uv pip install --python /path/to/work/s5-installed-20261106/bin/python /path/to/work/s5-wheels-20261106/*.whl pytest==9.2.0
uv pip install --python /path/to/work/s5-installed-20261106/bin/python sqlparse==0.6.1
/path/to/work/s5-installed-20261106/bin/python -m pytest tests/test_successor_engine.py -q
python3 scripts/dev.py check
git diff --check
```

The adapted public-split selection was run with pytest against
`benchmarks/successor-reference-0.6.1/adapted/tests/test_split.py` and the
selector `test_split_casewhen or test_split_cursor_declare or
test_split_if_function or test_split_simple or test_split_ignores_empty_newlines
or test_split_quotes_with_new_line or test_split_mysql_handler_for or
test_split_strip_semicolon or test_split_go or test_split_multiple_case_in_begin
or test_split_if_exists_in_begin_end or test_split_begin_end or
test_split_anonymous_begin_end or test_split_for_update or
test_split_multiple_for_loops or test_split_procedural_case_end_case`; both
checkout and installed runs returned **26 passed, 23 deselected**.

The installed evidence is bounded to this Linux/CPython version. Public
`parse()`/`parsestream()` and grouping were delivered separately in S6; this S5
report remains scoped to the ungrouped token-preserving statement pipeline.
Grouping filters, formatting, the complete adapted suite, split transition and
runtime independence remain later-stage work. The source adaptation ledger
retains the full baseline without claiming that these unexecuted surfaces passed.
