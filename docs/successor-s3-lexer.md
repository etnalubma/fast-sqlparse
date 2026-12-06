# Milestone 2 S3 owned configurable tokenization

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

`fast_sqlparse.lexer.tokenize()` and `fast_sqlparse.lexer.Lexer` now provide
the sqlparse 0.6.1 tokenization and configuration interface with successor-owned
token types, regex defaults, keyword dictionaries and default singleton. The
attributed lexer and keyword sources are adopted from the retained reference;
their local imports, hashes and notice obligations are recorded in the
[source-adoption manifest](../benchmarks/successor-reference-0.6.1/source-adoption.json).
`scripts/adopt_s3_sources.py` is a non-overwriting seed helper, not a generator
for maintained files. The upstream copyright headers and BSD license are retained.

The existing `split()` and private native diagnostics continue to observe the
**upstream** lexer configuration throughout this checkpoint. Changing the owned
lexer does not configure `split()`. Changes to the upstream lexer continue to
select reference fallback until that state is restored. This stage does not
switch split ownership or provide parsing, formatting, or runtime independence.
Concurrent tokenization is tested with stable configuration; concurrent mutation
is not covered. Equal token-type tuples from the two packages are not the same
objects or members of the same token-type class.

For split dispatch, a snapshot of the owned default lexer is taken during
package initialization, before callers can modify the owned configuration.
Its token-type paths compare equal to the upstream paths, and its keyword marker
is mapped to the upstream marker. Each eligible split still compares the live
upstream configuration with that saved snapshot. This prevents an upstream
default dictionary changed even before `fast_sqlparse` is imported from becoming
the native dispatch baseline. It does not switch split to the owned lexer.

## Local evidence

On Linux x86-64 / CPython 3.12.14, using pinned sqlparse 0.6.1:

- `python3 scripts/dev.py native-test tests/test_successor_lexer.py -q`: 14
  passed. These cases compare independently initialized lexer instances, exact
  type paths/text and token-class provenance, default and explicit decoding,
  decode errors, a lone surrogate, invalid inputs, nonzero-position text streams,
  bytes streams, and lazy error/stream timing. They exercise clear, ordered
  regex replacement, keyword precedence, same-size value mutation, restoration,
  state isolation in both directions and 96 repeated/concurrent calls with
  stable configuration. They also assert native, fallback and restored split
  routing while each package is independently customized.
- `uv run --locked --no-sync python -m benchmarks.successor_tests check`:
  verified the archive, 21 source mappings and 540 baseline IDs.
- Built a non-editable development wheel and installed it alongside sqlparse
  0.6.1 into `/path/to/work/s3-installed`. Origins for the package, lexer,
  keywords, tokens and native extension were checked under that environment's
  `site-packages`. All 14 direct tests passed there. All **26 S3-assigned
  adapted upstream nodes passed**, with 51 other nodes in the selected files
  deselected. These 26 are the six keyword-number cases and 20 public tokenizer
  cases, including ten delimiter regressions. They retain the adapted suite's
  original assertions and have no xfail/xpass markers. The other 514 baseline
  nodes are not S3-assigned; this is not a complete successor-suite run.
- `python3 scripts/dev.py check`: Ruff, rustfmt, Clippy, 17 Rust tests, generated
  table verification and rebuilt full pytest (691 passed) succeeded. Strict
  frozen acceptance passed all 12 batches with 12 exact token and split results,
  12 native routes and zero mismatches/fallbacks.

The first-call dispatch regression is covered separately by
`python3 scripts/dev.py native-test tests/test_split.py tests/test_successor_lexer.py -q`
(143 passed). In fresh processes, changing upstream `KEYWORDS["BEGIN"]` to
`Name` before or after importing `fast_sqlparse`, but before the first split,
previously routed `BEGIN SELECT 1; SELECT 2; END;` natively and returned one
statement while the reference returned three. It now returns the reference's
three statements through fallback, then returns to native routing when upstream
state is restored, even if the owned defaults remain customized. No new
performance measurement accompanies this import-time snapshot.
The subsequent `python3 scripts/dev.py check` passed with 693 Python tests,
17 Rust tests and 12/12 strict frozen batches matching and routing natively.

Reproduce the installed subset with a fresh wheel directory and virtual
environment, after preparing the checkout with
`uv sync --locked --no-install-project`:

```bash
uv run --locked --no-sync maturin build --locked --profile dev --out /path/to/work/s3-wheels
uv venv --python .venv/bin/python /path/to/work/s3-installed
uv pip install --python /path/to/work/s3-installed/bin/python /path/to/work/s3-wheels/fast_sqlparse-0.1.0-cp312-cp312-manylinux_2_34_x86_64.whl pytest==9.0.2
/path/to/work/s3-installed/bin/python -m pytest tests/test_successor_lexer.py -q
/path/to/work/s3-installed/bin/python -m pytest -q benchmarks/successor-reference-0.6.1/adapted/tests/test_keywords.py benchmarks/successor-reference-0.6.1/adapted/tests/test_tokenize.py -k 'test_float_numbers or test_tokenize_ or test_stream_ or test_delimiters_in_strings_and_comments'
```

The wheel filename depends on Python and platform. These are finite local
compatibility and routing observations, not the Linux version matrix, a full
successor acceptance result, or a fresh performance measurement. S4 retains
the broader installed-origin guards and negative-control work.
