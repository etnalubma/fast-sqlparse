# Issue #77: owned parsing acceleration investigation

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

## Decision and scope

**No-go for productionizing the tested eager-token bridge.** On 2026-11-14 the
maintainer approved a parsing-only investigation capped at two engineer-days:
profile short, Unicode, multi-statement, wide and nested complete `parse()` calls,
then test at most one candidate. A go requires exact behavior and customization,
repeatable median improvement of at least 20% on two families, no selected
family regressing by more than 10%, and no more than 20% growth in isolated peak
RSS. These are investigation-specific criteria, not a new general contract.

The initial two runs show promising timing medians on wide and nested inputs;
a third run's nested improvement was below 20%. The tested interface also fails
the required lazy-configuration behavior described below. The
measurements are exploratory and RSS does not resolve incremental allocations.
The prototype is research-only; `fast_sqlparse.parse()` still uses the owned
Python path. Issue [#94](evidence-access.md#historical-development-records)
tracks formatting separately and requires its own experiment approval.

## Baseline profile and candidate

The [profile (restricted)](evidence-access.md#historical-source-reports) compares exact
recursive trees with sqlparse 0.6.1 before profiling ten complete owned calls per
case. SQL inputs, hashes, nine unprofiled samples, source hashes and top functions
are retained there. Its filename says `20261113` in error; the run was on
**2026-11-14**. The five inputs are deterministic synthetic shapes, not a
production distribution.

For the multi-statement case, cProfile recorded 1.725 seconds of exclusive
Python time over ten calls: 0.436 in `grouping.py`, 0.443 in `sql.py`, 0.144 in
`lexer.py`, and 0.350 in other/builtins. Regex matches are in the latter, not
`lexer.py`. Wide had 0.148/0.130/0.060/0.129 seconds in those categories over
0.579 seconds total. These perturbed, file-level exclusive times do not isolate
allocation, scanning, conversion, grouping, or rendering as complete stages.
They suggest both tree processing and lexing are relevant; they do not prove
which interface will yield a production gain.

The one selected research candidate temporarily replaces the lexer function in
the shared Python filter stack. For ordinary default-configured strings it calls
`_tokenize_native`, maps all returned pairs to owned token types, then passes
them through the **owned** statement splitter and grouping. For bytes, streams,
surrogates, invalid inputs and modified lexer configuration it uses the original
owned lexer. The native route materializes every pair before splitting, unlike
the streaming baseline. This is neither the old reference-object Phase 0 bridge
nor a production implementation. The native route is counted explicitly; passing
fallback output is not counted as native parsing.

## Compatibility and the blocking witness

The candidate preflight compared recursive type/value trees, parent links and a
leaf mutation on the five workloads. Bytes, a decoding failure, a text stream,
lone surrogate, an invalid input and a customized keyword lexer matched the
owned route; each correctly used fallback. The selected experimental pytest run
passed 262 owned engine/grouping and adapted upstream parsing/grouping tests.
These finite checks do not establish all class, extension, identity or error
contracts.

`tests/test_issue77_bridge.py` demonstrates a failure at the shared lexer seam:
start `parsestream("SELECT 1; SELECT bridgewitness;")`, consume the first
statement, then add `BRIDGEWITNESS` to the default lexer before consuming the
second. The owned streaming route classifies the later word as `Keyword`; the
candidate has already materialized it as `Name`. Thus the tested shared interface
does not preserve observable customization/laziness. This witness does not prove
that every possible parse-only interface is infeasible. Custom filter lifecycles,
subclasses, error timing, and broader resource and mutation sequences also need
separate evidence for any future design.

## Timing and memory

The [first (restricted)](evidence-access.md#historical-source-reports),
[repeat (restricted)](evidence-access.md#historical-source-reports), and
[third (restricted)](evidence-access.md#historical-source-reports) reports retain
every measured sample and route count. The first two filenames incorrectly say
`20261113`; all runs were on **2026-11-14**. Per case, each run interleaves five
fresh processes per baseline, candidate, and unchanged baseline control; each
worker warms once and measures seven complete calls. The table reports the
median of the five worker medians; ratios are candidate/baseline. Lower is
faster. Control/baseline ranged 0.927–1.103 across the three runs. The host was
shared and unpinned; individual outliers are retained. This is not pyperf, a
confidence interval, or a general performance acceptance run.

| Case | First baseline / candidate ms | First ratio | Repeat ratio | Third ratio |
| --- | ---: | ---: | ---: | ---: |
| Short | 0.437 / 0.400 | 0.915 | 0.873 | 0.983 |
| Unicode | 0.511 / 0.412 | 0.806 | 0.838 | 0.793 |
| Multi, 120 statements | 56.044 / 45.523 | 0.812 | 0.782 | 0.801 |
| Wide, 300 columns | 19.249 / 13.933 | 0.724 | 0.730 | 0.730 |
| Nested, depth 40 | 2.485 / 1.939 | 0.780 | 0.776 | 0.819 |

Each worker records Linux `/proc/self/status` `VmHWM` before and after calls,
including native allocations. Median candidate/baseline peak ratios range from
0.997 to 1.003 across all three runs, but roughly 39 MiB of process/import/warmup
high-water dominates these small inputs. Previous return values can coexist
briefly with the next result, equally in both routes. These are isolated process
peaks, not precise incremental allocation counts or evidence that large
materialized streams stay within the memory budget.

All three reports identify baseline revision
`3d8a8f1c1ecc4f79e8f9a13c15b29bd1710730ec`, the uncommitted experimental harness
hashes, owned Python source hashes, extension path/hash and CPU. Environment:
Linux x86-64, kernel 7.0.0-43, glibc 2.43, Intel i7-10875H, CPython 3.13.15,
sqlparse 0.6.1, rustc 1.99.1 and maturin 1.16.0. The extension was explicitly
built in release mode for measurements. The code gate between the second and
third runs rebuilt a dev extension; release was rebuilt before the third run.
An earlier preflight
and smoke run wrote `/path/to/work/issue77-owned-profile.json` and
`/path/to/work/issue77-bridge.json` with earlier harness revisions; they were
used for initial inspection only, not the reported comparison.

## Reproduction and checks

Use fresh output paths; the tools reject existing reports. The timing tool needs
Linux `/proc` and does not overwrite historical evidence.

```bash
uv sync --locked --no-install-project
.venv/bin/maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.issue77_profile --output /path/to/work/issue77-profile-new.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.issue77_bridge --output /path/to/work/issue77-bridge-new.json
.venv/bin/python -m pytest -p benchmarks.issue77_pytest_plugin tests/test_successor_engine.py tests/test_successor_grouping.py benchmarks/successor-reference-0.6.1/adapted/tests/test_grouping.py benchmarks/successor-reference-0.6.1/adapted/tests/test_parse.py -q
.venv/bin/python -m pytest tests/test_issue77_bridge.py -q
.venv/bin/python scripts/dev.py check
```

The third run used the same bridge command with output
`benchmarks/issue-77-owned-bridge-rerun-20261114.json`.

The candidate-enabled selection passed **262 tests**; the targeted lazy-state
witness passed **1 test**, confirming the observed difference. The ordinary code
gate passed Ruff, rustfmt, Clippy, 17 Rust tests, keyword generation check, 864
Python tests and strict native split acceptance (12/12 exact tokens/splits and
native routes). An earlier code-gate attempt was interrupted during pytest and
did not establish a result. Neither the gate nor the 262-case selection proves
production candidate compatibility.

## Separate production estimate

There is no validated replacement interface, so no credible implementation
estimate for this failed candidate. As a **low-confidence planning allowance**,
investigating and delivering a different compatible lexical bridge could take
roughly **3–6 engineer-weeks**, including interface design, lazy/configuration
and input/error compatibility, complete adapted and extension tests, controlled
time and large-input native-inclusive memory evidence, and integration review.
This is judgment, not measured throughput, a commitment, or authorization. The
range could change materially or the approach could prove unviable; a native tree
redesign would require a separate explicit architecture decision.
