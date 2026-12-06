# Milestone 2 S14: Linux CPython acceptance matrix

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

## Result

On 2026-11-11, release wheels built from source revision
`0096f5d6a9bbbca322e81150d077720418524624` passed the installed successor checks
on Linux x86-64 for CPython 3.10.21, 3.11.16, 3.12.14, 3.13.15 and 3.14.4.
For each interpreter:

- The complete adapted upstream suite executed **540 cases: 537 passed, 2
  xfailed, 1 xpassed**. The retained upstream marks were unchanged.
- The installed-package no-upstream probe passed, including native and owned
  routes, supported operations and extensions, direct `group` and all 25 passes,
  imported-module origins, and a rejecting upstream-import finder.
- The both-installed wheel smoke passed, exercising package coexistence and
  configuration isolation.
- The installed pre-commit hook probe passed formatting, SQL selection, default
  and custom arguments, file effects, no-upstream execution and staged-file hook
  behavior.
- The release wheel passed the distribution audit for metadata, notices,
  `py.typed` and all 21 adopted source mappings.

`benchmarks.successor_tests check` also passed, verifying the retained archive,
21 source mappings and all 540 baseline node IDs. No in-scope mismatch, crash or
matrix failure was observed.

## Final node and surface reconciliation follow-up

On 2026-11-11, the adapted suite was rerun in the five existing installed-wheel
environments. Each run verified the successor package and native extension were
imported from its environment before pytest started. The installed initializer
and extension bytes were separately compared against the five audited wheel
files listed below; all matched. These are **fresh reruns**, not reconstructed
per-node outcomes from the earlier aggregate-only S14 runs.

The [final reconciliation](../benchmarks/issue-75-reconciliation-20261111/final-node-reconciliation.json)
maps each of the historical ledger's 540 unique baseline IDs to its adapted ID,
historical stage assignments, final test applicability and each interpreter's
observed outcome. All 540 adapted tests were included on every interpreter;
none was deselected. The retained [JUnit XML files and reconciliation method](../benchmarks/issue-75-reconciliation-20261111/README.md)
allow independent inspection. These test-inclusion results do not classify every
internal API as supported: the surface decisions below remain authoritative.

Each interpreter reported **537 passed, 2 xfailed, 1 xpassed**, zero failures,
zero unmarked skips and zero deselections. The xfails are
`tests/test_format.py::TestOutputFormat::test_python_multiple_statements_with_formatting`
and `tests/test_format.py::test_format_right_margin`. The xpass is
`tests/test_regressions.py::test_issue484_comments_and_newlines`. Pytest's JUnit
format represents non-strict xpasses as passes; the xpass was identified by
separate `pytest -rX` output for each interpreter. Independent Q73 assertions
for these behaviors are listed in the [S8 report](successor-s8-formatting.md#follow-up-reindent-implementation-and-local-verification)
and passed in the earlier 844-test development gate.

The reference-only baseline is a separate 2026-11-06 run, not these successor
reruns: [issue #50](issue-50-surface-inventory.md#baseline-result-and-applicability) records 540
executed, 537 passed, 2 xfailed, 1 xpassed, no skips or failures. Its retained
report provides aggregate and per-file outcomes, not a per-node XML transcript;
the new per-node results are successor outcomes only.

| Final surface classification | Approved boundary and separate evidence |
| --- | --- |
| Supported | Public split/parse/stream/format, token and tree objects, lexer configuration, filters, grouping/helper APIs, CLI and hook as enumerated in the [surface inventory](issue-50-surface-inventory.md#public-functions-modules-and-data) and [Q5–Q79 decisions](sqlparse-successor-decisions.md#callable-navigation-pipeline-and-utility-apis). The 540-node mapping retains the historical stage assignments; direct helper, mutation, extension and installed integration evidence is reported separately in [S6](successor-s6-parsing-grouping.md), [S8](successor-s8-formatting.md), [S11](successor-s11-cli.md), [S12](successor-s12-pre-commit.md) and [S13](successor-s13-independence.md), as well as the no-upstream and hook probes above. |
| Intentionally excluded | Direct `_TokenType` construction/subclassing (Q60), direct private helpers Q80–Q90, arbitrary internal monkeypatching/replacement and transparent upstream namespace/object interchangeability. Observable effects through supported APIs remain required; see [individual exclusions](sqlparse-successor-decisions.md#individually-excluded-internal-apis) and the [specification](sqlparse-successor-spec.md#outside-the-initial-contract). |
| Deferred or outside initial platform scope | macOS/Windows successor support is [#49](evidence-access.md#historical-development-records); PyPy and free-threaded CPython are outside the initial claim. A production parse/format acceleration investigation is optional [#77](evidence-access.md#historical-development-records). These do not erase Milestone 1's separate platform requirements. |

The stage labels on each node are the original S1 planning assignments, not
proof of exclusive coverage of a single surface or a new unsupported-API
classification. The approved inventory and individual decisions remain the
surface-level coverage authority.

The reconciliation helper's focused regression checks passed **5 tests** in
`tests/test_s14_reconciliation.py`; the subsequent full development gate passed
**849 Python tests**, all 17 Rust tests, lint and strict 12/12 frozen native
acceptance. These are additional local checks, not 849 additional adapted
baseline cases; they do not change the per-interpreter counts above.

## Source, build and environment provenance

- Source revision: `0096f5d6a9bbbca322e81150d077720418524624` (S13 completion).
- Host: Linux x86-64, kernel `7.0.0-42-generic`, glibc 2.43, Intel Core i7-10875H.
- Build tools: Maturin 1.16.0, Rust 1.99.1, uv 0.12.5.
- Oracle: `sqlparse==0.6.1`; tests used pytest 9.2.0.
- Each wheel was CPython-specific and tagged `manylinux_2_34_x86_64`.

| CPython | Release wheel SHA-256 |
| --- | --- |
| 3.10.21 | `4f7af20e88c49a4c1608754675535949efb99e766d3f7049920a1f820866112d` |
| 3.11.16 | `c6db404e544b35c4fc67b53a152a5f207dcf14ea85ef9e75f94414deb501e351` |
| 3.12.14 | `3096d3815f8f0eb7397ee3e4e02b151332ad9c59d057d5c69f1909207758a4a2` |
| 3.13.15 | `e649eda0e8db482d1497c2f5ec717e27376c5ba6cab244251c90dc4dd86f688a` |
| 3.14.4 | `3c8d23ec20dba84adc166298034d14d9af16959e03f7a77bad2f9e91392876ef` |

Artifacts and temporary environments were retained under
`/path/to/work/m2-matrix-wheels/`, `/path/to/work/m2-no-upstream-*` and
`/path/to/work/m2-adapted-*` on the executing host; they are not repository
artifacts.

## Commands

The following commands were run from the repository checkout. The first command
built all five interpreter wheels from the same source tree:

Disclosure note (2026-12-06): local checkout/interpreter locations in these
historical command renderings are normalized to `$CHECKOUT` and `$PY310` through
`$PY313`. They stand for the original absolute paths; a reproduction must supply
matching interpreters and an absolute checkout path before leaving the checkout.
The recorded source, interpreter versions, artifact hashes and results above are
unchanged, and this normalization is not a fresh matrix execution.

```bash
.venv/bin/maturin build --locked --release \
  --interpreter "$PY310" \
  "$PY311" \
  "$PY312" \
  "$PY313" \
  /usr/bin/python3.14 --out /path/to/work/m2-matrix-wheels
.venv/bin/python scripts/audit_distributions.py /path/to/work/m2-matrix-wheels/fast_sqlparse-0.2.0-cp310-cp310-manylinux_2_34_x86_64.whl /path/to/work/m2-matrix-wheels/fast_sqlparse-0.2.0-cp311-cp311-manylinux_2_34_x86_64.whl /path/to/work/m2-matrix-wheels/fast_sqlparse-0.2.0-cp312-cp312-manylinux_2_34_x86_64.whl /path/to/work/m2-matrix-wheels/fast_sqlparse-0.2.0-cp313-cp313-manylinux_2_34_x86_64.whl /path/to/work/m2-matrix-wheels/fast_sqlparse-0.2.0-cp314-cp314-manylinux_2_34_x86_64.whl
.venv/bin/python -m benchmarks.successor_tests check
```

For each Python version, a clean environment was created with `uv venv --python
<interpreter> /path/to/work/m2-no-upstream-<tag>`; its wheel alone was installed
using `uv pip install --python <env>/bin/python --no-deps <wheel>`. From
`/path/to/work`, the following was run for all five environments:

```bash
<env>/bin/python "$CHECKOUT/scripts/probe_no_upstream.py"
```

Separate clean environments `/path/to/work/m2-adapted-<tag>` installed that
interpreter's wheel, pytest and `sqlparse==0.6.1`. From `/path/to/work`, both
commands passed for every version:

```bash
<env>/bin/python -m pytest "$CHECKOUT/benchmarks/successor-reference-0.6.1/adapted/tests" -q
<env>/bin/python "$CHECKOUT/scripts/wheel_smoke.py"
```

The hook was independently installed and exercised against each matching wheel:

```bash
.venv/bin/python scripts/probe_independent_hook.py <wheel> --python python3.<minor>
```

The resource diagnostics ran in the CPython 3.13.15 installed-wheel environment
from `/path/to/work`:

```bash
/path/to/work/m2-adapted-313/bin/python "$CHECKOUT/benchmarks/successor_grouping_scaling.py"
PYTHONPATH="$CHECKOUT" /path/to/work/m2-adapted-313/bin/python "$CHECKOUT/benchmarks/successor_formatting_scaling.py" --output /path/to/work/m2-formatting-scaling.json
```

## Resource and scaling checks

On CPython 3.13.15, `benchmarks.successor_grouping_scaling.py` completed all
wide-tree sizes 100, 500, 1,000 and 2,000 and deep-tree sizes 10, 25, 50 and 90.
Owned/reference recursive tree shapes matched. No crash or abrupt scaling
regression was observed; the largest reported median ratio was 1.07 at wide size
2,000 (0.140/0.132 seconds). Five samples per route are diagnostic, not a
performance acceptance result.

The paired formatting/resource harness completed five workloads with exact
output-hash agreement. Three fresh processes per route reported owned/reference
medians: wide-80 0.0186/0.0174 s, wide-250 0.0611/0.0554 s, deep-12
0.00137/0.00136 s, deep-40 0.00353/0.00430 s, and multi-20 0.0121/0.0115 s.
Linux peak RSS includes interpreter imports and warmup; owned peaks were about
39.2–39.4 MiB and reference peaks about 21.2–21.7 MiB. This is process high-water
accounting, not incremental allocation. Raw local report SHA-256:
`2cd75fe3393234a6f0d578e2dfe7e3f6b91c79b85503b96065978e401d5399c6`.

## Boundaries

This is observed Linux x86-64 evidence for the named source and interpreter
versions, not macOS/Windows support evidence. It does not close Milestone 1's
separate platform acceptance gap. Final split performance is reported separately
in `BENCHMARKS.md` and remains subject to its stability qualification.
