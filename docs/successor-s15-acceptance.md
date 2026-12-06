# Milestone 2 S15: final Linux split and successor acceptance

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

## Decision and result

The maintainer accepted the complete 12-batch reduced-sampling release timing
result on 2026-11-11 as satisfying the existing numeric split performance
criterion. The measured equally weighted geometric mean was **27.265×**, with
all individual ratios between 18.40× and 34.30×. Pyperf warnings and the two
incomplete higher-sampling attempts are retained in
[BENCHMARKS.md](../BENCHMARKS.md); the accepted result is not represented as a
stable high-precision estimate.

Milestone 2 acceptance is demonstrated for **Linux x86-64 / CPython 3.10–3.14**
on the recorded source revision. This does not establish macOS/Windows support or
close Milestone 1's independent platform-acceptance gap.

## Correctness and development gate

On 2026-11-11, `.venv/bin/python scripts/dev.py check` passed:

- Ruff, rustfmt, Clippy and the keyword-table drift check.
- All 17 Rust tests.
- Native rebuild and checkout/extension/routing identity smoke check.
- **844 Python tests passed.**
- Strict frozen acceptance passed all 12 batches: exact token and split output,
  native route for all cases, no fallback or routing errors.

The separate release extension build passed the same strict acceptance before
timing. `benchmarks.acceptance check` verified the 12 frozen inputs, exact pinned
reference outputs and upstream source inventories. Extended verification passed
2,048 exact token checks, 4,096 native split checks across both strip modes, 256
stable-configuration concurrent native calls and four fallback compatibility
checks, with zero token mismatches.

## Installed Linux CPython matrix

The [S14 report](successor-s14-linux-matrix.md) records the release artifact
matrix on CPython 3.10.21, 3.11.16, 3.12.14, 3.13.15 and 3.14.4. On every
interpreter, all 540 adapted upstream cases executed (537 passed, 2 xfailed,
1 xpassed), and installed no-upstream checks, coexistence, hook/file effects and
wheel attribution audits passed. Fresh follow-up reruns and the final 540-node
reconciliation are linked from the report, together with surface classifications,
per-wheel hashes, commands, resource observations and environment provenance.

The S13 report provides the wheel/sdist audit, independent wheel and sdist
installation, no-upstream API coverage and coexistence evidence. The S14 report
extends installed wheel, no-upstream and hook checks to all five target
interpreters. Together these reports cover the agreed Linux runtime-independence
and integration checks.

## Release split performance

The release extension was built from source revision
`0096f5d6a9bbbca322e81150d077720418524624` on Linux x86-64 / CPython 3.12.14.
Strict release preflight passed all 12 cases before timing. The complete timing
file contains reference and native public-call results for every frozen batch;
the aggregation, all per-case ratios, source/build/harness fingerprints and
statistical warnings are recorded in [BENCHMARKS.md](../BENCHMARKS.md). The
[raw pyperf file (restricted)](evidence-access.md#historical-source-reports)
is retained with the same SHA-256 as the original local output.

The maintainer accepted the lower-sampling run (`--processes 6 --values 3
--warmups 1 --min-time 0.05`) because all 12 cases completed and the aggregate
exceeded the 3× threshold by a wide margin. The README's higher-sampling run
(`--processes 30 --values 5 --warmups 2 --min-time 0.5`) was attempted twice; it
exceeded the local execution limits before all 24 measurements completed. Both
partial runs and their pyperf warnings are explicitly excluded from aggregation.

## Scope and remaining work

The accepted compatibility surface, Linux interpreter matrix, runtime
independence, installed integration, resource observations and final split
performance evidence are documented in the linked stage reports. No new parsing
or formatting acceleration is required for this acceptance; optional acceleration
and macOS/Windows support remain separate follow-up work. No package publication
is authorized by this report.
