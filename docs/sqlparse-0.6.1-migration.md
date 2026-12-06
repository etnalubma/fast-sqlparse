# sqlparse 0.6.1 migration checkpoint — issue #29

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Date: 2026-11-04. Dependency/provenance adoption and local differential/native
validation are implemented. The maintainer-approved local security report replaces
the earlier pending email-contact requirement. Final milestone performance/platform
assessment remains issue #21.

## Contract and implementation

The effective dependency and fallback is `sqlparse==0.6.1`. The supported public
operation remains `split(sql, encoding=None, strip_semicolon=False)`. No lexer or
splitter behavior change was needed: the installed old/new `lexer.py`,
`keywords.py` and `engine/statement_splitter.py` match their pinned upstream
sources and have identical hashes across releases. That source observation is
supporting evidence; the executed comparisons below establish the bounded result.

The active reference is now separate from frozen v1's 0.6.0 identity. The v1
manifest, compressed expected outputs, templates, old acquired sources and their
independent hashes remain unchanged. V1 reproduction explicitly requires 0.6.0.
Active checks execute 0.6.1 against the historical expected outputs; they do not
replace those expectations. Both source inventories are checked offline.

Changes cover dependency/lock data, current upstream acquisition/inventory,
generated keyword attribution, verification metadata and upstream extraction,
timing guards, clean-wheel CI installation, and active reference documentation.
The generated Rust table's classifications are unchanged; only its source-version
comment changed. BSD notices remain with the acquired sources and project MIT
licensing remains unchanged.

Current timing aggregation requires 0.6.1 provenance. Historical reproduction uses
the explicit `--reference 0.6.0` option, retains the old identity, and rejects mixed
versions. The issue-20 summary helper selects this historical mode; its saved
measurements, stats and summary remain unchanged and reproduce successfully.

Diagnostic baseline output now JSON-escapes lone surrogates, fixing a previously
recorded output-serialization failure without changing frozen JSON serialization.
Migration witnesses also safely retain those inputs. The current nextest version
requires an explicit empty-suite policy: the helper and Bacon use `--no-tests pass`
for the project's zero Rust unit tests. This is not Rust behavioral-test coverage;
the native extension is exercised through rebuilt pytest and acceptance checks.

## Observed local evidence

Environment: Linux x86-64, kernel `7.0.0-42-generic`, glibc 2.43, CPython 3.12.14,
Rust 1.99.1, sqlparse 0.6.1. Reports record source revision
`03bdc0749889251b8357567b8a954ac763d2a867` plus an explicitly dirty worktree,
native-source hash, extension hash and actual build profile. They describe this
checkout's uncommitted migration, not a published revision. The release extension
hash is `2a6039ef2a9b6b00609a200fca3c48823ab8570422a76c58e48d1411a202744f`.

Upstream 0.6.1 tag object: `b47c49f8f776f890f74648c8e4602adb4f1326f1`;
commit: `09dbe1eec31ed1b3cd05366748865f11ba427d32`. The new
[source inventory](../benchmarks/reference-0.6.1/upstream/provenance.json) records
archive URL/hash, file hashes, sizes and licensing. Its independently pinned
inventory SHA-256 is `07a158d984812f6122ab523e037a9f015e7fa9e4d09b8efc5f2e142dbecbe040`.

| Check | Observed outcome |
| --- | --- |
| Old/new reference differential | 2,286 case observations, both strip modes: 4,572 exact split comparisons and 2,286 exact canonical-token observations; zero old/new differences |
| Accelerated migration comparison | 4,568 native + 4 intended fallback split routes, exact public results and diagnostic agreement; 2,284 native exact-token comparisons, 2 fallback token exclusions; zero mismatches |
| Frozen release strict acceptance | 12/12 exact token streams and split outputs, 12 native / 0 fallback routes |
| Bounded verification | 226 IDs / 452 split calls: 448 native, 4 fallback; 221 exact-token passes and 2 fallback token exclusions across 223 distinct inputs |
| Extended verification | 2,048 generated token checks, 4,096 native split calls, 256 native concurrent calls under stable configuration, 4 fallback compatibility checks; zero differences |
| Old-reference public contract suite | `tests/test_split.py` under isolated 0.6.0: 125 passed; input/error/options/customization/restoration coverage |
| Rebuilt local gate | Ruff, rustfmt, Clippy, nextest (0 Rust tests), generated-table check, rebuilt full pytest and strict acceptance pass; 630 pytest tests pass, including the baseline-serialization regression |
| Isolated-process resources | 320 process records; all 160 paired outputs/routes and 32 canonical-token comparisons pass |
| Upstream 5,000-tuple shape | 10 process records; all 5 paired outputs/routes and 1 canonical-token comparison pass |
| Clean release-wheel install | Outside-checkout CPython 3.12/Linux smoke passes native import, exact public outputs/tokens, actual native route, stream/customization fallback and default restoration |
| Historical report reproduction | Issue-20 summary and stats exactly match retained artifacts in explicit 0.6.0 mode |
| Historical freeze replay | All 12 outputs replay under isolated 0.6.0 with the exact original manifest and output hashes |

The migration case total is 12 frozen batches + 226 bounded IDs + 2,048 extended
generated IDs. The bounded sample overlaps the extended generated sample; these
are case observations, not 2,286 unique SQL inputs. Migration old/new token
comparisons include fallback strings; native token comparisons explicitly exclude
the stream and lone-surrogate cases. Fallback output equality is not native
equivalence. All existing malformed-input, Unicode and customization assertions
remain in the full test suite.

The retained diagnostic `baseline-release.json` reports 452/452 split matches,
450 native / 2 fallback routes, 450 exact token comparisons and 2 unavailable
tokenizations. That older diagnostic passes each case's **SQL text** to the
scanner, so it treats the stream fixture as text. Use the bounded verification
and migration comparison counts above for input-mode-aware routing evidence;
they require stream fallback and report 448 native / 4 fallback bounded calls.
The baseline's successful exit and text-only counts cannot substitute for those
checks or strict native acceptance.

Raw results live in [`benchmarks/issue-29/`](../benchmarks/issue-29/).
`reference-0.6.0.jsonl.gz` retains complete old split/token observations, not merely
hashes. `migration-final.json` adds direct public-call checks to the initial
`migration.json` diagnostic and records exact routes and denominators. Every
observed difference would fail the comparison and retain exact input, both option
modes, old/new results, accelerated outcomes and route. No mismatch witnesses or
behavioral scope changes were required by the observed run.

### Review follow-up — snapshot provenance and shared generation profile

Migration comparison now validates the old snapshot header before consuming any
observations: its reference version and commit must match the pinned 0.6.0
inventory, its source-file hash mapping must match exactly (including the complete
file set), and Python provenance must be present. Missing metadata, contradictory
commits, wrong hashes, omitted sources or extra sources fail before producing a
report. The expected source hashes come from the independently integrity-checked
historical inventory, not the installed 0.6.1 package or the snapshot itself.

The migration and extended-verification harnesses now import their unchanged
eight seeds and 256-cases-per-seed settings from `benchmarks/verification.py`.
This removes the duplicated profile while preserving the retained workload.
Historical snapshots and reports remain unchanged; fresh validation replays the
retained snapshot through the strengthened comparator.

Follow-up checks passed on the local development build:

- `python3 scripts/dev.py native-test tests/test_reference_migration.py
  tests/test_acceptance.py::test_timing_report_rejects_partial_and_unvalidated_suites
  -q`: 14 passed, including ten provenance-rejection cases.
- `python3 scripts/dev.py check`: all quality/generated-table checks passed,
  640 pytest tests passed, and strict acceptance matched all 12 batches natively.
- `uv run --locked --no-sync python -m benchmarks.extended_verification`: 2,048
  token checks, 4,096 native split calls, 256 native concurrent calls and four
  fallback compatibility calls passed with the shared, unchanged profile.
- `FAST_SQLPARSE_BUILD_PROFILE=dev uv run --locked --no-sync python -m
  benchmarks.reference_migration compare --snapshot
  benchmarks/issue-29/reference-0.6.0.jsonl.gz --output
  /path/to/work/issue29-review-fixes-migration.json`: the retained snapshot passed
  provenance validation and all 2,286 observations / 4,572 split comparisons;
  zero old/new, public-output or native-token differences. The fresh temporary
  report identifies the development profile and dirty worktree explicitly.

### Resources and limitations

The eight-family scaling sample uses sizes 1,000/2,000/4,000/8,000 with five fresh
processes per backend/case. Largest adjacent-size median-time ratios are
1.032–1.722 native and 1.069–2.171 reference. No crash, timeout, output mismatch or
unexplained severe scaling regression was observed in this sample. Native lifetime
peak RSS spans 39.76–40.31 MiB; reference spans 22.74–30.43 MiB. These are process
high-water marks including interpreter/import baselines, native allocations and
the second routing-diagnostic call, not per-call allocation attribution.

Resource runs overlapped other verification tasks; timings are local diagnostics,
not controlled end-to-end performance evidence. No release extension was rebuilt
during the retained resource runs. The 5,000-tuple shape checks splitting, not
upstream's grouping-only limits. Reproduce the table with
`uv run --locked --no-sync python benchmarks/issue-29/summarize_resources.py`.

Only local Linux x86-64 / CPython 3.12.14 was revalidated here. The configured full
platform matrix is not passing 0.6.1 evidence. Fresh complete 0.6.1 timings,
platform results and final milestone assessment remain #21; no ≥3× performance
claim is made by this checkpoint.

## Reproduction

Prepare and verify (helpers do not sync):

```bash
uv sync --locked --no-install-project
python3 scripts/dev.py native-test tests/test_acceptance.py tests/test_split.py -q
python3 scripts/dev.py check
```

Old-reference public contract check and complete snapshot (use a fresh destination
for reproduction; the retained snapshot already exists):

```bash
PYTHONPATH="$PWD/python:$PWD" uv run --isolated --no-project --with sqlparse==0.6.0 --with pytest pytest tests/test_split.py -q
uv run --isolated --no-project --with sqlparse==0.6.0 python -m benchmarks.reference_migration snapshot --snapshot /tmp/issue29-reference-replay.jsonl.gz
uv run --isolated --no-project --with sqlparse==0.6.0 python -m benchmarks.acceptance freeze --destination /tmp/issue29-freeze-replay
```

The executed freeze replay used `/path/to/work/issue29-freeze-replay`; its
manifest SHA-256 is the unchanged
`5dd825d544407a32d242381162471530cdadc236ee1b378bc997b409bee5534a`.
`load_manifest()` and `load_case()` verified all replayed artifact hashes.

Release validation and resources (choose new output paths):

```bash
uv run --locked --no-sync maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.reference_migration compare --snapshot benchmarks/issue-29/reference-0.6.0.jsonl.gz --output /tmp/issue29-migration-replay.json
uv run --locked --no-sync python -m benchmarks.acceptance check
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.acceptance strict --output /tmp/issue29-strict-replay.json
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.acceptance baseline --output /tmp/issue29-baseline-replay.json
uv run --locked --no-sync python -m benchmarks.verify
uv run --locked --no-sync python -m benchmarks.extended_verification
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.scaling_memory --backend both --repeat 5 --timeout 30 --quiet --output /tmp/issue29-resources-replay.json
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.scaling_memory --family upstream-tuples --sizes 5000 --backend both --repeat 5 --timeout 30 --quiet --output /tmp/issue29-upstream-replay.json
uv run --locked --no-sync python benchmarks/issue-20/summarize.py
```

The retained resource command lines name their actual checked-out output paths.
The release strict report predates the diagnostic serialization fix; the final
local gate repeats strict acceptance with the rebuilt development extension.
An initial full-gate attempt stopped at nextest's empty-suite exit, and a later
terminal timeout interrupted strict acceptance after pytest had passed. The gate
was then rerun with a sufficient terminal limit and passed completely.

The wheel was built with `uv run --locked --no-sync maturin build --locked
--release --out /path/to/work/issue29-wheel`, installed together with
`sqlparse==0.6.1` using `uv pip install --python
/path/to/work/issue29-wheel-venv/bin/python`, and smoke-tested from
`/path/to/work`. Both loaded wrapper and extension resolved inside that clean
environment. The smoke assertions match `.github/workflows/ci.yml`'s installed
wheel checks and additionally require the wrapper to reside under the clean venv.

## Maintenance readiness

[MAINTENANCE.md](../MAINTENANCE.md) owns the best-effort split-only scope,
supported native/fallback defect ownership, public issue route, reproducible
regressions, platform distinctions and exclusions. [CHANGELOG.md](../CHANGELOG.md)
records the unreleased migration. By explicit maintainer decision on 2026-11-04,
[SECURITY.md](../SECURITY.md) now defines a local-file reporting workflow instead
of an email contact. The local report is `reports/security/issue-29.md`, excluded
from Git. It records the verification scope, observed results and limits, and
follow-up fields for confirmed findings. No email setup or report transmission is
required. This supersedes the earlier pending-contact decision; it does not claim
an external private submission service or a comprehensive security audit.
