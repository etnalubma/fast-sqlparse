# Rust complexity refactor

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

## Contract and execution plan

For every function, method, and closure reported by Mete under `src/**/*.rs`,
require cyclomatic complexity (CC) at most 10 and cognitive complexity at most
15. Include tests and generated Rust. Preserve exact sqlparse 0.6.1 behavior,
native routing, UTF-8 spans, and first-match recognition order.

Baseline hotspots (Mete MCP, 2026-11-16):

| Function | CC | Cognitive |
| --- | ---: | ---: |
| `phrase_match` | 29 | 41 |
| `scan` | 23 | 153 |
| `split_tokens` | 24 | 108 |
| `numbers::recognize` | 14 | 18 |
| `Delimiters::new` | 8 | 16 |

Separate phrase families, numeric rules, ordered scanner stages, delimiter
indexing, and splitter state transitions into cohesive private helpers. Prefer
borrowed input and static dispatch; preserve allocation reuse and negative
split levels. Check both complexity budgets after each stage. Existing exact
token/split differentials remain the compatibility authority.

## Predeclared regression measurement protocol

The hypothesis is that responsibility-based extraction meets both complexity
budgets without changing results or introducing a reproducible timing regression.
This is a source-refactor regression comparison, not renewed platform or full
performance acceptance.

- Record baseline/candidate revision and source diff, extension hashes, resolved
  imports, interpreter/toolchain, host, CPU availability, and build profile.
- Build both with `.venv/bin/maturin develop --locked --release`; retain a
  baseline wheel so the baseline can be measured again after the candidate.
- Before timing require strict frozen native acceptance. The existing dispatch
  harness also checks all frozen and short outputs/routes outside measurement.
- Use all six short cases and all twelve frozen batches with the unchanged
  `benchmarks.dispatch_profile` harness. Keep public and direct-binding results
  separate. Its Python configuration measurements are unchanged drift controls;
  its legacy-wrapper comparators also call the measured native build.
- Use `--processes 6 --values 5 --warmups 1 --min-time 0.05` identically for both
  builds, with fresh outputs under `/path/to/work`. Run benchmarks serially.
- Compare baseline then candidate; repeat baseline then candidate for suspected
  regressions or inconclusive results, using identical selected cases and settings.
  Preserve all attempts, warnings, raw data, and pyperf comparisons.
- Any reproducible slowdown beyond observed variation requires investigation and
  blocks completion. Assess per-case effects, variation, controls and drift; no
  aggregate can hide a regression. Stop after the matched repeat if still
  inconclusive and report performance unresolved rather than accepting it.
- Run the existing adversarial scaling/memory harness for both implementations
  with the same settings. Preserve output equality, routes, individual timings,
  and RSS; investigate crashes or severe scaling regressions.

Correctness gates: rebuilt focused tokenizer/split tests, `scripts/dev.py check`,
release extended verification, and release strict frozen acceptance. Final Mete
verification uses the full function inventory, not only a CC-filtered query.
Record results below after executing the plan.

## Implementation and measured complexity

Baseline revision: `f529822eb9d39113ed21ec09aa9ea2ecee260425`. The candidate source
hashes and full inventories are retained in the
[evidence directory](../benchmarks/rust-complexity-20261116/README.md).

- `src/lib.rs` retains the ordered phrase table and scanner orchestration.
  Recognition stages return borrowed-input byte endpoints and run lazily in the
  original first-match order. Symbol runs share a focused character-class helper.
- `src/phrases.rs` separates timezone casts, phrase sequences and GO counts.
  Timezone intermediate boundaries and ordinary phrase final-only boundaries are
  distinct. GO still consumes exactly one whitespace character. Matching the
  first phrase word once removes the previous duplicate prefix check.
- `src/numbers.rs` separates hexadecimal and exponent recognition while retaining
  bounded decimal/integer backtracking and numeric rule order.
- `src/delimiters.rs` indexes dollar tags in a dedicated helper, retaining the
  existing quote/comment/bracket algorithms and opener eligibility checks.
- `src/splitter.rs` owns a private `SplitState` and `Block` enum. Transition methods
  separate punctuation, openings, nested blocks, closings and boundaries. Reset
  clears and reuses the block vector. Uppercase text is allocated only for keyword
  transitions and pending transaction-name checks, rather than every token.
  Negative levels, pre-token emission, comment hierarchy and BEGIN lifetime are
  preserved. No binding or public interface changed.

Mete **0.1.2**, Rust language, `src/**/*.rs`, full unfiltered function inventory:

| Original entry | Before CC / cognitive | After CC / cognitive |
| --- | ---: | ---: |
| `phrase_match` | 29 / 41 | 1 / 0 |
| `scan` | 23 / 153 | 2 / 1 |
| `split_tokens` | 24 / 108 | 4 / 4 |
| `numbers::recognize` | 14 / 18 | 10 / 12 |
| `Delimiters::new` | 8 / 16 | 5 / 6 |

The table includes orchestration functions; the new helpers are measured too.
Phrase helpers peak at **5 / 5**, splitter helpers at CC **5**, cognitive **6**,
and the new scanner helpers at CC **7**, cognitive **8**. Across **159 reported
entries** (including anonymous entries and tests), maximum CC is **10**, maximum
cognitive complexity is **15**, and **zero entries violate either ceiling**.
The unchanged experimental formatter accounts for the cognitive maximum of 15.
`lib.rs`'s duplicate count decreases from 7 to 1 and its reported maintainability
index rises from 62 to 64; these secondary metrics do not replace the ceilings.

Recheck both ceilings, including functions whose CC is low but cognition is high:

```bash
mete functions src --pattern '**/*.rs' --language rust --format json | .venv/bin/python -c 'import json, sys; functions = json.load(sys.stdin)["functions"]; bad = [f for f in functions if f["cc"] > 10 or f["cognitive"] > 15]; print(bad); sys.exit(bool(bad))'
```

This is a verified property of the delivered source with the recorded analyzer,
not an automatic promise about future edits or different analyzer versions.

## Correctness outcomes

Local Linux x86-64, CPython 3.12.14, Rust 1.99.1, sqlparse 0.6.1:

| Exact command | Outcome |
| --- | --- |
| `uv sync --locked --no-install-project` | Prepared the locked environment |
| `.venv/bin/python scripts/dev.py native-test tests/test_tokenizer.py tests/test_split.py -q` | Rebuilt dev extension, verified checkout/native route; **196 passed** |
| `.venv/bin/python scripts/dev.py check` | Ruff, rustfmt, strict Clippy, **17 Rust tests**, generated keyword check, rebuilt **879 pytest tests**, **12/12 strict native batches** passed |
| `.venv/bin/maturin develop --locked --release` | Release build succeeded in this checkout |
| `FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.extended_verification` | **2,048 exact token checks**, **4,096 native split checks**, **256 native concurrent calls**, **4 intended fallback checks** passed; no mismatches |
| `FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.acceptance strict --output /path/to/work/rust-complexity-candidate-strict.json` | **12/12 exact native token/split batches**, zero fallback or routing errors |

The restored candidate release build ends in the checkout-local editable layout.
The resolved extension is
`python/fast_sqlparse/_native.cpython-312-x86_64-linux-gnu.so`.
This finite evidence does not broaden the supported platform contract.

## Performance assessment

The [retained report](../benchmarks/rust-complexity-20261116/README.md) records
all 18 workloads, both public/direct boundaries, matched repeats, individual raw
samples, controls, warnings, extension hashes, and reproduction commands.

The first full baseline timed out after 1,200 seconds; completed entries were
preserved. The remaining cases were captured at the same sampling settings.
Candidate cases were run individually to avoid repeated full-corpus worker
preflights; the timed operations, workload set and sampling were unchanged.

Initial candidate/baseline mean ratios (lower is faster):

| Case | Public | Direct binding |
| --- | ---: | ---: |
| simple_1000 | 0.893 | 0.998 |
| simple_10000 | 0.886 | 0.939 |
| join_1000 | 0.872 | 0.897 |
| join_10000 | 0.921 | 0.884 |
| subquery_1000 | 0.861 | 0.880 |
| subquery_10000 | 0.927 | 0.961 |
| comments_1000 | 0.849 | 0.858 |
| comments_10000 | 0.897 | 0.978 |
| unicode_1000 | 0.963 | 0.932 |
| unicode_10000 | 0.951 | 0.935 |
| procedural_1000 | 1.017 | 0.961 |
| procedural_10000 | 0.938 | 0.953 |
| short_simple | 0.951 | 0.972 |
| short_join | 1.036 | 0.938 |
| short_subquery | 0.952 | 0.897 |
| short_comments | 0.934 | 0.839 |
| short_unicode | 1.013 | 0.877 |
| short_procedural | 0.972 | 0.958 |

The three public ratios above 1.0 were statistically insignificant in pyperf's
comparison. In the predeclared baseline/candidate repeat they became **0.946**
(procedural_1000), **0.976** (short_join) and **0.940** (short_unicode), with direct
ratios **0.961**, **0.934** and **0.870**. Thus those slowdowns did not reproduce.
All initial direct-binding means were at or below baseline.

Pyperf still warns about instability. Unchanged Python controls drift too: the
surrogate-scan control was 21% slower in one initial comparison; a legacy sorted
wrapper comparator was 11% slower on repeated short Unicode while public and
direct native calls improved. These are not evidence of a Rust-path regression,
but preclude a blanket performance-improvement claim. The local regression check
found **no reproducible public/direct slowdown beyond observed variation**. It
does not prove zero regression on every input, nor re-establish the full
reference/native performance-acceptance aggregate.

Both scaling reports passed **160/160 paired output/native-route checks** and
**32/32 exact-token comparisons**, retaining 320 isolated-process records each.
Native median time ratios range from **0.819 to 1.097** across the 32 shapes;
the highest ratio is the smallest single-statement case, with larger cases
0.977, 0.911 and 0.938, rather than worsening scaling. Median process peak-RSS
ratios range approximately **0.997–1.002**. No crashes or severe scaling
regressions were observed. RSS includes interpreter/import baseline and the
untimed route probe; it is not an allocation-level guarantee.
