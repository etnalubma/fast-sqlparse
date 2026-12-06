# Milestone 1 assessment — issue #21

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Date: 2026-11-04. Final local assessment against `sqlparse==0.6.1`, following
the merged #29 migration in PR #43. This report records observed results from one
Linux/CPython environment. It does not claim universal compatibility or full
platform support.

## Outcome

The local correctness and native-routing gates passed on the frozen corpus and
bounded/extended samples. The full 12-case public-call timing run measured a
**26.572× equally weighted geometric-mean speedup**, above the required 3× target.
All 12 timing cases were output-verified and natively routed. The run also
reported repeated pyperf instability/outlier warnings; the numerical threshold
passed, but the measurement is not a low-variance guarantee.

The milestone is **not fully accepted**: only Linux x86-64 / CPython 3.12.14 was
locally observed, hosted matrix jobs were unavailable, and release installation
was verified only on this local platform. These are outstanding platform-evidence
gaps under the completion contract. Finite corpus passes are not a universal
compatibility claim.

## Environment and provenance

- Source revision: `ac6128aae97c0a6627f89280fd63581871f70f4e` (clean tree during
  acceptance measurements).
- OS: Linux x86-64, kernel `7.0.0-42-generic`, glibc 2.43.
- CPU: Intel Core i7-10875H @ 2.30 GHz, 16 logical CPUs. Pyperf recorded
  `powersave`, turbo enabled and a 99°C package temperature in its initial sample;
  the host was not tuned for this run.
- CPython 3.12.14, Rust 1.99.1, sqlparse 0.6.1, pyperf 2.10.0,
  maturin 1.16.0; locked Python and Cargo dependencies.
- Extension profile: release. Native source SHA-256:
  `fdb5e483a9edf8a4fec4b338f04ad1debd26a4031d5f12f43f8ee98383f2b895`.
  Release extension SHA-256:
  `f019401b17a0d9048b3165eee54d8a73e2b281e72bd98a13ebb19c5099205f94`.
- Frozen manifest SHA-256:
  `5dd825d544407a32d242381162471530cdadc236ee1b378bc997b409bee5534a`.

The timing harness records the wrapper and harness hashes in every pyperf run.
Versioned raw JSON, tokenizer reproduction instructions and artifact hashes are
in [`benchmarks/issue-21/`](../benchmarks/issue-21/README.md). The original
`/tmp/issue21-*` files remain local; checked-in report copies were verified by
SHA-256. The built wheel is temporary and is not included.


Exact primary commands:

```bash
uv sync --locked --no-install-project
python3 scripts/dev.py check
uv run --locked --no-sync python -m benchmarks.acceptance check
uv run --locked --no-sync python -m benchmarks.verify
uv run --locked --no-sync python -m benchmarks.extended_verification
uv run --locked --no-sync maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.acceptance strict --output benchmarks/issue-21/strict-release.json
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.acceptance baseline --output benchmarks/issue-21/baseline-release.json
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.acceptance_timing --processes 30 --values 5 --warmups 2 --min-time 0.5 -o benchmarks/issue-21/acceptance-0.6.1.json
uv run --locked --no-sync python -m benchmarks.acceptance aggregate benchmarks/issue-21/acceptance-0.6.1.json
uv run --locked --no-sync python -m pyperf stats benchmarks/issue-21/acceptance-0.6.1.json
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.dispatch_profile --case short_simple --case short_join --case short_subquery --case short_comments --case short_unicode --case short_procedural --processes 6 --values 5 --warmups 1 --min-time 0.05 -o benchmarks/issue-21/short-latency-0.6.1.json
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.scaling_memory --backend both --repeat 5 --timeout 30 --quiet --output benchmarks/issue-21/scaling-memory-0.6.1.json
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.scaling_memory --family upstream-tuples --sizes 5000 --backend both --repeat 5 --timeout 30 --quiet --output benchmarks/issue-21/upstream-pathology-0.6.1.json
uv run --locked --no-sync python -m benchmarks.tokenizer_samples --output benchmarks/issue-21/tokenizer-0.6.1.json
```

Release wheel/install reproduction used:

```bash
uv run --locked --no-sync maturin build --locked --release --out /path/to/work/issue21-wheel
uv venv /path/to/work/issue21-wheel-venv
uv pip install --python /path/to/work/issue21-wheel-venv/bin/python 'sqlparse==0.6.1' /path/to/work/issue21-wheel/*.whl
```

The installed-wheel smoke was run with that venv's Python from `/tmp`, outside
the checkout. It asserted native import and route, exact public split/tokens,
stream fallback, custom-lexer fallback, and native routing after default
restoration.

## Correctness and native routing

| Check | Outcome |
|---|---|
| `python3 scripts/dev.py check` | Passed: Ruff, rustfmt, Clippy, nextest configured for the empty Rust suite, generated table check, rebuilt native extension, 640 pytest tests, strict acceptance |
| Frozen integrity/reference check | 12/12 frozen 0.6.0 expected outputs validated against active sqlparse 0.6.1; source inventories verified |
| Release strict acceptance | 12/12 exact split results, 12/12 exact token streams, 12 native / 0 fallback, no routing errors |
| Bounded differential | 452 split checks: 448 native and 4 intended fallback; 221 exact native token comparisons, 2 fallback token exclusions, zero mismatches; 64 generated cases / 128 generated split checks |
| Extended verification | 2,048 exact token checks; 4,096 exact native split routes; 256 exact native concurrent calls across 8 threads; 4 intended fallback checks; zero mismatches |

The separate #29 old/new reference comparison remains the migration evidence:
2,286 case observations, 4,572 exact split comparisons and 2,286 canonical-token
observations with zero old/new differences. Its scope and provenance are detailed
in [the migration report](sqlparse-0.6.1-migration.md).

## Full 12-case performance acceptance

The prescribed run used 30 processes, 5 values per process, 2 warmups and a
0.5-second minimum. Each case passed strict output/native-route preflight. The
24 reference/native measurements took **2 h 3 min 39 s**. Means and standard
deviations are seconds per complete public call, including dispatch and binding.
Input bytes per second are derived from frozen input bytes divided by the means;
they are throughput context, not an independent acceptance gate.

| Case | Reference mean ± SD | Native mean ± SD | Reference/native | Input bytes/s ref / native |
|---|---:|---:|---:|---:|
| simple, 1,000 | 0.13557 ± 0.011 | 0.004886 ± 0.00036 | 27.74× | 385k / 10.69M |
| simple, 10,000 | 1.3090 ± 0.09 | 0.04820 ± 0.0012 | 27.16× | 399k / 10.84M |
| join, 1,000 | 0.31594 ± 0.028 | 0.009723 ± 0.00092 | 32.49× | 284k / 9.23M |
| join, 10,000 | 3.0068 ± 0.12 | 0.09641 ± 0.0081 | 31.19× | 305k / 9.52M |
| subquery, 1,000 | 0.31229 ± 0.025 | 0.01211 ± 0.0009 | 25.78× | 390k / 10.05M |
| subquery, 10,000 | 3.1172 ± 0.11 | 0.12115 ± 0.009 | 25.73× | 400k / 10.29M |
| comments, 1,000 | 0.19177 ± 0.010 | 0.007730 ± 0.00060 | 24.81× | 771k / 19.12M |
| comments, 10,000 | 2.0062 ± 0.23 | 0.08694 ± 0.0143 | 23.08× | 747k / 17.23M |
| Unicode, 1,000 | 0.14323 ± 0.017 | 0.004943 ± 0.00035 | 28.98× | 389k / 11.26M |
| Unicode, 10,000 | 1.2723 ± 0.09 | 0.04896 ± 0.0039 | 25.99× | 461k / 11.98M |
| procedural, 1,000 | 1.0118 ± 0.07 | 0.04132 ± 0.0037 | 24.49× | 414k / 10.13M |
| procedural, 10,000 | 10.1266 ± 0.8 | 0.43713 ± 0.035 | 23.17× | 416k / 9.65M |

**Equally weighted geometric mean: 26.5719×; target ≥3×: passed.** Returned
statement counts are 1,000/10,000 for simple, joins, subqueries and Unicode;
2,001/20,001 for comments and 2,000/20,000 for procedural scripts. These are
not inferred from script repetitions or semicolon counts.

Pyperf warned on all measurements that sample variability did not establish less
than 1% variation. It reported significant outliers, including a reference
`simple_1000` maximum 82% above its mean, native `join_1000` maximum 86% above
its mean, and native `comments_10000` maximum 105% above its mean. The 30×5
protocol passed and every ratio exceeded 3×, but this busy, hot, powersave-governed
host limits precision. Interpret the result as a measured local acceptance pass,
not a stable cross-machine performance promise.

## Separate latency, tokenizer and native measurements

The focused short profile used 6 processes × 5 values, 1 warmup, 0.05-second
minimum. Public split means (microseconds; each sample carried pyperf instability
warnings):

| Input | Public split |
|---|---:|
| simple | 25.7 ± 1.6 |
| join | 30.3 ± 1.7 |
| subquery | 31.2 ± 1.5 |
| comments | 28.5 ± 2.3 |
| Unicode | 28.9 ± 1.8 |
| procedural | 29.6 ± 1.1 |

The configuration snapshot alone measured 23.2 ± 1.4 µs; direct native binding
means ranged from 1.97 µs (simple) to 7.58 µs (subquery). This identifies the
Python configuration gate as the dominant measured short-call cost. The old
sorted-check comparator was 91.8 ± 1.9 µs. The surrogate-scan diagnostic was
2.73 ± 0.36 ms on the `simple_1000` batch, not part of the short input timings.

Fully materialized canonical token lists were compared exactly for each 1,000
repetition frozen family and timed in one process with five sequential samples.
These are descriptive timings, not isolated pyperf confidence estimates:

| Family | Tokens | Reference mean | Native mean | Ratio |
|---|---:|---:|---:|---:|
| simple | 19,999 | 86.01 ms | 17.41 ms | 4.94× |
| join | 45,999 | 224.91 ms | 43.28 ms | 5.20× |
| subquery | 43,999 | 243.60 ms | 41.06 ms | 5.93× |
| comments | 31,999 | 115.42 ms | 33.88 ms | 3.41× |
| Unicode | 19,999 | 92.94 ms | 16.49 ms | 5.64× |
| procedural | 179,999 | 736.60 ms | 208.16 ms | 3.54× |

Per-sample timings, exact canonical token streams, input hashes, and environment
are retained in `benchmarks/issue-21/tokenizer-0.6.1.json`; reproduce with
`benchmarks.tokenizer_samples`. A broader pyperf attempt covering all 12 cases
exceeded its one-hour command budget during the procedural family and is
incomplete. It is excluded; retained tokenizer timing covers all six families at
1,000 repetitions, not the 10,000-repetition cases. It remains separate from the
public `split()` acceptance aggregate.

At measurement revision `ac6128a`, before PR #46 removed the divergent standalone
`split_sql` implementation and Criterion target, the command
`FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync cargo bench
--locked --bench split` reported 4.2225 µs for one statement, 3.8233 ms for
1,000 and 46.544 ms for 10,000 (100 samples; 5%, 5% and 12% outliers). These
Rust-only results exclude Python bindings and are not representative of the
current native engine. They are retained as historical measurements, not current
Criterion evidence; the current tree no longer defines that Criterion target.

## Scaling, memory and package installation

The standard isolated run covered 8 input families × 4 sizes (1k/2k/4k/8k) × 5
fresh processes × 2 backends: 160/160 matching split pairs, 160/160 native
routes, and 32/32 exact canonical-token comparisons. No child crashed or timed
out. The largest adjacent-size native median growth was 1.715× (upstream tuple
shape); reference's largest was 3.827× for deep nesting. Native growth showed no
severe scaling anomaly in this bounded range. The 5,000-tuple upstream shape
also passed 5/5 split pairs/routes and 1/1 token comparison.

Median lifetime peak RSS was 23.21 MiB reference and 39.99 MiB native; median
post-import baseline was 22.62 MiB and 39.99 MiB, respectively. RSS includes
interpreter/import state, native character tables and allocations, and the
follow-up route diagnostic. It is a process high-water comparison, not an
allocation attribution. The native startup/import premium is visible; no blanket
memory ratio is an acceptance gate.

A release wheel was built and installed with sqlparse 0.6.1 in a clean CPython
3.12.14/Linux environment outside the checkout. Smoke checks passed for native
import, exact public splits and canonical tokens, native per-call routing, stream
fallback, customized-lexer fallback, and native routing after restoring defaults.
Wheel SHA-256:
`f4f3106f002004f81d158b9586ff560bc141c6745a4896b58ce062e37a4627c3`.

## Platform evidence, gaps and next milestone

This task independently observed one local Linux x86-64 / CPython 3.12.14 build,
test run, wheel build and installed-wheel smoke test. macOS, Windows, and other
CPython versions were not exercised here. PR #43's hosted checks and subsequent
master CI runs were unable to start because GitHub reported an account
billing/spending-limit restriction; the jobs have no test steps. CI configuration
is not passing evidence. Re-run the full platform workflow when hosted runners
are available and record each observed combination.

Observed local claims: full local quality/test gate passed; frozen/reference
integrity passed; bounded public compatibility passed; strict 12/12 native
acceptance passed; complete 0.6.1 performance target passed locally; scaling and
local wheel smoke passed. Unobserved claims: compatibility outside finite samples,
platform-wide support and release-wheel behavior on other supported interpreters
and operating systems.

Recommended next milestone: obtain full CPython 3.10–3.14 Linux/macOS/Windows
release-wheel and CI observations, preserving separate result records for each
platform. Do not expand the public API beyond split-only maintenance without a
separate decision.
