# Rust complexity refactor evidence — 2026-11-16

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

See the [execution and assessment](../../docs/rust-complexity-refactor.md).

The original `summary.json` and compressed raw archive listed below are retained
privately, not distributed in this projection. `manifest.json` remains an
original inventory, not a claim that its archived members are publicly available.
The original measurements have not been altered or rerun.

- `summary.json`: exact source hashes, complete public/direct timing comparisons,
  matched repeat, scaling/RSS medians, and complexity ceiling results.
- `raw-evidence.tar.gz`: original pyperf JSON, captured timing logs, comparison
  output, strict correctness reports, scaling reports, full Mete inventories,
  report-generation script, and baseline/candidate Rust source snapshots.
- `manifest.json`: SHA-256 hashes for the summary and archive and each archive
  member. The archive retains the initial interrupted measurement as partial
  evidence, not as a completed full run.

Baseline revision: `f529822eb9d39113ed21ec09aa9ea2ecee260425`. The candidate is the
uncommitted Rust refactor identified by the seven source hashes in the summary.
Linux x86-64, CPython 3.12.14, Rust 1.99.1, sqlparse 0.6.1, release build;
Mete 0.1.2. Pyperf metadata contains CPU, affinity, timer and extension hashes.

## Timing commands

Build the extension before each measurement. Use a new output filename each time:

```bash
.venv/bin/maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.acceptance strict
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.dispatch_profile --processes 6 --values 5 --warmups 1 --min-time 0.05 -o /path/to/work/new-full.json
```

The first baseline command above was terminated at its 1,200-second command
timeout. The completed entries for the first eight batches remain in
`rust-complexity-baseline.json`. The remaining run uses the same settings with:

```text
--case unicode_1000 --case unicode_10000
--case procedural_1000 --case procedural_10000
--case short_simple --case short_join --case short_subquery
--case short_comments --case short_unicode --case short_procedural
```

The candidate runs the same settings separately for each of the twelve frozen
case IDs and six short case IDs, passing one `--case <id>` per invocation. This
reduces repeated worker preflight cost without changing the measured operation or
sampling settings. Every parent still preflights all frozen and short inputs.

Repeat both builds with the same settings and
`--case short_join --case short_unicode --case procedural_1000`. The baseline
repeat installs the retained CPython 3.12 baseline release wheel with `uv pip
install --python .venv/bin/python --reinstall <wheel>`, followed by a candidate
`maturin develop --locked --release` rebuild. Both repeated extension hashes match
their original build. Baseline-repeat imports resolve to the installed wheel;
candidate imports resolve to this checkout. The baseline repeat's
`native_source_sha256` describes the candidate checkout present at measurement
time, **not** the wheel source. Use the original baseline source snapshot and
matching extension hash to identify that build.

Compare each matching pair with `.venv/bin/python -m pyperf compare_to
<baseline.json> <candidate.json> --table`. Comparisons omit benchmarks absent
from one file and hide statistically insignificant differences by default; the
summary retains every public/direct mean and standard deviation regardless.

## Scaling and complexity

For each release build:

```bash
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.scaling_memory --backend both --repeat 5 --timeout 30 --quiet --output /path/to/work/new-scaling.json
mete functions src --pattern '**/*.rs' --language rust --format json
```

Each scaling report retains 320 process records, 160 exact paired output/route
comparisons and 32 exact-token comparisons. RSS is process high-water accounting,
including imports and the untimed routing check, not incremental native memory.

These measurements assess this local refactor. Pyperf instability warnings and
control drift remain explicit; they do not establish a new universal speedup or
the complete reference/native performance-acceptance aggregate.
