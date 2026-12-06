# Milestone 2 S10: split configuration transition

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

The last upstream-state package version in this repository is **0.1.0**; the
first owned-state version is **0.2.0**. These identify source/build versions,
not published releases. In 0.2.0, `split()` checks the successor's default
lexer, maps native diagnostic kinds to successor token objects, and uses the
successor's Python lexer and statement pipeline together. The independently
pinned `sqlparse==0.6.1` remains the behavioral oracle and a runtime dependency
until the whole-package independence work.

Ordinary UTF-8-representable strings with the pristine owned configuration use
native splitting, including malformed SQL. Bytes, text streams, lone
surrogates, non-boolean strip options, custom owned configuration, and ordinary
native failures use owned Python. `_split_with_backend()` reports `native` or
`owned`; historical reports use `reference` for the old upstream fallback.
Restoring the owned configuration restores the native route. Concurrent
configuration mutation and cross-family object interchange remain unsupported.

## Migrate configuration and extensions

Imports and mutable state belong to separate families. Move lexer configuration
from `sqlparse.lexer`/`sqlparse.tokens` to `fast_sqlparse.lexer` and
`fast_sqlparse.tokens`; upstream changes no longer affect successor split.
For example, a same-size keyword-map change changes actual splitting:

```python
import fast_sqlparse
from fast_sqlparse import keywords, tokens

sql = "BEGIN SELECT 1; SELECT 2; END;"
original = keywords.KEYWORDS["BEGIN"]
try:
    keywords.KEYWORDS["BEGIN"] = tokens.Name
    assert fast_sqlparse.split(sql) == ["BEGIN SELECT 1;", "SELECT 2;", "END;"]
finally:
    keywords.KEYWORDS["BEGIN"] = original
assert fast_sqlparse.split(sql) == ["BEGIN SELECT 1; SELECT 2; END;"]
```

For custom regex/keyword configurations, use
`fast_sqlparse.lexer.Lexer.get_default_instance()` with its `clear()`,
`set_SQL_REGEX()`, `add_keywords()`, and `default_initialization()` methods.
`default_initialization()` re-registers the module dictionaries; it does not
undo direct mutations to those dictionaries, which must be restored separately.

Custom filters must also import successor classes and token types, including
`fast_sqlparse.engine.FilterStack`, `fast_sqlparse.filters` and
`fast_sqlparse.tokens`. For example:

```python
from fast_sqlparse.engine import FilterStack
from fast_sqlparse.filters import KeywordCaseFilter

stack = FilterStack()
stack.preprocess.append(KeywordCaseFilter("upper"))
assert [str(statement) for statement in stack.run("select 1;")] == ["SELECT 1;"]
```

The public `split()` signature does not accept custom filters. The filter-stack
example is a separate supported extension pipeline.

## Pre- and post-switch witness

On Linux x86-64 / CPython 3.13.15, a dev-profile wheel built from the clean
pre-switch checkout at commit `20d74a8` was installed separately. Its filename
was `fast_sqlparse-0.1.0-cp313-cp313-manylinux_2_34_x86_64.whl`, SHA-256
`80787b7944eec5f7a3e95347fa7768ec7dfb0df61ce0bb7291018a39d33ebbdd`.
The probe imported that wheel from its target directory and tested independent
owned and upstream `BEGIN` keyword mutations against real split results, then
restoration. On 0.1.0, owned mutation left the native result unchanged while
upstream mutation split the block into three statements via `reference`.
On the separately installed 0.2.0 dev-profile wheel the outcomes reversed: owned mutation produced those three
statements via `owned`, upstream mutation left the native result unchanged,
and restoration returned to native in both cases.
The 0.2.0 wheel SHA-256 was
`f6c6a45e69acf1d47177e0c53700f6425e79fe376df63f5bee83e84acdf3d38f`.

The commands executed from the pre-edit checkout and then the changed checkout:

```bash
uv sync --locked --no-install-project
.venv/bin/maturin build --locked --interpreter .venv/bin/python --out /path/to/work/issue71-pre-switch
uv pip install --offline --no-deps --target /path/to/work/issue71-old-install /path/to/work/issue71-pre-switch/fast_sqlparse-0.1.0-cp313-cp313-manylinux_2_34_x86_64.whl
PYTHONPATH=/path/to/work/issue71-old-install .venv/bin/python scripts/probe_split_transition.py --boundary upstream
.venv/bin/python scripts/dev.py native-test tests/test_split_transition.py tests/test_split.py tests/test_successor_lexer.py tests/test_successor_split_fallback.py -q
.venv/bin/python scripts/probe_split_transition.py --boundary owned
.venv/bin/maturin build --locked --interpreter .venv/bin/python --out /path/to/work/issue71-post-switch
uv pip install --offline --no-deps --target /path/to/work/issue71-new-install /path/to/work/issue71-post-switch/fast_sqlparse-0.2.0-cp313-cp313-manylinux_2_34_x86_64.whl
PYTHONPATH=/path/to/work/issue71-new-install .venv/bin/python scripts/probe_split_transition.py --boundary owned
```

To reproduce later, build the old wheel from a clean archive of `20d74a8`, using
the same interpreter and build settings, and supply its actual filename to the
install command. Build hashes may vary across environments. Verify the printed
module path to ensure the old probe imports the installed artifact, not the new
checkout. The probe and its output use the development environment's pinned
reference package; this is not whole-package runtime-independence evidence.

## Local correctness and remaining gates

The focused rebuilt-checkout command above passed **180 tests**. Bounded
`.venv/bin/python -m benchmarks.verify` passed 452
split checks: 448 native and four owned fallback, with 221 exact native-token
comparisons and two fallback token exclusions. Extended
`.venv/bin/python -m benchmarks.extended_verification` passed 2,048 canonical
token comparisons, 4,096 native split checks, 256 native concurrent calls under
stable configuration, and four owned fallback checks. No mismatches occurred.
`.venv/bin/python scripts/dev.py check` passed Ruff, rustfmt, Clippy, 17 Rust
tests, keyword generation verification, the rebuilt checkout identity and route
check, 826 Python tests, and strict frozen acceptance: 12/12 exact token/split
results and native routes. `.venv/bin/python -m benchmarks.successor_tests check`
also verified the active source-adoption manifest and 540 baseline IDs.

The review follow-up expands the native-token witness to exercise all 29 native
kinds and independently check owned token identity, parents, membership and
aliases, alongside exact reference paths and text. Fresh-process bridge tests
also cover upstream keyword registration and same-size dictionary changes made
before the research harness is imported, including restoration. The focused
command `.venv/bin/pytest tests/test_split_transition.py
tests/test_parsing_bridge_experiment.py -q` passed 14 tests. A subsequent
`.venv/bin/python scripts/dev.py check` passed 828 Python tests, 17 Rust tests,
and strict native acceptance on all 12 batches with no mismatches or fallbacks.

The PR's Python 3.14 wheel-smoke job initially failed because its historical
stream and upstream-customization assertions still expected the `reference`
route. On Linux x86-64 / CPython 3.14.4, the same failure was reproduced with
an isolated release wheel from `c83d100`. After migrating the CI smoke check,
`scripts/wheel_smoke.py` passed against that installed wheel from outside the
checkout, checking native/default and owned/stream routes, token paths and owned
types, both directions of configuration isolation, and restoration. The wheel
SHA-256 was `39ca8e6806314b4de108abba17e9ce9b890b986d0831bd77a2f79c8bb07fe0e1`.
The locally run smoke is not a completed Actions job or a full 3.14 matrix run.

The final release must repeat all 12 frozen public-call timing measurements on
the final release build after all split-affecting changes, with exact results,
native routes, provenance, per-batch ratios and the ≥3× geometric mean. Existing
historical measurements do not measure this transition. The Linux CPython
3.10–3.14 matrix, full package independence, and full successor acceptance
remain later gates.
