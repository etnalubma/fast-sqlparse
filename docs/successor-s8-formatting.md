# Milestone 2 S8 grouped formatting evidence

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

## Review follow-up: process-specific timing and RSS

The original diagnostic below used `ru_maxrss`, which can inherit the launcher's
high-water floor. The revised harness reads Linux `/proc/self/status` `VmHWM`
after each fresh `exec`. A regression launches a worker from a process holding
160 MiB and verifies the worker's `VmHWM` is lower than its inherited
`ru_maxrss`; this verifies the specific floor issue rather than treating a
numeric RSS value alone as evidence. The worker imports only its selected route.

At commit `83d3c65` plus the review-fix harness changes, on Linux x86-64,
CPython 3.13.15, sqlparse 0.6.1, an Intel i7-10875H and a checkout-local
Maturin 1.16.0 / Rust 1.99.1 dev extension, the following command wrote a
**new** report:

```bash
.venv/bin/python -m benchmarks.successor_formatting_scaling --output benchmarks/issue-69-s8-formatting-rss-20261109.json
```

The [raw report (restricted)](evidence-access.md#historical-source-reports)
contains all 30 samples, input/output hashes, the Python and harness identity,
per-route package paths, versions and Python source hashes. Its SHA-256 is
`fc43406dfd283bdfb4c5385414e59348e46323abc9c7613c95be045bb81a6735`.
The loaded dev extension was
`python/fast_sqlparse/_native.cpython-313-x86_64-linux-gnu.so`, SHA-256
`eec8f189c4384e7f38c8975d51df7e8eafe0e420d5d7acc491f92f73372fe456`;
formatting itself uses the owned Python pipeline.

| Case | Median owned/reference seconds | Median owned/reference VmHWM KiB |
| --- | --- | --- |
| 80 columns | 0.01981 / 0.01788 | 39,928 / 21,976 |
| 250 columns | 0.06168 / 0.05461 | 39,848 / 22,456 |
| 12 nested parentheses | 0.00126 / 0.00119 | 39,900 / 21,872 |
| 40 nested parentheses | 0.00352 / 0.00332 | 39,904 / 21,860 |
| 20 statements | 0.01310 / 0.01187 | 39,924 / 21,904 |

Each route has three isolated samples per case and exact matching output hashes.
The owned peak was already reached by the end of warmup in every sample; it
includes the interpreter, extension, imports and warmup, so it is not incremental
formatter allocation. Reference workers include their own interpreter/imports.
The untuned host, small sample count and short duration limit conclusions: for
example, owned 20-statement samples ranged 0.01264–0.01826 s and reference
samples 0.01156–0.01878 s. This is not a native formatter or speedup claim.
`.venv/bin/python -m pytest tests/test_successor_cli.py
tests/test_successor_formatting_scaling.py -q` passed nine tests, and the full
code gate subsequently passed 842 Python tests and strict native acceptance.

## Follow-up: reindent implementation and local verification

The later S11 checkout completes the missing owned `ReindentFilter` and
`AlignedIndentFilter`, including their public helper methods and submodule
identities. The formatter configures grouped filters in reference order and
enables grouping when its direct `build_filter_stack` API needs it. Source
attribution and hashes are recorded in the living source-adoption manifest.
The following results supersede the interim reindent gap below, which is retained
as the historical record. They do not establish the platform matrix or native
formatting acceleration.

On Linux x86-64, CPython 3.13.15, sqlparse 0.6.1 and a checkout-local Maturin
dev extension, starting from `ab1ee77` with the working-tree changes:

```bash
uv sync --locked --no-install-project
.venv/bin/python scripts/dev.py native-test tests/test_successor_formatting.py benchmarks/successor-reference-0.6.1/adapted/tests/test_format.py -q
.venv/bin/python -m pytest tests/test_successor_formatting.py tests/test_successor_engine.py benchmarks/successor-reference-0.6.1/adapted/tests/test_format.py benchmarks/successor-reference-0.6.1/adapted/tests/test_regressions.py -q
.venv/bin/python -m pytest benchmarks/successor-reference-0.6.1/adapted/tests/test_dos_prevention.py -q
.venv/bin/python -m benchmarks.successor_tests check
.venv/bin/python -m benchmarks.successor_formatting_scaling
.venv/bin/python scripts/dev.py check
.venv/bin/python -m benchmarks.acceptance strict
```

The first command passed 94 with two xfails; after adding direct helper and Q73
checks, the second passed 221 with **two xfails and one xpass**, preserving the
upstream marks. The eight resource tests passed, including large tuple/identifier
limits, deep nesting and malformed quote handling. Independent assertions check
active right-margin failure, the reference's extra Python-output whitespace line,
and the successful comment/newline regression. The source check verified all 21
source mappings and 540 baseline IDs. The code gate passed lint, formatting, Clippy,
17 Rust tests, keyword drift, rebuild/routing and 832 Python tests, but its process
timed out while running the final strict acceptance. Strict run separately passed
12/12 token and split batches with native routing. The later S11 full gate ran to
completion and passed 838 Python tests and strict acceptance; see the
[S11 report](successor-s11-cli.md).

The **earlier** formatting diagnostic compares exact output hashes before summarizing three
isolated-process samples per route. Median owned/reference seconds were 0.0190 /
0.0184 (80 columns), 0.0613 / 0.0654 (250 columns), 0.00130 / 0.00140
(12 nested parentheses), 0.00493 / 0.00375 (40 nested parentheses), and
0.01272 / 0.01307 (20 statements). Each process reported a 37,512 KiB lifetime
peak RSS; this includes imports and the inherited high-water floor and is not a
useful per-call allocation comparison. The three samples, untuned host, short
durations and observed spread limit interpretation; these are diagnostic numbers,
not speedup or native-formatter claims. The original harness is preserved in
commit `83d3c65`; its measurement is superseded by the report above.
For example, the three 40-deep owned samples ranged from 0.00368 to 0.00680 s,
while reference samples ranged from 0.00373 to 0.00399 s; at 250 columns the
respective ranges were 0.0602–0.0641 s and 0.0615–0.0699 s.

Issue #69 was explicitly authorized by a maintainer comment on 2026-11-08.
This document records interim implementation evidence; it does not claim S8
acceptance or complete grouped-format compatibility.

The owned formatter now runs its grouped statement pipeline and includes
statement filters for comment removal, operator spacing, and whitespace
normalization. The active `right_margin` path preserves the reference's observed
`NotImplementedError` at statement-processing time. Reindentation and aligned
indentation currently fail explicitly with `NotImplementedError` rather than
silently returning incorrectly formatted SQL; full formatting acceptance remains
outstanding.

## Interim verification

On Linux x86-64 / CPython 3.13:

- `.venv/bin/python scripts/dev.py native-test tests/test_successor_formatting.py -q`
  — **14 passed**. This covers the existing S7 exact-output/error tests and
  targeted grouped-filter reference differentials.
- `.venv/bin/python -m pytest
  benchmarks/successor-reference-0.6.1/adapted/tests/test_format.py -q`
  — **45 passed, 31 failed, 2 xfailed**. No xpasses. Comment-hint and nested
  trailing-whitespace failures from the first run were fixed. Remaining failures
  are unimplemented reindent/aligned-indent behavior and serializer interaction
  with reindent.
- `.venv/bin/python scripts/dev.py check` — **822 passed, 2 failed** in the full
  Python suite; all 17 Rust tests, lint, formatting, Clippy, keyword drift, and
  native rebuild/routing checks passed. Both failures are successor-test
  manifest checks: the changed `python/fast_sqlparse/__init__.py` no longer
  matches its recorded source hash, so validation stops before the targeted
  manifest assertions. Updating the manifest would alter existing source
  adoption evidence and needs deliberate reconciliation.

No wide/deep resource regression or representative end-to-end timing/RSS
measurement has been completed. No native formatter execution or performance
claim is made. Full upstream formatting acceptance, custom filter lifecycle and
mutation coverage, module identity checks, Q73 assertions, and the repository
code gate remain outstanding.
