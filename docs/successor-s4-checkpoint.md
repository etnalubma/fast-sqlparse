# Milestone 2 S4 owned-foundation checkpoint

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

S4 verifies the installed S2/S3 foundation and revises the remaining estimate.
It does not deliver grouping, filters, parsing, formatting, or whole-package
independence. The results below are fresh local observations on Linux x86-64,
CPython 3.12.14; they are not a supported-version matrix or a full-successor
claim.

## Installed artifact and provenance

- Reference: sqlparse 0.6.1, commit
  `09dbe1eec31ed1b3cd05366748865f11ba427d32`, archive SHA-256
  `79939c629412a69f7328d09486b5cf7c7180fb91a22367dc9f7ba09c0c25b02d`.
- Source/test adaptation: the retained S1 archive and checked-in adapted suite
  at `benchmarks/successor-reference-0.6.1/`. Python namespace identifiers and
  exact module-path strings are changed with the tokenizer-based S1 transform;
  fixtures are byte-identical and the reference tests are not edited for these
  runs. The ledger reconciles all 540 upstream baseline IDs.
- Source checkout: commit `34b5fef245eca4f7addf54d2a0242d4d6ea17d33`.
- Build: non-editable development wheel from this checkout using
  `uv run --locked --no-sync maturin build --locked --profile dev --out
  /path/to/work/s4-wheels-20261106`; artifact
  `fast_sqlparse-0.1.0-cp312-cp312-manylinux_2_34_x86_64.whl`, SHA-256
  `94aa57c7a3cde8e5809bf9a92ed522dfa9d9583116b84beb5cc80eb5acd182d9`.
- Installation: fresh `/path/to/work/s4-installed-20261106` environment with
  the wheel, pytest 9.2.0 and sqlparse 0.6.1. The package and modules imported
  from that environment's `lib/python3.12/site-packages/fast_sqlparse/`;
  `_native` imported from the same installed package directory. Observed module
  files included `__init__.py`, `_native.cpython-312-x86_64-linux-gnu.so`,
  `exceptions.py`, `keywords.py`, `lexer.py`, `sql.py`, `tokens.py` and
  `utils.py`. `Token`, `_TokenType`, `SQLParseError`, `Lexer`, `tokenize`, and
  `utils.imt` report their respective `fast_sqlparse.*` defining modules.

## Results

The installed direct tests ran with:

```bash
/path/to/work/s4-installed-20261106/bin/python -m pytest \
  tests/test_successor_foundation.py tests/test_successor_lexer.py -q
```

**23 passed.** This includes owned token/class/exception/module provenance,
tree and utility differentials, lexer input and error behavior, configuration
restoration, isolation in both directions, stable-configuration repeated and
concurrent tokenization, and preserved split routing under customization.

The S2-assigned adapted upstream node IDs were collected and run with:

```bash
/path/to/work/s4-installed-20261106/bin/python -m pytest -q \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_utils.py \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_tokenize.py::test_token_str \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_tokenize.py::test_token_repr \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_tokenize.py::test_token_flatten \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_tokenize.py::test_tokenlist_token_matching \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_regressions.py::test_issue212_py2unicode
```

**21 passed.** IDs comprise the four `test_remove_quotes` parameterizations,
twelve `test_split_unquoted_newlines` parameterizations, `test_token_str`,
`test_token_repr`, `test_token_flatten`, `test_tokenlist_token_matching`, and
`test_issue212_py2unicode`.

The S3-assigned adapted upstream node IDs were collected and run with:

```bash
/path/to/work/s4-installed-20261106/bin/python -m pytest -q \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_keywords.py \
  benchmarks/successor-reference-0.6.1/adapted/tests/test_tokenize.py \
  -k 'test_float_numbers or test_tokenize_ or test_stream_ or test_delimiters_in_strings_and_comments'
```

**26 passed; 51 other nodes in those selected files were deselected.** IDs
comprise six `TestSQLREGEX::test_float_numbers` values (`1.0`, `-1.0`, `1.`,
`-1.`, `.1`, `-.1`); eight `test_tokenize_*` nodes (`simple`, `backticks`,
four linebreak combinations, `inline_keywords`, `negative_numbers`); two
`test_stream_*` nodes (`simple`, `error`); and ten
`test_delimiters_in_strings_and_comments` parameterizations. Across S2 and S3,
47 applicable baseline nodes passed. The other 493 of 540 baseline nodes are
not part of these S2/S3 selectors; this is not a full adapted-suite result.

An explicit negative control temporarily redirects the `fast_sqlparse.lexer`
module lookup in `sys.modules` to the imported `sqlparse.lexer` module, then
resolves `fast_sqlparse.lexer` through `importlib.import_module`.
`test_owned_origin_guard_rejects_upstream_import_redirection` verifies that the
lookup returned the upstream module and that the owned-origin guard raises
`AssertionError`. This demonstrates that the tested origin guard rejects an
upstream-origin lexer even when the owned import path resolves to it. The
redirection is confined to the test and does not alter package code or runtime
imports.

The installed routing probe returned
`(['SELECT 1;', 'SELECT 2;'], 'native')` for `SELECT 1; SELECT 2;`. The
customization tests independently observed upstream changes select reference
fallback and restoration returns split to native routing. This confirms the
S4 checkpoint's preserved upstream-observing split boundary; it does not claim
split now uses owned lexer state.

## Exact local checks

From the repository root, after `uv sync --locked --no-install-project`:

- `python3 scripts/dev.py native-test tests/test_successor_foundation.py
  tests/test_successor_lexer.py -q` — **23 passed**, after rebuilding the
  checkout's dev extension; checkout and native route identity checks passed.
- `python3 scripts/dev.py check` — Ruff, rustfmt, Clippy, **17 Rust tests**,
  generated keyword-table verification, rebuilt full pytest (**694 passed**),
  and strict frozen native acceptance (**12/12 exact token and split results,
  12 native routes, zero mismatches/fallbacks**) passed.
- `uv run --locked --no-sync python -m benchmarks.successor_tests check` —
  verified the retained archive, 21 source mappings, and 540 baseline IDs.
- `git diff --check` — passed.
- Installed direct tests above — **23 passed**.
- Installed S2 adapted selection above — **21 passed**.
- Installed S3 adapted selection above — **26 passed**.
- Installed wheel import/routing probe — module paths under the fresh installed
  package; default split route `native`.

These outcomes establish bounded installed behavior on this interpreter only.
No S2/S3 adapted xfail or xpass cases are among the selected nodes. Later
grouping/filter-stack APIs are not prerequisites for this checkpoint and were
not exercised. S1's 540-node ledger remains scope reconciliation, not executed
successor coverage.

## Remaining work and revised estimate

The accepted planning envelope was 12–24 engineer-weeks: 11–21 weeks of
workstreams plus a 1–3 week integration/investigation allowance. It was a
judgment-based plan, not measured throughput. S1–S4 now provide an archive and
adaptation ledger, owned token/tree/utilities, owned lexer/tokenization,
coexistence and split-preservation evidence, and installed test/origin checks.
The current evidence lowers uncertainty for these foundation components, but
does not measure their implementation effort or establish the later surfaces.

| Remaining work after S4 | Engineer-weeks |
| --- | ---: |
| Statement splitting, filter-stack core, parse/stream APIs, grouping, tree mutation and resource behavior | 2–4 |
| Formatting, remaining filters/extension contracts, serializers and resource behavior | 2–4 |
| Complete owned split fallback and atomic lexer/configuration transition | 1–2 |
| CLI and installed pre-commit/file integration | 1–2 |
| Whole-package independence, Linux CPython matrix, final split acceptance and migration/documentation | 2–4 |
| Integration and investigation allowance | 1–3 |
| **Revised remaining envelope** | **9–19** |

This revises the original 12–24 envelope by removing the 1–2 week test-adaptation
workstream and 2–3 week owned token/lexer foundation workstream now evidenced at
S1–S4; the 1–3 week allowance remains. The arithmetic is a planning update, not
a claim that 3–5 engineer-weeks were actually spent. The revised range preserves
the original stage estimates for the still-unbuilt work and does not include
optional parsing/formatting acceleration. The 47 applicable adapted nodes and
23 installed direct tests reduce acceptance uncertainty for S2/S3, while filter
infrastructure, parsing/grouping semantics, the complete owned fallback,
runtime independence, and all-platform-version acceptance remain unmeasured.

The maintainer's affirmative continuation authorization was recorded in a #65
comment at 2026-11-06 23:49 UTC. It authorizes the staged compatibility and
runtime-independence roadmap within its stated scope and planning conditions;
optional acceleration remains out of scope without separate approval. The issue
was closed at 23:50 UTC even though that comment said #65 should remain open until
the #64 checkpoint evidence review and report were complete. #64 was subsequently
closed at 2026-11-07 01:25 UTC, after the report was delivered. The issue closure
timestamps therefore do not show that #65 remained open through the stated S4
review condition. The affirmative authorization text is explicit; the issue
closure sequence is recorded here rather than implying that the statuses prove
the review order. This report does not authorize work beyond the approved roadmap
boundaries.
