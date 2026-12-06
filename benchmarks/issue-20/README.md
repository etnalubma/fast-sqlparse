# Issue #20 measurement evidence

Fresh evidence for the surrogate-scan removal and profiling-harness fixes.
The frozen acceptance inputs and historical reports are preserved separately.

Measurements use the pinned sqlparse 0.6.0 reference, not the planned 0.6.1
migration. Raw pyperf JSON retains worker metadata, sample values, calibration,
and warnings derivable through `python -m pyperf stats`.

Run from the repository root after preparing the checkout and building release:

```bash
uv sync --locked --no-install-project
uv run --locked --no-sync maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.acceptance strict
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.dispatch_profile --processes 6 --values 5 --warmups 1 --min-time 0.05 -o benchmarks/issue-20/dispatch-profile.json
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.acceptance_timing --processes 30 --values 5 --warmups 2 --min-time 0.5 -o benchmarks/issue-20/acceptance-timings.json
uv run --locked --no-sync python -m benchmarks.acceptance aggregate benchmarks/issue-20/acceptance-timings.json
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync cargo bench --locked --bench split
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.scaling_memory --backend both --repeat 5 --timeout 30 --quiet --output benchmarks/issue-20/scaling-memory.json
```

The dispatch profile compares the current public wrapper, the pre-issue-20
control flow (`surrogate_scan_baseline_*`), the older sorted-keyword path, and
direct native binding. The issue-20 comparator reproduces `9554b6b`'s public
call and routing functions with the unchanged configuration gate and native
binding. It is an in-process comparator, not a separate before-build artifact.
The native implementation is unchanged by this optimization.

Fresh reports are written once; use new output paths for further experiments.
See `BENCHMARKS.md` for measured outcomes, variability and acceptance limitations.

## Retained files and audit

- `dispatch-profile.json`: all 75 measurements (three dispatch microbenchmarks,
  four paths × 12 frozen + six short cases); six workers × five measured values.
- `acceptance-timings.json`: all 24 measurements; 30 workers × five values,
  two warmups and a 0.5-second minimum. Aggregation reports 27.343× against 0.6.0.
- `*.stats.txt`: complete pyperf statistics and variability warnings.
- `criterion.json`: three standalone Rust cases with original 100-sample
  iteration/time arrays and bootstrap estimates. Criterion time units are ns.
- `scaling-memory.json`: 320 isolated split-process records / 160 paired exact
  output comparisons, and 32 exact token comparisons; includes import baselines.
- `summary.json`: deterministic sample summaries, all 12 before-path/current
  comparator ratios, validated acceptance aggregate, resource records and hashes.
- `summarize.py`: generate the summary and capture Criterion output on the initial
  run; on subsequent runs verify the retained summary/stats against their sources.

```bash
uv run --locked --no-sync python benchmarks/issue-20/summarize.py
uv run --locked --no-sync python -m pyperf stats benchmarks/issue-20/dispatch-profile.json
uv run --locked --no-sync python -m pyperf stats benchmarks/issue-20/acceptance-timings.json
uv run --locked --no-sync python -m pyperf metadata benchmarks/issue-20/dispatch-profile.json
```

The measured revision is `466485189bf3305b240f904e047d2a8472494a0c` with a dirty
tree containing these harness fixes. The raw metadata fingerprints the exact
wrapper, dispatch/timing drivers and release extension. No Rust code changed;
the native Criterion baseline uses `benches/split.rs` from that revision.
The profile records powersave/turbo-enabled CPU configuration; the machine was
not system-tuned. Most profile results and every acceptance measurement carry
pyperf variability warnings; do not interpret the geometric means as precise
cross-host guarantees or the descriptive 1.616× comparator ratio as a stable win.
