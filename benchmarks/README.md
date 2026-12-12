# Benchmarks

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

## Choose a workflow

Read the selected sections and the assigned acceptance contract. Commands below
run from the repository root after [environment setup](../README.md#development).
Historical examples retain their original protocol and source; an example does
not extend an investigation's authorization or stopping boundary.

| Goal | Sections |
| --- | --- |
| Token/split integrity, diagnostic gaps or strict native acceptance | [Frozen collection and check/baseline/strict semantics](#frozen-acceptance-collection-v1) |
| Bounded/extended differential checks or mismatch witnesses | [Verification tiers](#issue-16-verification-tiers) |
| Parsing/formatting outputs, trees and actual routes | [M3 complete-operation checks](#milestone-3-d-shared-complete-operation-acceptance) |
| Installed Linux parsing acceptance | [M3 installed driver](#milestone-3-installed-parsing-acceptance) |
| Installed Linux formatter compatibility | [Formatter matrix and activation probes](#installed-linux-formatter-compatibility) |
| Retain pytest or full split timing evidence | [Capture and verify](#capture-acceptance-evidence), [storage rules](#raw-evidence-storage) |
| Measure a split optimization | [Before/after protocol](#plan-a-beforeafter-timing-decision), [frozen timing and aggregation](#frozen-acceptance-collection-v1) |
| Measure an M3 candidate | [Controlled timing](#controlled-m3-timing-and-the-14-pass-grouping-kernel), [M3 investment gate](../docs/milestone-3-rust-migration.md#performance-and-memory-investment-gate), applicable later amendments |
| Capture a compact public release-wheel benchmark | [Installed-wheel release benchmark](#installed-wheel-release-benchmark) |
| Isolated split RSS or adversarial scaling | [Scaling and memory](#adversarial-scaling-and-isolated-memory) |
| Diagnose dispatch or native leaf costs | [Dispatch profile](#dispatch-cost-profile), [native sampling](#native-leaf-sampling) |
| Diagnose M3 kernel control drift | [Issue #130 batch-level diagnosis](#issue-130-batch-level-control-drift-diagnosis) |
| Retrieve archived raw evidence | [Explicit fetch/verify and publication](#raw-evidence-storage) |

Operation-specific historical procedures: [A token delivery](#milestone-3-a-token-delivery-investigation),
[B formatting](#milestone-3-b-formatting-candidate), [C grouping](#milestone-3-c-native-grouping-candidate),
[M2 formatting feasibility](#milestone-2-formatting-feasibility).
For recorded results, use [benchmark reading paths](../BENCHMARKS.md#reading-paths).

## Installed Linux formatter compatibility

For installed formatter behavior and activation (not performance), use
[`m3_format_installed_acceptance.py`](m3_format_installed_acceptance.py) for the
Linux x86-64 / CPython 3.10–3.14 matrix, then
[`scripts/probe_native_formatting.py`](../scripts/probe_native_formatting.py)
for audited wheel-byte, public/CLI, no-upstream and coexistence checks. The final
matrix and probe receipts are summarized in the
[final-source formatter outcome](../docs/milestone-3-rust-migration.md#final-source-formatter-outcome--2026-11-25).
These establish installed compatibility and actual native activation for the
frozen formatter boundary; use the artifact-bound workflow below for authorized
performance acceptance. Native route/coverage is distinct from compatibility,
and neither compatibility nor native activation alone establishes performance GO.

## Raw evidence storage

Keep tools, required fixtures, frozen corpora and upstream adoption/provenance
inputs in this repository. New M3 and `evidence_capture` invocations default to
fresh timestamped paths under ignored `reports/evidence/` when `--output` or
`--output-dir` is omitted. Explicit destinations remain supported; existing
reports are never overwritten. Verification still requires an explicit capture
directory. Prepare the locked environment before invoking the tools.

PR #107's four added evidence bundles (1,308 files, 28,391,573 bytes) are retained
unchanged in a private archive. The single
[source-side index (restricted)](../docs/evidence-access.md#historical-source-reports) pins its full commit SHA, manifest
checksum, exported-source identity and outcomes. Detailed inventories, original
logs, failed/superseded attempts, source snapshots and license notices live in the
archive. Evidence already on `master` is retained here for a separate migration.

**Historical archive-backed outcomes cannot be independently verified by public
readers.** Links to [restricted evidence](../docs/evidence-access.md) identify the
bundle scope, not publicly downloadable captures. The commands below require
maintainer archive access; normal CI and tests do not require that access.

Fetch explicitly with authenticated GitHub CLI access and an operator-supplied
private index. Set `PRIVATE_EVIDENCE_INDEX` to its local absolute filename; the
locator index is not distributed in this projection:

```bash
.venv/bin/python -m benchmarks.evidence_archive fetch pr-107 --index "$PRIVATE_EVIDENCE_INDEX"
.venv/bin/python -m benchmarks.evidence_archive verify pr-107 --index "$PRIVATE_EVIDENCE_INDEX"
```

`fetch` requires a fresh destination and publishes it only after the manifest and
every file hash verify. `verify` is offline and rejects missing, extra or changed
files. Both commands accept `--directory`; the default is
`reports/evidence/pr-107/`. Normal tests and CI neither fetch nor require the
archive. Retrieved bundles preserve their original `benchmarks/...` paths under
that directory. For example, the controlled decision inputs are at
`reports/evidence/pr-107/benchmarks/m3-controlled-20261118/kernel-run{1,2}/`.
The current v4 decision reader intentionally rejects those historical v2 reports;
successful archive verification does not establish protocol or performance GO.
Historical `retain.py` scripts document the original capture procedure and are
not commands for refreshing or retrieving evidence.

Issue #112's protocol-v4 window is published under the `issue-112` index entry.
Its new bundle contains 440 sealed files plus its original manifest (441 files,
7,347,596 bytes). The pinned repository manifest also covers the earlier archive;
fetch and offline verification check all 1,756 inventoried files. Retrieve it with:

```bash
.venv/bin/python -m benchmarks.evidence_archive fetch issue-112 --index "$PRIVATE_EVIDENCE_INDEX"
.venv/bin/python -m benchmarks.evidence_archive verify issue-112 --index "$PRIVATE_EVIDENCE_INDEX"
```

The bundle is at
`reports/evidence/issue-112/benchmarks/issue-112-acceptance-20261123/`, including
`outcome.json`, `frozen-procedure.json`, both pilots, the formatter's two runs,
meaningful RSS and every failed setup/activation attempt. The
[recorded decisions](../docs/milestone-3-rust-migration.md#issue-112-bounded-protocol-v4-window--2026-11-22)
remain inconclusive for both candidates. Publication and hash-valid retrieval do
not establish performance GO or installed-artifact acceptance.

Issue #113's shared token-pipeline investigation is published under the `issue-113`
index entry. All **298 original files / 8,180,443 bytes** remain byte-identical;
the bundle adds attribution, publication metadata and a bundle manifest (**302
files / 8,308,956 bytes**). The repository manifest covers **2,059 inventoried
files**, including the earlier archives; its own manifest is verified separately.
Fresh remote retrieval and offline checksum verification passed on 2026-11-25:

```bash
.venv/bin/python -m benchmarks.evidence_archive fetch issue-113 --index "$PRIVATE_EVIDENCE_INDEX"
.venv/bin/python -m benchmarks.evidence_archive verify issue-113 --index "$PRIVATE_EVIDENCE_INDEX"
```

The original paths are retained under
`reports/evidence/issue-113/benchmarks/issue-113-20261125/reports/evidence/`.
The [archived outcome (restricted)](../docs/evidence-access.md#issue-113)
indexes profiles, both timing/source-snapshot captures, the decision, isolated RSS
workers and failed-attempt summaries. The separate
[review-fix receipt (restricted)](../docs/evidence-access.md#issue-113)
records corrected-build local checks. Historical pending-publication wording is
unchanged. The investigation remains inconclusive; archiving does not establish
fresh corrected-build timing/RSS, installed-artifact acceptance or a production GO.

Issue #115's guarded formatter rollout is published under the `issue-115` entry.
The bundle retains **1,582 original files / 367,621,372 uncompressed bytes** from
all eight diagnostic, investment, installed and final-release evidence directories,
including every failed attempt. Its **1,613 stored files / 92,617,613 bytes** also
include notices, publication metadata and a reviewed pre-publication source export.
The complete repository manifest verifies **3,673 files**, with earlier bundles
preserved. Fresh remote retrieval, offline checksums and original-byte verification
passed on 2026-11-25:

```bash
.venv/bin/python -m benchmarks.evidence_archive fetch issue-115 --index "$PRIVATE_EVIDENCE_INDEX"
.venv/bin/python -m benchmarks.evidence_archive verify issue-115 --index "$PRIVATE_EVIDENCE_INDEX"
.venv/bin/python reports/evidence/issue-115/benchmarks/issue-115-20261125/restore.py
```

The [published bundle (restricted)](../docs/evidence-access.md#issue-115)
stores observer logs over 50 MiB with deterministic gzip to satisfy GitHub's
per-file limit. `publication.json` records original and stored paths/checksums;
`restore.py` verifies decoded bytes, or restores all original paths to a fresh
`--destination` (Python 3.11+). No captured content is filtered. Original scripts
retain historical absolute-path assumptions and are not timing-rerun instructions.
Per-run snapshots/runtime hashes identify the measured dirty source; the later
implementation/publication commit IDs are not substituted for it. The
[final-source outcome](../docs/milestone-3-rust-migration.md#final-source-formatter-outcome--2026-11-25)
establishes narrow local acceptance; historical #112 and wider M3 gaps are unchanged.

For future publication, preserve all attempts at fresh archive paths and retain
applicable notices. Generate a schema-1 manifest listing each file's `path` and
`sha256` (excluding the manifest itself). Commit/publish the evidence, verify its
retrieval, then update the compact index with the full commit and manifest hash
before source summaries cite it. Keep new raw output out of source PRs. Preserve
per-run measured-source fingerprints; an exported tree revision is not evidence
that every archived run measured that revision. Existing human-readable outcomes
stay in `BENCHMARKS.md`, `COMPATIBILITY.md` and the milestone plan.

Use `evidence_publish` to preflight, package and verify a retained source directory
before staging it in the archive repository. It refuses non-fresh archive/output
paths, rejects symlinks and unsafe relative paths, inventories every file (including
empty files), and losslessly gzip-encodes any file above the chosen per-file limit.
Bundle-specific publication and bundle manifests are named by `--archive-id`;
the repository manifest covers every prior and new file. All stored files and
generated manifests are checked against the selected size limit. Restoration
validates the pinned repository inventory, bundle manifest and every decoded
original before writing to a fresh output directory.

```bash
.venv/bin/python -m benchmarks.evidence_publish plan \
  --source /path/to/retained-captures --max-file-bytes 100000000
.venv/bin/python -m benchmarks.evidence_publish prepare \
  --source /path/to/retained-captures \
  --archive /path/to/fresh-evidence-repository \
  --output /path/to/fresh-restoration-check --archive-id issue-121 \
  --prior-archive /path/to/fetched-prior-repository \
  --prior-index "$PRIVATE_EVIDENCE_INDEX" --prior-id issue-115
.venv/bin/python -m benchmarks.evidence_publish verify \
  --source /path/to/retained-captures \
  --archive /path/to/prepared-bundle \
  --output /path/to/fresh-restoration-check-2 --archive-id issue-121 \
  --manifest-sha256 <repository-manifest-sha256>
.venv/bin/python -m benchmarks.evidence_publish index-candidate \
  --archive /path/to/prepared-repository --archive-id issue-121 \
  --repository "$PRIVATE_EVIDENCE_REPOSITORY" \
  --source-revision <measured-source-revision> \
  --bundle-manifest-sha256 <bundle-manifest-sha256> \
  --output /path/to/fresh-index-candidate.json
```

To extend an existing evidence repository, first fetch and verify its indexed
archive, then pass the fetched directory, source index and prior archive ID to
`prepare` using a new archive ID. The workflow verifies the existing pin and copies
all prior bytes unchanged before adding the new bundle. Its candidate repository
manifest covers old and new files; the candidate source-index entry pins that
manifest checksum and keeps the eventual archive commit unset until an authorized
push has completed.

`PRIVATE_EVIDENCE_REPOSITORY` above is the authorized maintainer's private
`owner/repository` locator. Supply it outside public documentation; the example
does not authorize an archive push or publication.

The `restore-existing` mode also exercises the new restoration checks against a
retained bundle using the existing authenticated archive fetch interface. For the
published #115 evidence, fetch it first as described above, then run:

```bash
.venv/bin/python -m benchmarks.evidence_publish restore-existing \
  --index "$PRIVATE_EVIDENCE_INDEX" --archive-id issue-115 \
  --bundle-path benchmarks/issue-115-20261125 \
  --directory reports/evidence/issue-115 \
  --output /path/to/fresh-issue-115-restoration
```

This integration was exercised locally on 2026-11-30: the new restoration helper
verified the pinned #115 repository and restored all **1,582 original files /
367,621,372 bytes**. A second prepare/verify exercise seeded a fresh staging tree
from that verified archive and added 96 local test files. All **3,674 prior files**,
including the repository manifest, remained byte-identical. No measurements were
rerun and the published archive or source index was not changed.

After review, maintainers copy the prepared files into the private evidence
repository, run its existing secret scanner over stored content (including gzip
payloads), and publish only through an explicitly authorized repository push.
The scoped source-hash audit helper does not replace the scanner; it classifies
only a caller-declared report path, finding field, rule (`generic-api-key`) and
exact digest, after finding that digest among the selected actual source-file
bytes. All other findings remain unclassified failures. Supply explicit
positive/negative scanner controls before using an exception:

```bash
.venv/bin/python -m benchmarks.evidence_scan_audit \
  --archive /path/to/scanned-checkout \
  --report /path/to/scanner-report.json \
  --source /path/to/measured-source/python \
  --source /path/to/measured-source/benchmarks \
  --source /path/to/measured-source/tests \
  --report-path path/to/source-index.json --field source-file \
  --digest <exact-source-file-sha256> \
  --output /path/to/fresh-audit.json
```

Changed values, unrelated fields/paths and other scanner rules fail classification.
After the push, update
`evidence-index.json` with the immutable full commit and manifest checksum, then
use `evidence_archive fetch` and `verify` against the new index entry in fresh
directories. Only after remote retrieval and original-byte restoration pass should
source-side evidence references change. If this environment cannot push, the
generated archive, manifests and verification output are the maintainer-run handoff;
no publication authorization or measured-source identity is inferred from them.

For PR #107, a cleanup commit followed by squash merge keeps the intermediate
artifact additions out of `master` ancestry; the existing PR branch still retains
them. No history rewrite is part of this migration.

## Installed-wheel release benchmark

`release_benchmark` creates the compact, sanitized JSON report attached to each
stable release. It requires Linux x86-64 / CPython 3.12, an installed candidate
wheel, and `sqlparse==0.6.1`. The wheel's SHA-256 and every installed Python/native
file are checked before measurement. Public input text, raw nanosecond samples,
machine/runtime details, exact-output digests and observed candidate routes are
retained. The report contains no checkout, interpreter or home-directory paths.

Create a clean environment and install the exact wheel to be released. Run from the
repository root so the benchmark harness and pinned reference sources are available:

```bash
BENCH_ENV=/tmp/fast-sqlparse-release-benchmark
WHEEL=/path/to/fast_sqlparse-0.2.0-cp312-cp312-manylinux_2_28_x86_64.whl
uv venv --python 3.12 "$BENCH_ENV"
uv pip install --python "$BENCH_ENV/bin/python" "$WHEEL" 'sqlparse==0.6.1'
FAST_SQLPARSE_BUILD_PROFILE=release \
  "$BENCH_ENV/bin/python" -m benchmarks.release_benchmark --wheel "$WHEEL"
```

The command selects a fresh ignored report path under `reports/evidence/`; an
explicit `--output` path must also be fresh. It records separate rows for short
split, 100-line batch split, time to the first `parsestream()` statement, fully
consumed `parsestream()`, and complete `parse()`. It checks native routing and exact
reference output before timing. These release measurements describe the final
wheel; they are not a comparison against an earlier source version or a performance
GO decision for a new optimization. The surrogate-scan attempt was inconclusive and
is not part of the release path; see the [source-bound result](../BENCHMARKS.md#local-cpython-312-candidate-benchmark-and-scan-experiment--2026-12-11).

After reviewing the report and confirming its wheel SHA-256 matches the release
inventory, attach the JSON to the GitHub release with the release operator's
authorized publication workflow. The benchmark command itself never uploads or
publishes artifacts. Do not attach a source-tree or prerelease-candidate report as
evidence for a different wheel.

## Controlled M3 timing and the 14-pass grouping kernel

The [2026-11-18 extension](../docs/milestone-3-rust-migration.md#stable-timing-and-grouping-kernel-extension--2026-11-18)
defines the investigation cap, frozen inputs, v2 calibration repair and stopping
rules. The reusable harness measures complete public calls with GC enabled and
records seven batched, per-call-normalized values, raw iteration counts, GC
collections, CPU/wall observations, actual routes and exact measured-source copies.
Protocol v4 derives local fingerprints, required snapshots and decision checks from
[`m3-controlled-timing-dependencies.json`](m3-controlled-timing-dependencies.json).
It covers native and owned Python sources, build/dependency inputs, both workload
definitions and SQL source files, the structural comparator, and capture helpers.
The pinned sqlparse package, Python runtime, rustc, maturin and built extension are
recorded as external identities without using absolute paths as portable IDs. Keep
every report path fresh and serialize timing work. Examples for a newly
authorized window (not an instruction to exceed the recorded stopping boundary):

```bash
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release taskset -c 2 .venv/bin/python -m benchmarks.m3_controlled_timing \
  --candidate kernel --run-id kernel-new-1 --order forward --output-dir /path/to/work/kernel-new-1
FAST_SQLPARSE_BUILD_PROFILE=release taskset -c 2 .venv/bin/python -m benchmarks.m3_controlled_timing \
  --candidate kernel --run-id kernel-new-2 --order reverse --output-dir /path/to/work/kernel-new-2
.venv/bin/python -m benchmarks.m3_controlled_timing --candidate kernel \
  --decide /path/to/work/kernel-new-1 /path/to/work/kernel-new-2 --output /path/to/work/kernel-new-decision.json
```

Use `--candidate format` for the formatting slice. `kernel` controls both retain
A's cursor and differ only in grouping; `cursor` instead compares cursor-enabled
and forced-owned parsing. Decision validation requires every frozen case, complete
manifest coverage, exact repo-local snapshot bytes, native processing in both
success families, enabled GC, stable controls, minimum batch duration and the
declared CPU/wall quality floor. Protocol v4 retains v3's identical per-case
reference-output signatures across both runs and verifies the comparator together
with every newly declared local dependency. Its inventory and manifest bytes are
captured and checked before the decision. Historical v1/v2/v3 captures remain
unchanged and cannot receive fresh acceptance from the v4 reader. Timing GO alone
cannot establish memory, installed-artifact or milestone acceptance.

## Issue #130 batch-level control-drift diagnosis

`m3_control_drift` is a separate, fixed diagnostic—not a candidate or acceptance
runner. It uses only `real_casewhen_procedure_4` and `nested_12`: two rounds of
two fresh owned workers per case in each of two phases (16 workers total), with
the 14-pass candidate disabled. The diagnostic phase adds per-batch GC pause callbacks and
per-batch Linux `perf_event_open` counters; both phases retain the existing
seven-batch complete-call samples, exact reference signatures, actual routes,
extension/source fingerprints and per-batch sibling/frequency/throttle observations.
Counter samples include raw counts and time-enabled/time-running scaling. Missing
required counter support is a preflight blocker, not permission to substitute
other events.

Use the integrated one-shot supervisor. It temporarily removes CPUs 2 and 10 from
`user.slice`, `system.slice` and `init.scope`, preserving each unit's other
effective CPU restrictions. A root coordinator runs on CPU 0; a separate worker
service runs under the invoking user, pinned to CPU 2, with `CAP_PERFMON` scoped
to that service only. Both its normal cleanup and `ExecStopPost` restore the saved
`AllowedCPUs` values and verify their effective masks. It does not change global
perf permissions, the governor or system tuning. It refuses unexpected populated
top-level cgroups or changed topology before reservation. The 30-minute measurement
budget and 120-second per-worker timeout are enforced. An aborted worker is
retained and the run stops—there are no replacement workers. If an uninstrumented
baseline pair exceeds the existing reciprocal-1.10 control bounds, the harness
allows at most one mixed Python/native `perf record` call-graph sample for that
workload, within the same overall time budget.

```bash
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/maturin develop --locked --release
.venv/bin/python -m benchmarks.m3_control_drift supervise \
  --output-dir reports/evidence/issue-130-control-drift-supervised-new
# Then independently replay the completed capture:
.venv/bin/python -m benchmarks.m3_control_drift analyze \
  --directory reports/evidence/issue-130-control-drift-supervised-new/capture \
  --output reports/evidence/issue-130-control-drift-supervised-new/analysis-replay.json
```

`supervise` prompts for sudo through `systemd-run`; run it as the normal user,
not with `sudo` in front. The output directory must be new and is ignored by Git.
It retains launch/output receipts and requires both restoration receipts to verify
before returning success. `analyze` reads the
retained worker stdout/stderr only and recomputes pair stability; it launches no
workers. A stable baseline means the historical drift was not reproduced in this
bounded sample. An unstable baseline that stabilizes under instrumentation is
cause-narrowed, not proof of a cause; other patterns remain inconclusive. None of
these outcomes changes #112 or satisfies #114. Review provenance and manual
isolation/restoration receipts before recording a measurement conclusion.

For the kernel's existing isolated RSS/check commands, use
`benchmarks.m3_c_grouping --candidate-interface kernel` with its documented modes.
The [verified outcome (restricted)](../docs/evidence-access.md#pr-107) retains v1/v2 attempts,
per-node default/candidate-enabled installed matrices, activation receipts, final
source snapshots and the archival procedure (`retain.py`). The kernel is disabled
because one short worker misses the quality floor; formatting controls still drift.
Measured and final-corrected source identities are deliberately distinguished.

## Milestone 3 installed parsing acceptance

For the final #114 grouping rollout, the
[mutable-marker final outcome](../docs/milestone-3-rust-migration.md#mutable-marker-final-outcome--2026-12-05)
records current default-activation, artifact-byte and timing/RSS evidence. The driver
below now includes kernel predicate/generated/direct/extension and default-rollout
tests. `--kernel-candidate` explicitly enables the cluster in probe/pytest processes
for pre-rollout preparation while leaving package bytes unchanged; omit it for
final automatic-activation evidence. Token-delivery route summaries do not prove
grouping: the separate per-operation binding receipts do.

Reuse the existing per-node capture, wheel-byte verification, no-upstream and
coexistence probes through one driver. It builds five release wheels and creates
separate clean environments for Linux CPython 3.10–3.14, runs all 540 adapted cases
plus the selected direct/cursor tests, and requires strict split acceptance on
each interpreter. Both directories must be new; the work directory's parent must
exist. Evidence parents are created as needed. Wheels/environments stay in the
work directory; commands, logs, hashes and
pytest phase events stay in the evidence directory, including failed attempts.

```bash
.venv/bin/python -m benchmarks.m3_installed_acceptance \
  --output-dir /path/to/work/m3-installed-evidence-new \
  --work-dir /path/to/work/m3-installed-artifacts-new
```

The [retained final matrix (restricted)](../docs/evidence-access.md#pr-107) contains
703 passes / 2 xfails / 1 xpass on each interpreter. This is installed correctness,
not a timing or fully native processing claim. The shared
[follow-through index (restricted)](../docs/evidence-access.md#pr-107) retains subsequent
timing/profile decisions and a post-decision source snapshot; per-run hashes
remain authoritative. The archived `m3-followthrough-20261117/retain.py` records
the original byte-for-byte retention procedure and refuses an existing raw directory.

## Issue #113 shared token pipeline

The [bounded investigation](../docs/milestone-3-rust-migration.md#issue-113-outcome--2026-11-25-utc)
is **inconclusive and stopped**; these are reproduction commands for a newly
authorized window, not favorable-repeat authorization. Both private switches are
disabled by default. `m3_token_pipeline` reuses shared workloads, recursive
comparators and existing provenance helpers. Its complete API profiles distinguish
owned/cursor/statement-batch parsing and owned/cursor public token iteration;
cProfile cannot separate native scanning from binding materialization.

```bash
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_token_pipeline --mode profile
FAST_SQLPARSE_BUILD_PROFILE=release taskset -c 2 .venv/bin/python -m benchmarks.m3_controlled_timing \
  --candidate pipeline --run-id issue-113-1 --order forward
FAST_SQLPARSE_BUILD_PROFILE=release taskset -c 2 .venv/bin/python -m benchmarks.m3_controlled_timing \
  --candidate pipeline --run-id issue-113-2 --order reverse
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_controlled_timing \
  --candidate pipeline --decide <first-capture-directory> <second-capture-directory>
FAST_SQLPARSE_BUILD_PROFILE=release taskset -c 2 .venv/bin/python -m benchmarks.m3_token_pipeline --mode memory
```

Omitted output arguments select fresh timestamped ignored paths. Decisions verify
identical dependency/source snapshots, reference signatures and release identity;
pipeline routes require actual native segmentation, not scanning alone. Controls
force owned parsing, with all grouping candidates disabled. Preserve every case,
independent control, GC/host observation and attempt. Serialize timings and keep
builds/tests out of the window. Memory uses five fresh workers per backend on both
shared large inputs, records each worker command/stdout/stderr, checks raised peaks
and compares recursive result digests with a separate pinned-reference worker.
No installed-artifact or public-token speedup is implied by a passing helper.

For corrected-build compatibility, rebuild first, then run:

```bash
.venv/bin/python scripts/dev.py native-test tests/test_m3_token_pipeline.py tests/test_m3a_token_delivery.py tests/test_tokenizer.py tests/test_split.py -q
.venv/bin/python -c 'import fast_sqlparse as f; import pytest; f._NATIVE_SEGMENTATION_ENABLED=True; raise SystemExit(pytest.main(["benchmarks/successor-reference-0.6.1/adapted", "tests/test_m3_token_pipeline.py", "-q"]))'
.venv/bin/python -c 'import fast_sqlparse as f; import pytest; f._NATIVE_SEGMENTATION_ENABLED=True; f.lexer._NATIVE_TOKENIZE_ENABLED=True; raise SystemExit(pytest.main(["benchmarks/successor-reference-0.6.1/adapted", "-q"]))'
.venv/bin/python scripts/dev.py check
```

Runtime review repairs invalidate inheritance of the original timing/RSS evidence;
preserve those captures and write corrected-build check receipts to new paths.

## Milestone 3-A token-delivery investigation

`m3_a_token_delivery` reuses all five complete-parse inputs from issue #77 and
adds one large multi-statement isolated-memory probe. It validates owned and
candidate recursive trees against sqlparse 0.6.1, records per-stage routes, then
times complete public `parse()` calls with owned controls. Each timing case uses
three fresh workers per mode, two warmups and seven samples; three fresh processes
per mode measure memory. Reports contain exact commands, source and extension
hashes, build/environment provenance, all samples and route observations. Keep
each invocation's output path new and serialize runs on a shared host:

```bash
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_a_token_delivery \
  --run-id repro-1 --output /path/to/work/m3-a-token-delivery-repro-1.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_a_token_delivery \
  --run-id repro-2 --output /path/to/work/m3-a-token-delivery-repro-2.json
```

The checked-in release runs and their gate interpretation are summarized in
[`BENCHMARKS.md`](../BENCHMARKS.md#milestone-3-a-resumable-native-token-delivery--2026-11-17).
This is bounded local Linux/CPython evidence, not installed-artifact or full
native-parsing acceptance.

The optional [issue #77 parsing investigation](../docs/issue-77-parsing-investigation.md)
documents its owned baseline profiles, experimental native-token bridge,
three raw timing/RSS runs, lazy-state incompatibility witness and fresh-path
reproduction commands. It does not change production parsing.

For the experimental token-preserving parsing bridge, its reference-only baseline,
fresh-output commands, and limitations, see the
[issue #51 feasibility assessment](../docs/parsing-bridge-feasibility.md).

## Milestone 2 formatting feasibility

The successor-owned [S8 review follow-up](../docs/successor-s8-formatting.md#review-follow-up-process-specific-timing-and-rss)
records paired formatting timings and Linux per-exec peak RSS, including the
[raw 30-sample report (restricted)](../docs/evidence-access.md#historical-source-reports). To repeat, use
a new path: `.venv/bin/python -m benchmarks.successor_formatting_scaling --output
/path/to/work/s8-formatting-rss-new.json`. Linux `VmHWM` resets on `exec`; it
includes imports and warmup and does not isolate incremental formatting memory.

The reference-only [issue #52 experiment](../docs/issue-52-formatting-feasibility.md)
documents workloads, exact output and failure checks, measurements, limitations,
and a fresh-path reproduction command. Its raw evidence is
[`issue-52-formatting-linux.json` (restricted)](../docs/evidence-access.md#historical-source-reports).
The [single-statement follow-up (restricted)](../docs/evidence-access.md#historical-source-reports)
is separate; the first report's exact harness snapshot is retained in
[`formatting_feasibility_original.py`](formatting_feasibility_original.py).

## Milestone 3-D shared complete-operation acceptance

`m3_acceptance` reuses the frozen [M3-B workload manifest](m3-b-formatting-workloads-20261114.json)
and its provenance-checked SQL sources. It compares complete public `parse()`,
`parsestream()` and `format()` results with sqlparse 0.6.1. The parse comparison
hashes the entire recursive tree (class, token-type path, exact value, group shape
and parent links) and separately exercises retained identity, value mutation and
mutable child lists. The check set includes Unicode, multi-statement, wide, nested,
procedural, malformed SQL, customization, formatting-option combinations and
grouping resource errors.
The harness leaves adapted upstream xfail/xpass markers untouched; supported
direct grouping and extension guarantees remain covered by their existing focused
tests.

The checker reports per-stage routes from `_parse_route()` and `_format_route()`.
It checks both the owned baseline and the native/candidate paths: it explicitly
controls the now-default guarded formatting slice, while #77's eager-token bridge
is exercised as a candidate control. The lazy-configuration witness is expected to
detect the bridge mismatch; it does not change production parsing. It writes fresh
JSON and refuses to overwrite an existing report:

```bash
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_acceptance \
  --output /path/to/work/m3-d-acceptance-new.json
.venv/bin/python scripts/dev.py native-test tests/test_m3_acceptance.py -q
```

The minimal sibling interface is `compare_parse_call(package, reference,
operation, sql)` for a parse operation, plus `package._parse_route(operation)`
for stage routing. Formatting experiments should reuse
`m3_b_formatting.compare_set()` and `m3_b_formatting.route_details()`; this keeps
their cases, options, and route reports on the shared manifest.

For timing and memory, continue using the operation-specific harnesses rather than
creating another workload collection. `issue77_bridge` runs complete parse calls
in fresh workers, including token conversion, grouping and Python tree allocations;
it alternates candidate/baseline order, repeats the baseline as a control, and
retains every sample and source/build/environment fingerprint. Its candidate
remains rejected by the lazy witness; its historical small-input RSS is not
sufficient memory acceptance. For larger complete formatting calls, the
M3-B memory mode runs each backend/case in fresh processes on 1,200 long-name
statements and a 600-column long-name statement; `VmHWM` includes native
allocations and reports whether the measured call raised the process high-water
mark. The same frozen inputs are available for complete parse-call RSS checks,
with reference-tree preflight, native-inclusive `VmHWM`, five fresh workers per
backend/case and an interleaved owned control:

```bash
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_acceptance \
  --mode parse-memory --repeat 5 \
  --output /path/to/work/m3-d-parse-memory-new.json
```

This parse memory run is diagnostic for the rejected eager-token bridge; it does
not qualify that candidate for acceptance. Release builds and separate timing
invocations are required for performance claims. See the
[M3-B commands and protocol](#milestone-3-b-formatting-candidate); serialize
measurements with sibling performance work on the same host.

## Milestone 3-B formatting candidate

The frozen inputs, provenance, bundles, family aggregation, and memory protocol are
in [`m3-b-formatting-workloads-20261114.json`](m3-b-formatting-workloads-20261114.json).
`m3_b_formatting` checks owned/reference or candidate/reference outputs and actual
routes, profiles the complete owned call, captures seven complete-call samples per
case for each timing run, and records isolated Linux `VmHWM` for the large probes.
It writes a new JSON report and refuses to overwrite an existing path. Replace each
example destination with a fresh path.

Prepare the locked environment once, build the release extension, and run from the
repository root:

```bash
uv sync --locked --no-install-project
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_b_formatting --mode check --output /path/to/work/m3-b-check-new.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_b_formatting --mode profile --backend owned --output /path/to/work/m3-b-owned-profile-new.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_b_formatting --mode timing --backend owned --run-id owned-new-1 --output /path/to/work/m3-b-owned-new-1.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_b_formatting --mode timing --backend candidate --run-id candidate-new-1 --output /path/to/work/m3-b-candidate-new-1.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_b_formatting --mode timing --backend owned --run-id owned-new-2 --output /path/to/work/m3-b-owned-new-2.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_b_formatting --mode timing --backend candidate --run-id candidate-new-2 --output /path/to/work/m3-b-candidate-new-2.json
PYTHONPATH="$PWD" FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_b_formatting --mode memory --backend owned --repeat 5 --output /path/to/work/m3-b-owned-memory-new.json
PYTHONPATH="$PWD" FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_b_formatting --mode memory --backend candidate --repeat 5 --output /path/to/work/m3-b-candidate-memory-new.json
```

Serialize timing commands with sibling performance work on the same host. Memory
workers execute by file path; `PYTHONPATH="$PWD"` makes the repository's
`benchmarks` package importable in those fresh processes. The `owned` control
disables native formatting within the public dispatcher;
the `candidate` command enables it for the run. The guarded narrow slice is now
enabled by default; the [final-source outcome](../docs/milestone-3-rust-migration.md#final-source-formatter-outcome--2026-11-25)
records its bounded acceptance. Every report stores the command, route per case, exact-output
preflight, workload and source/build hashes, runtime/tool versions, and environment.
Family ratios must be recomputed from the per-case medians for each separate run;
do not omit owned-routed cases from a family summary. This harness is an experiment
tool, not the full installed-artifact or Milestone 3 acceptance gate.

For a renewed two-sequence decision, predeclare owned → candidate → owned-control,
then owned-control → candidate → owned, capturing each with the commands above.
Evaluate those six fresh reports in execution order:

```bash
.venv/bin/python -m benchmarks.m3_b_formatting --mode decision \
  --timing-reports /path/to/work/owned-1.json /path/to/work/candidate-1.json \
  /path/to/work/control-1.json /path/to/work/control-2.json \
  /path/to/work/candidate-2.json /path/to/work/owned-2.json \
  --output /path/to/work/m3-b-decision-new.json
```

The decision rejects changed workloads/provenance, invalid samples/routes and
missing native processing in either primary family. Per-case owned-control drift
outside reciprocal 1.10 bounds makes timing inconclusive. Timing GO alone does not
establish compatibility, memory or artifact acceptance.

## Artifact-bound M3-B formatter acceptance

`m3_artifact_acceptance` is the maintained Linux x86-64 coordinator for the
existing narrow formatter workflow. It reuses the installed matrix from
[`m3_format_installed_acceptance`](m3_format_installed_acceptance.py),
`m3_b_formatting`'s 39 exact-output comparisons and fresh-process RSS workers,
`m3_controlled_timing`'s protocol-v4 timing workers and decision rules, and the
existing dependency manifest. It does not build or rebind a development
extension; the prepared runtime installs the exact audited release wheel.

Prepare from a fresh evidence directory, naming the wheel and its installed-matrix
receipt. Select the matrix's matching CPython wheel; `--python` defaults to the
current interpreter. The coordinator creates a separate runtime, installs only
that wheel and `sqlparse==0.6.1`, verifies installed origins and Python/native
bytes against the wheel, audits the matrix, and runs the exact-output/route
preflight in that runtime:

```bash
OUT=reports/evidence/m3-b-artifact-acceptance-new
.venv/bin/python -m benchmarks.m3_artifact_acceptance prepare \
  --output-dir "$OUT" \
  --wheel /path/to/audited/fast_sqlparse-cp313.whl \
  --audit-matrix /path/to/installed-matrix/matrix.json \
  --python .venv/bin/python
.venv/bin/python -m benchmarks.m3_artifact_acceptance inspect --output-dir "$OUT"
.venv/bin/python -m benchmarks.m3_artifact_acceptance seal --output-dir "$OUT"
.venv/bin/python -m benchmarks.m3_artifact_acceptance inspect --output-dir "$OUT"
```

Preparation and sealing are unprivileged. `inspect` verifies the external
protocol pin before parsing its dependency inventory, then checks current
repository/input hashes, the installed runtime, wheel bytes, matrix receipts and
preflight. Any inventory, source, wheel or runtime change blocks execution. The
sealed protocol distinguishes its source commit from measured repository and
installed-artifact fingerprints; a later publication commit does not replace
those byte identities.

`execute` requires a separate explicit authorization reference. It records the
one-shot workflow launch before invoking the protocol-specific systemd service.
The service repeats readiness checks before reservation and before each stage,
reserves the prepared worker CPU and SMT sibling, keeps the supervisor on CPU 0,
and launches measured processes as the prepared normal user. It runs one pilot,
then only the declared forward and reverse timing attempts; aborted attempts are
consumed, complete forward reports proceed to the reverse order, and failures do
not trigger replacement captures. The existing gain, regression, control, route,
GC, duration, CPU/wall and RSS gates remain the decision authority.
Timed worker intervals retain SMT-sibling activity, CPU frequency and throttle
observations; the host observer also records CPU counters, process snapshots and
systemd cgroup activity.

```bash
.venv/bin/python -m benchmarks.m3_artifact_acceptance execute \
  --output-dir "$OUT" --authorization '<separate approval reference>'
```

The service restores saved CPU sets in its `finally` path and has a distinct
systemd `ExecStopPost` restoration process. If service supervision itself is
interrupted, use the state path recorded in `protocol.json` and a new receipt
destination:

```bash
.venv/bin/python -m benchmarks.m3_artifact_acceptance restore \
  --state-path /run/fast-sqlparse-m3b-<protocol-id>.json \
  --receipt "$OUT/restoration-emergency.json"
```

After execution, `analysis.json` is generated independently of capture launching.
An operator can rerun analysis into a fresh report path without consuming or
authorizing an attempt:

```bash
"$OUT/runtime/bin/python" -m benchmarks.m3_artifact_acceptance analyze \
  --output-dir "$OUT" --report "$OUT/analysis-rerun.json"
```

Partial evidence, failed restoration or host-observer errors are reported as
inconclusive. Analysis recomputes the timing decision and RSS gates from retained
worker reports and checks both cleanup receipts. It does not launch workers.

The accepted prototype behavior is maintained here rather than imported from
historical evidence scripts:

| Preserved prototype behavior | Maintained implementation |
| --- | --- |
| `final.py` and `run.sh`: operator stages and bounded workflow | `prepare`, `inspect`, `seal`, and `execute` CLI modes in `m3_artifact_acceptance` |
| `audit_installed.py` / `activate_artifact.py`: audited wheel selection and byte activation | `_validate_matrix`, direct wheel installation, and `evidence_capture.verify_installed_wheel`; no rebuild-then-rebind workaround |
| `window.py` / `session.py`: isolated worker launches, observer, timeout and cleanup | `_run_isolated_workflow`, `run_workflow`, `HostObserver`, `_run_as_normal_user`, and parameterized `restore_cpu_state` |
| `seal_protocol.py`: independent protocol pin | `seal_protocol` and `_load_pinned_protocol` |
| `analyze.py`: offline re-analysis of timing/RSS evidence | `analyze_evidence`, reusing `m3_controlled_timing.decision` and the existing M3-B workload definitions |
| `test_safety.py`: budget and cleanup negatives | `tests/test_m3_artifact_acceptance.py` and worker-specific wheel checks |

All invocations use explicit paths and subprocess arguments. Historical capture
directories and their outcomes remain unchanged. The coordinator has offline
injected lifecycle tests; these exercise safety transitions without a privileged
service or performance capture.

## Milestone 3-C native grouping candidate

The renewed cohesive planner is selected with `--candidate-interface pass-plan`
on the same check/timing/memory/decision commands below. Both its owned control and
candidate use A's native token cursor. The candidate performs native absent-trigger
planning for eligible flat statements; remaining tree mutation and all direct-pass
APIs stay Python. Structural/large statements use owned grouping. It is **no-go
and disabled**, not production native grouping coverage. Use
`--mode profile --profile-native-tokens` to profile complete parsing with A active;
the default profile preserves the original forced-owned baseline. The
[follow-through outcome](../docs/milestone-3-rust-migration.md#follow-through-outcomes-and-stopping-decision)
links both profiles, corrected preflight and all timing/RSS evidence.

The frozen [workload manifest](m3-c-grouping-workloads-20261117.json) reuses
M3-B's provenance-backed SQL cases. The [harness](m3_c_grouping.py) profiles
complete owned `parse()` calls, checks reference trees and per-pass routes,
captures separate owned/candidate timing runs, and measures fresh-process Linux
high-water RSS. Its private `group_identifier_list` candidate is disabled by
default in the package; `--backend candidate` enables it only for these
measurements. It disables M3-A's native token cursor so both M3-C controls use the
same Python scanning and statement-segmentation path. The final outcome and
tracked evidence are in
[`BENCHMARKS.md`](../BENCHMARKS.md#milestone-3-c-native-grouping-candidate--2026-11-17) and
the [combined M3 plan](../docs/milestone-3-rust-migration.md#c-investigation-outcome--2026-11-17).

Prepare the locked environment, build release, and run these commands serially
with no competing timing work on the host. Every output path must be new; the
harness opens reports exclusively. Change the `new` suffix and timing run IDs for
each repeat:

```bash
uv sync --locked --no-install-project
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_c_grouping --mode profile --output /path/to/work/m3-c-owned-profile-new.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_c_grouping --mode check --backend candidate --output /path/to/work/m3-c-candidate-check-new.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_c_grouping --mode timing --backend owned --run-id owned-new-1 --output /path/to/work/m3-c-owned-new-1.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_c_grouping --mode timing --backend candidate --run-id candidate-new-1 --output /path/to/work/m3-c-candidate-new-1.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_c_grouping --mode timing --backend candidate --run-id candidate-new-2 --output /path/to/work/m3-c-candidate-new-2.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_c_grouping --mode timing --backend owned --run-id owned-new-2 --output /path/to/work/m3-c-owned-new-2.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_c_grouping --mode memory --output /path/to/work/m3-c-memory-new.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_c_grouping --mode decision --owned-run-one /path/to/work/m3-c-owned-new-1.json --candidate-run-one /path/to/work/m3-c-candidate-new-1.json --owned-run-two /path/to/work/m3-c-owned-new-2.json --candidate-run-two /path/to/work/m3-c-candidate-new-2.json --memory-report /path/to/work/m3-c-memory-new.json --output /path/to/work/m3-c-decision-new.json
```

The `check` report compares recursive trees and parent links against sqlparse
0.6.1 and records actual native-candidate calls. Timing reports contain seven
complete-call samples per case, route counts and source/build/runtime fingerprints.
Memory workers prepare one large input, warm a short parse, record the Linux
process high-water baseline and retain the parsed result; the report marks a probe
inconclusive unless the parse raises that high-water mark. The `decision` mode
calculates both success-family ratios, regression-family ratios and the memory
gate. These local measurements do not establish installed-artifact or
interpreter-matrix acceptance.

The benchmark harness is intentionally separate from correctness tests. Prepare
the checkout once with `uv sync --locked --no-install-project` and build the
extension before running tools directly from `.venv`:

```bash
.venv/bin/python benchmarks/split.py
```

This is the preserved **historical subset harness**. It compares complete public calls on deterministic batches and checks output equality before reporting timings. It contains simple, join, comment, and Unicode templates at 1, 1,000, and 10,000 repetitions. It requires native routing except for comments, whose native timing is omitted when fallback is selected. It is not the complete milestone acceptance harness.

## Capture acceptance evidence

For a new acceptance run, select a **new** evidence directory outside the frozen
corpus and existing reports, under ignored `reports/evidence/` by default.
Publish retained captures to the evidence repository before citing them from
source summaries. Prepare the locked environment first. The capture
tool refuses an existing directory and writes provenance before running; an
interrupted run may contain partial data but has no successful result record.
Keep each interpreter's output in its own directory.

For an installed successor wheel, run from the repository root with the
matching interpreter environment and a new destination, replacing the example
paths. That environment must contain pytest and the dependencies required by the
selected suite:

```bash
PYTHONPATH="$PWD" /path/to/installed-env/bin/python -m benchmarks.evidence_capture pytest \
  --output-dir reports/evidence/new-cpython-310 --installed \
  --wheel /path/to/fast_sqlparse-cp310.whl -- \
  "$PWD/benchmarks/successor-reference-0.6.1/adapted/tests" -q
.venv/bin/python -m benchmarks.evidence_capture verify --output-dir reports/evidence/new-cpython-310
```

`--installed` checks that the package and native extension come from that
environment and that the loaded successor modules remain inside the installed
package. With `--wheel`, capture also compares the installed Python files,
`py.typed` when present and native extension against the supplied wheel, and
records its hash. `pytest-events.jsonl` is written and flushed during the run;
it contains selected/deselected node IDs, individual test phases, actual
xfail/xpass metadata and failure details. `provenance.json` records the command,
interpreter, package/extension origins and hashes, source revision and file
hashes, environment and dependency versions. A nonzero pytest result is retained
but does not pass `verify`. Omit `--installed --wheel` for a checkout-local run.

After explicitly building the release extension, capture the complete frozen
public-call timing protocol to a separate fresh directory:

```bash
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.evidence_capture timing \
  --output-dir reports/evidence/new-split-timing -- \
  --processes 30 --values 5 --warmups 2 --min-time 0.5
.venv/bin/python -m benchmarks.evidence_capture verify --output-dir reports/evidence/new-split-timing
```

The timing command delegates preflight and measurement to
`benchmarks.acceptance_timing`; `timings.json` is the raw pyperf output and
`timing-output.txt` retains warnings and progress. `aggregate.json` is written
only when the command succeeds and the existing 24-measurement provenance and
workload validation passes. `result.json` records hashes and exit status for
each capture. `verify` checks those hashes, command completion and, for timing,
recomputes the aggregate from the raw data. It does not decide that a run meets
the full successor scope, platform matrix, numerical threshold or statistical
quality; reconcile the selected node IDs with the applicable baseline and report
the timing warnings before claiming acceptance. See the retained
[S14 reconciliation](issue-75-reconciliation-20261111/README.md) and
[S15 timing evidence](issue-76-acceptance-20261111/README.md) for examples.

## Frozen acceptance collection v1

The complete six-family, 12-batch collection is now frozen in
[`acceptance-data/`](acceptance-data/README.md), with exact reference outputs,
hashes, provenance, generation rules, seeds, upstream applicability, and an initial
gap inventory. Run commands from the repository root:

```bash
uv sync --locked --no-install-project
.venv/bin/maturin develop --locked --release
.venv/bin/python -m benchmarks.acceptance check
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.acceptance baseline --output /tmp/baseline.json
.venv/bin/python -m benchmarks.minimize --baseline /tmp/baseline.json --output /tmp/token-witnesses.json
.venv/bin/python -m benchmarks.acceptance strict --output /tmp/strict.json
```

`check` executes sqlparse 0.6.1 against the unchanged, hash-pinned 0.6.0 frozen
outputs and verifies both versioned upstream source inventories. The
[migration comparison](../docs/sqlparse-0.6.1-migration.md) independently records
old/new exact token and split equivalence. `baseline` prints all mismatch/route counts and
exits successfully for diagnostic gaps; integrity/reference errors still fail.
`strict` inspects every batch and **exits 1** for any fallback, token gap, or split
mismatch. It passes only when all 12 frozen cases match exactly and route natively;
missing native extensions cannot pass. The strict command is part of
`.venv/bin/python scripts/dev.py check`.
Current baseline/strict reports use schema 2: the fallback route label is
`owned` rather than `reference`, and cross-family token comparisons use canonical
hierarchical paths and exact text. Historical schema-1 reports remain unchanged;
their `reference` route denotes the pre-S10 fallback. Strict still rejects every
non-native route. The minimizer accepts either generation of baseline report.
Migration comparison validates the old snapshot's reference version, commit and
complete source-hash mapping against the pinned historical inventory, and requires
Python provenance, before comparing observations. Both migration and extended
verification use the shared extended-generation profile in `verification.py`.
Set `FAST_SQLPARSE_BUILD_PROFILE` to the profile actually built (on PowerShell use
`$env:FAST_SQLPARSE_BUILD_PROFILE='release'`); otherwise provenance says `unknown`.

To reproduce the freeze independently, use a new, nonexistent destination:

```bash
uv run --isolated --no-project --with sqlparse==0.6.0 python -m benchmarks.acceptance freeze --destination /tmp/acceptance-v1-replay
.venv/bin/python -m benchmarks.upstream check
```

The freeze refuses an existing destination and never refreshes checked-in data.
Only initial acquisition needs the network: `.venv/bin/python -m benchmarks.upstream acquire`
downloads the pinned commit into a **nonexistent** `acceptance-data/upstream/`.
Normal checks use the vendored sources offline. Do not delete frozen evidence to
refresh it during optimization.
The historical v1 freeze explicitly requires 0.6.0; it cannot label newly
generated 0.6.1 outputs as historical expectations. The current source inventory
is separate at `reference-0.6.1/upstream/`, acquired with `.venv/bin/python -m
benchmarks.upstream acquire --active` into a nonexistent destination. Its pinned
sources feed keyword generation and the applicable upstream verification sample.
Both inventories retain BSD notices and independent integrity pins.

When strict native acceptance passes, collect the full public-call timings:

```bash
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.acceptance_timing --processes 30 --values 5 --warmups 2 --min-time 0.5 -o /tmp/acceptance-timings.json
.venv/bin/python -m benchmarks.acceptance aggregate /tmp/acceptance-timings.json
.venv/bin/python -m pyperf stats /tmp/acceptance-timings.json
```

The timing command refuses incomplete native acceptance, listing the gaps rather
than producing a partial success. Aggregation requires exactly 24 verified measurements
(reference/native for all 12 frozen batches), validates the corpus/routing
metadata for every run, rejects incompatible/mixed reference, source, extension,
build-profile, or machine provenance, and reports every ratio plus
`exp(sum(log(ratio))/12)`.
The threshold is 3×; no short-input timings enter this aggregate. Keep statistical
warnings and hardware/build provenance alongside any future performance claims.
Aggregation defaults to 0.6.1 and rejects 0.6.0 timing provenance. Historical
reproduction must explicitly use `aggregate <file> --reference 0.6.0`; the report
retains that historical identity and cannot satisfy current acceptance. The
issue-20 summary helper now selects that explicit historical mode without
modifying its retained measurements.

## Accepted completion protocol

### Plan a before/after timing decision

Before collecting optimization timings, record the hypothesis, candidate and
baseline source/build identities, correctness and actual-route preflight, case
selection, public/direct-call boundaries, host and CPU availability, sampling
parameters, comparison order, control, useful effect size, and stopping rule.
Choose these from the task's requirements before viewing the result. Use the same
workloads and settings for both builds, and where practical repeat or interleave
baseline/candidate runs to expose time drift; retain every run, including the
unchanged comparator and failed attempts. Avoid running competing benchmarks on
the same host. A selected slice is diagnostic, never the 12-case aggregate.

Run a short preflight, estimate the cost of the full protocol and coordinate host
availability and sampling before a long acceptance run. A preflight does not
replace that protocol or authorize narrowing an acceptance workload. Compare
variation, outliers, control drift, practical effect size and reproducibility;
record pyperf warnings and statistical comparisons. A warning or p-value alone
does not settle the decision. If the predeclared evidence is inconclusive, report
the gap instead of claiming a gain or changing the acceptance criterion. Preserve
prior accepted results and their original qualifications.

### Native leaf sampling

On Linux with GDB and a release extension built in this checkout, use a new output
directory for each run:

```bash
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.native_sample --case short_simple --samples 300 --interval 0.005 --timeout 120 --output-dir /path/to/work/native-sample-short-new
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.native_sample --case join_1000 --samples 150 --interval 0.005 --timeout 120 --output-dir /path/to/work/native-sample-join-new
```

Cases are `short_<name>` from `benchmarks.dispatch_profile.SHORT_INPUTS` or a
frozen manifest case ID. The helper requires the pinned reference, verifies exact
tokens and both native split modes before profiling, and checks frozen outputs.
It writes `provenance.json`, `gdb-output.txt`, and `result.json`; sampling failures
after capture starts retain the log and an error rather than valid counts. Existing
directories and frozen corpus destinations are refused. The declared build profile
is metadata, not an
independent verification of build flags; rebuild before collecting evidence.
Sampling uses periodic `SIGALRM` and records GDB leaf-frame names. The direct
binding includes binding and result allocation but omits public dispatch. Timer
periodicity, debugger stops, inlining and symbols limit attribution: counts are
not CPU-time shares, and this tool does not replace end-to-end timing. GDB,
ptrace permission and symbol availability are host-dependent.

### Dispatch-cost profile

After `benchmarks.acceptance strict` passes, build the release extension and profile the
complete frozen families plus representative short inputs. The profile preflights exact
outputs and native routing, compares the public wrapper with direct PyO3 calls, and runs
the previous sorted configuration check and pre-issue-20 surrogate-scan path as
in-process comparators:

```bash
uv sync --locked --no-install-project
.venv/bin/maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.acceptance strict
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.dispatch_profile --processes 6 --values 5 --warmups 1 --min-time 0.05 -o /tmp/dispatch-profile.json
.venv/bin/python -m pyperf stats /tmp/dispatch-profile.json
```

Direct PyO3 measurements include Rust scanning/splitting, Python result allocation, and
binding. Legacy Rust-only timing data remain in `BENCHMARKS.md` as historical
evidence and are not reproducible from the current code. The
profile reports the configuration snapshot and Python surrogate scan separately, and
includes current public-call and old-scan comparator timings. Save
hardware, source/build provenance, route counts, pyperf warnings, and paired comparison
results in `BENCHMARKS.md`. If pyperf reports unstable samples, do not claim a measured
public-call gain from the profile alone.
For a focused reproducible slice, repeat `--case` for selected frozen case IDs or
short-input names. The parent preflights every frozen/short input; filtered workers
repeat selected frozen checks outside timing and retain the same case selection.
The declared `FAST_SQLPARSE_BUILD_PROFILE` is inherited by workers. Both timing
drivers fingerprint the measured wrapper and harness; the dispatch profile also
records resolved import paths. The pre-issue-20 comparator includes the public
wrapper's routing seam and tuple construction, using the unchanged warmed lexer
gate and native extension. It is an in-process old-path comparator, not an old build.

The complete local 0.6.0 issue-20 artifacts, exact commands and deterministic
summary reproduction are retained under [`issue-20/`](issue-20/README.md).
They include the full 30-process acceptance run, the six-process dispatch/native
profile, Criterion samples and isolated-process scaling/RSS. Retain pyperf's
variability warnings when interpreting these results; they are not final 0.6.1
acceptance evidence.

## Issue #16 verification tiers

The pull-request tier is `.venv/bin/pytest` followed by
`.venv/bin/python -m benchmarks.verify`. It exercises the
bounded 452 public split comparisons (226 case IDs × both strip modes), requires
native routing for every ordinary-string corpus case, compares canonical tokens
for distinct inputs, and checks artifact/upstream provenance and stable
configuration concurrency. It separately requires owned fallback and exact
results for stream and lone-surrogate inputs; existing input/error/customization
tests assert their intended routes. The independent generated corpus is fixed at seeds 7 and 600 with
32 cases each (64 distinct cases; 128 split comparisons). Existing input/error/
customization tests and the vendored applicable upstream inventory remain in
this tier. A missing extension is explicitly identified as a skipped extension-
dependent check, not a passing native result.

The extended tier is run locally after building the release extension:

```bash
uv sync --locked --no-install-project
.venv/bin/maturin develop --locked --release
.venv/bin/python -m benchmarks.extended_verification
```

It compares 2,048 generated inputs at seeds
`7,600,1606,2026,31415,65537,8675309,429496729` (256 each), checks exact
canonical token pairs, and checks public splits in both stripping modes (4,096
checks). It then repeats eight seed-derived inputs 16 times across eight Python
threads, both stripping modes (256 additional calls), against independent
sqlparse 0.6.1 reference calls under an unchanged lexer configuration. This
does not exercise concurrent mutation, free-threaded Python, or parallel Rust
execution. It also checks intended stream/surrogate fallback paths. Any
differential mismatch, crash, or unexpected route fails the command. Each
failure is deletion-minimized and recorded with its source, original input,
minimal witness, details, and reproduction commands in
[`verification-regressions.json`](verification-regressions.json). The ledger is
loaded into subsequent bounded and extended runs; commit each discovered entry
with its eventual fix. Each recorded case is replayed in both stripping modes;
split crashes, output mismatches, route mismatches, and native token mismatches
are minimized and retained. The report separates regression native-split,
owned-fallback-split, and native exact-token counts, plus the number of
owned-routed regressions excluded from native exact-token comparisons.
Stream and lone-surrogate fallback cases each run in both stripping modes and
are reported separately from recorded-regression counts.

Initial calibration on Linux x86-64, CPython 3.12.14, Rust 1.99.1, sqlparse
0.6.0, release extension, local 2026-11-03: the command
`uv run --locked --no-sync python -m benchmarks.verify` completed in 0.53
seconds and reported 448/452 native split passes, 4/452 fallback split passes,
221 exact token passes and 2 fallback token exclusions across 223 distinct
inputs, two fallback compatibility inputs (4 calls over both strip modes), and
64 generated cases / 128 generated split checks. With the native extension built,
`uv run --locked --no-sync python -m benchmarks.extended_verification`
completed in 1.722 seconds with 2,048/2,048 exact token comparisons, 4,096/4,096
exact native split routes, 256/256 exact native concurrent routes, and 2/2
fallback compatibility passes. The complete pytest suite completed in 96.38
seconds (613 passed). These are measured initial values, not noisy CI timing
gates. A five-minute extended-run budget is ample relative to that measurement
and allows moderate host variance; the established 25-minute
full CI timeout remains unchanged. Counts scale generated coverage beyond the
64-case PR sample without arbitrary thousands-per-seed workloads; eight
independent fixed seeds span different deterministic PRNG streams.

For the full denominator audit, use the retained corpus inventory and baseline
report. Exact-token passes are reported only against attempted canonical token
comparisons; native split and fallback compatibility have separate route counts,
and fallback does not contribute to native token or splitting denominators.
These finite samples do not establish universal compatibility.

Before further optimization, complete and freeze six families: simple SELECTs, joins, nested subqueries, comments/comment attachment, Unicode, and mixed procedural scripts. Preserve current cases and historical results. Record generation rules, hashes, bytes, script repetitions, reference-returned statement counts, options, and exact reference outputs. Validate the procedural reference result before implementing against it; repetitions, returned statements, and semicolons are different counts.

Acceptance uses 1,000 and 10,000 repetitions per family, giving 12 equally weighted ratios in the geometric mean. Assert exact equality and actual native routing for every case; fallback is an acceptance failure, not a reason to omit a measurement. Include Python dispatch and binding overhead in reference/native public-call comparisons. Keep one-repetition latency, throughput, fully materialized tokenizer comparisons, and native Criterion measurements separate from the acceptance aggregate.

Run the complete protocol after correctness coverage and profiling. Record hardware, OS, source revision, dependencies, Python/Rust versions, extension build profile, input provenance, exact commands, timings/variation, ratios, and scaling in `BENCHMARKS.md`. Inspect pyperf metadata, stats, and warnings; an output filename containing `stable` does not establish stability. The supplied historical subset command was:

```bash
uv run python benchmarks/split.py --processes 30 --values 5 --warmups 2 --min-time 0.5 -o benchmarks/split-stable.json
```

Measure peak process RSS in isolated processes, including native allocations and baseline context. General pyperf RSS metadata alone is not a controlled memory comparison. Measure large statements, deep nesting, and adversarial delimiter scaling separately. There is no new blanket memory-ratio target, but crashes and unexplained severe scaling regressions block completion.

Full performance acceptance requires at least 3× across all 12 cases. If measured optimization does not reach it, publish the shortfall and confirmed bottlenecks without changing the frozen workload or compatibility boundary. See the [completion plan](../docs/milestone-1-completion-plan.md).

## Adversarial scaling and isolated memory

`scaling_memory.py` runs every case in a fresh interpreter and records output
hash/count, the requested and observed route, elapsed public `split` time, and
process lifetime peak RSS. RSS includes native allocations and
interpreter/import baseline; subtracting the recorded baseline is contextual
only because it is a process high-water mark, not a precise allocation
attribution. The output is discarded after hashing and before the per-call
route diagnostic; RSS can therefore reflect either the timed public call or
that second diagnostic call, whose output is not timed. `resource.getrusage`
RSS units are normalized for Linux and macOS; this harness currently requires
the Unix `resource` module. Reference children do not import the accelerator;
native children load the extension before recording their baseline, so the
baseline context includes each backend's relevant imports.

After coordinating CPU availability, build the release extension and run both
backends together so every paired case is checked for exact output count/hash
equality and native routing before the command succeeds. A further isolated
reference/native process pair per unique input checks ordered canonical token
type/value hashes through the private tokenizer seam:

```bash
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.scaling_memory --backend both --repeat 5 --timeout 30 --quiet --output /path/to/work/scaling-memory-new.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.scaling_memory --family upstream-tuples --sizes 5000 --backend both --repeat 5 --timeout 30 --quiet --output /path/to/work/upstream-pathology-new.json
```

The default `--repeat 5` runs each backend/case in five fresh processes and
retains each result without averaging. `--quiet` prints a concise completion
summary while preserving the complete JSON artifact.
The token comparison is one run per unique input and does not contribute to
split timing or RSS measurements.

The fixed default sizes are 1,000, 2,000, 4,000, and 8,000 generated units.
Families include one large statement, balanced deep nesting, repeated comment
delimiters, unmatched single-quote/block-comment/dollar-quote openers, and the
large-tuple shape from pinned upstream `test_dos_prevention.py`, including its
5,000-tuple SQL input shape. That upstream
file's grouping-depth/token-count limits and formatting assertions are
**grouping-only protections**; this benchmark assesses public splitting and
must not assert that split enforces those formatting/grouping limits. Inputs
are deterministic and their exact byte length/hash are in each record.
Failures retain process exit status and captured output. Compare output hashes
before comparing timings; `--backend both` records paired comparison results
and exits nonzero for an output mismatch, failed process, or missing native
routing. The report includes the exact command used. Do not aggregate unrelated families or conceal
superlinear observations in a batch average. Record environment, command,
repetition/variation, route counts, and investigation/minimization in
`BENCHMARKS.md`. RSS is OS high-water accounting and includes native
allocations; the native-route diagnostic is a second call, so RSS records the
higher process peak across both the timed public call and that un-timed
diagnostic. It does not attribute memory to individual allocations.
