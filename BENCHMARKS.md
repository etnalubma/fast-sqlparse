# Benchmarks

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

## Reading paths

This is a source/build-specific measurement ledger. Dated outcomes retain their
original qualifications; "current" and "pending" in older sections refer to those
checkpoints. Use [harness workflows](benchmarks/README.md#choose-a-workflow) for a
new measurement, and the assigned contract for its acceptance gate.

The guarded grouping and formatter paths shipped in 0.2.0. Earlier "unreleased"
notes describe their dated builds. The 27.27× batch split result below predates
the stable wheel and does not measure it.

| Question | Record |
| --- | --- |
| Published 0.2.0 wheel: short and batch split, first yield, full stream, and complete parse | [Stable wheel observation](#published-020-wheel-observation--2026-12-14) |
| First-statement scan experiment and compact release-wheel benchmark driver | [Local CPython 3.12 candidate, 2026-12-11](#local-cpython-312-candidate-benchmark-and-scan-experiment--2026-12-11); wheel is not a published release artifact |
| Native split peak RSS before and after incremental token delivery | [Issue #7](#issue-7-incremental-native-split--2026-12-08) |
| Shared token pipeline investigation | [Issue #113, 2026-11-25 UTC](#issue-113-shared-token-pipeline--2026-11-25-utc) |
| Final guarded formatter acceptance | [Final-source outcome, 2026-11-25](#final-guarded-formatter-outcome--2026-11-25); narrow final-source timing/RSS and installed gates passed |
| Earlier narrow formatter investment GO | [Isolated formatter, 2026-11-25](#isolated-formatter-investment-go--2026-11-25); prototype-specific decision |
| Final guarded formatter measurement preparation | [Final-source protocol, 2026-11-25](#final-guarded-formatter-protocol--2026-11-25); pre-capture checkpoint |
| Issue #130 control-drift diagnosis | [Protocol-v1 partial capture, 2026-12-02](#issue-130-control-drift-diagnostic--2026-12-02); allocation incomplete, not an outcome |
| M3 kernel/formatting timing outcome | [Controlled timing, 2026-11-18](#controlled-timing-and-14-pass-kernel--2026-11-18) |
| Final 14-pass grouping acceptance | [Mutable-marker final source, 2026-12-05](#mutable-marker-final-source--2026-12-05); numerical/RSS gates pass with ADR 0005 control variance accepted. Earlier results remain source-bound |
| Integrated M3 outcome and active hybrid parser evidence | [Follow-through, 2026-11-17](#milestone-3-integrated-follow-through--2026-11-17), [A token delivery](#milestone-3-a-resumable-native-token-delivery--2026-11-17) |
| Accepted Milestone 2 split speedup | [Final release measurement, 2026-11-11](#milestone-2-final-release-split-measurement--2026-11-11) |
| Rust complexity refactor measurements | [Refactor, 2026-11-16](#rust-complexity-refactor--2026-11-16) |
| Split scaling and isolated-process RSS | [Issue #17](#adversarial-scaling-and-isolated-process-rss--issue-17), [issue #20 follow-up](#issue-20-follow-up--complete-local-060-evidence) |
| Historical subset or initial measurements | [2026-10-31 subset](#current-measured-subset--2026-10-31), [initial measurements](#historical-initial-measurements); these do not establish current acceptance |

Raw captures added by PR #107 live in the private, commit-pinned evidence
repository. The compact [evidence index (restricted)](docs/evidence-access.md#historical-source-reports) records
the archive revision, manifest checksum and original source identity; detailed
file inventories stay with the archive. See [retrieval and publication](benchmarks/README.md#raw-evidence-storage)
for the explicit fetch/verify commands. All historical outcomes below retain
their recorded source/build boundaries; relocation establishes no new acceptance.

**Archive-backed outcomes are not independently verifiable by public readers.**
Archive links below lead to the [restricted-evidence scope](docs/evidence-access.md),
not the underlying captures. Historical measurements and their qualifications are
unchanged; private locators remain part of the separate sanitization plan.

## Published 0.2.0 wheel observation — 2026-12-14

The [release harness](benchmarks/README.md#installed-wheel-release-benchmark) ran
from clean tag `v0.2.0` against the published `manylinux_2_28` x86-64 CPython
3.12 wheel. The downloaded bytes matched the PyPI digest and production receipt
(`35758c8d02d80070dcaf339d4bffcae794dee581c6d64bab6619336df04ce99c`).
All five workloads matched `sqlparse 0.6.1`; the two split workloads routed
natively, and the three parsing workloads used the hybrid route with native
scanning. These are public-call medians on one Linux x86-64 host (Intel Core
i7-10875H, CPython 3.12.14), with two warmups and seven samples per operation
and implementation.

| Workload | sqlparse 0.6.1 | fast-sqlparse 0.2.0 |
| --- | ---: | ---: |
| Short `split()` (`SELECT 1;`) | 33.4 µs | 24.4 µs |
| Batch `split()` (100 repeated SELECT lines) | 3.76 ms | 0.190 ms |
| First `parsestream()` yield (100,000 characters) | 0.198 ms | 5.32 ms |
| Fully consumed `parsestream()` (same input) | 1.21 s | 1.65 s |
| Complete `parse()` (same input) | 1.23 s | 1.65 s |

This small workload set does not repeat the historical 12-batch benchmark or
measure formatting. The raw samples and provenance are in the sanitized JSON
prepared for the [GitHub release checklist](docs/releasing.md#github-release-checklist).

## Local CPython 3.12 candidate benchmark and scan experiment — 2026-12-11

`benchmarks/release_benchmark.py` produces a sanitized JSON report from an
installed wheel after verifying its Python and extension bytes against the wheel
SHA-256. It preflights exact output and native routes, then records raw samples for
short split, a 100-line split batch, first `parsestream()` yield, fully consumed
`parsestream()`, and complete `parse()`. It describes the measured wheel; it is not
an optimization GO gate.

A separate scan-removal experiment compared the old Python `_has_surrogate()`
preflight with a candidate that deferred surrogate handling to native cursor
construction. One full two-order capture passed its 50% large first-yield, 5%
short/full-stream, and 5% control-drift thresholds. A follow-up full capture failed
the control-stability criterion: short-input baseline controls drifted by **12.8%**.
Under the pre-agreed rule, this makes the investment **inconclusive**. The
optimization is **not shipped**; current parse eligibility retains the Python
surrogate scan. The delimiter index was not changed.

| Complete public operation, experimental scan-removal wheel | sqlparse 0.6.1 median | experimental candidate median | Candidate route |
| --- | ---: | ---: | --- |
| `split("SELECT 1;")` | 38.3 µs | 28.0 µs | native |
| `split()` on 100 repeated SELECT lines | 3.735 ms | 176.0 µs | native |
| First statement from 100,000-character `parsestream()` | 195.8 µs | 286.2 µs | native cursor, then Python statement/grouping pipeline |
| Fully consumed 100,000-character `parsestream()` | 1.154 s | 1.532 s | native cursor, then Python statement/grouping pipeline |
| `parse()` of the same 100,000-character input | 1.123 s | 1.509 s | native cursor, then Python statement/grouping pipeline |

The first table's local wheel included the experimental scan removal, so these
candidate parse timings do not describe the code retained after the inconclusive decision.
Even that experimental candidate remained slower than upstream on the measured
first-yield and full-parse workloads. No broad parser performance claim follows.

The experimental measurements came from a **local, dirty-tree candidate wheel**,
not the published `0.2.0rc1` wheel and not a stable-release artifact. That
experimental wheel's SHA-256 was
`fc6378c7c9ac01346a75c209b41f769ab01ca43cbb5ccf2c7af7a9b3420d8a9f`; its loaded
extension SHA-256 was `724947eb51ba0161784f2c1544bb56c788a84586a2e90bd98a24e937df06504f`.
The two raw gate captures are under ignored
`reports/evidence/release-benchmark-20261211T233120821122Z.json` (initial pass) and
`reports/evidence/release-benchmark-20261211T234251830007Z.json` (inconclusive
control drift). Neither is a release attachment.

After retaining the Python surrogate pre-scan, the compact benchmark was rerun on a
local wheel containing the continuation fix and updated source-adoption hash. The
raw JSON is `reports/evidence/release-benchmark-20261212T005333066554Z.json`;
`source_tree_clean` is false, the wheel uses the local `manylinux_2_34` tag, and its
SHA-256 is `55776dcba471e4231c5554850c8707c306332f2a947e64276bc7c320cd80b3e4`.
It is an implementation check, not a release attachment.

| Complete public operation, retained-scan wheel | sqlparse 0.6.1 median | local candidate median | Candidate route |
| --- | ---: | ---: | --- |
| `split("SELECT 1;")` | 33.9 µs | 22.9 µs | native |
| `split()` on 100 repeated SELECT lines | 3.565 ms | 172.8 µs | native |
| First statement from 100,000-character `parsestream()` | 207.1 µs | 6.079 ms | native cursor, then Python statement/grouping pipeline |
| Fully consumed 100,000-character `parsestream()` | 1.181 s | 1.560 s | native cursor, then Python statement/grouping pipeline |
| `parse()` of the same 100,000-character input | 1.195 s | 1.558 s | native cursor, then Python statement/grouping pipeline |

The retained path therefore shows the full-input Python surrogate scan as the
first-yield cost on this input. The second, inconclusive experiment means that cost
is not removed in this release candidate; the compact benchmark records it without
claiming performance acceptance for parsing.

## Issue #7: incremental native split — 2026-12-08

Removing the full-input token buffer reduced median peak process RSS by
**27.5–50.5%** on three large synthetic scripts. At fixed input size, median
elapsed time was **3.97% higher** on the mixed migration, **1.05% higher** on
the repeated inserts, and **0.13% lower** on the bulk insert. These are local
observations from consecutive runs, with overlapping timing ranges and outliers;
they do not establish a general throughput regression or improvement.

| Script | UTF-8 bytes | Statements | Pre-call RSS (KiB), before → after | Peak RSS (KiB), before → after | Elapsed ms, before → after (median [range]) |
| --- | ---: | ---: | ---: | ---: | --- |
| Mixed migration (DDL, comments, Unicode, procedure, dollar-quoted literal) | 2,880,000 | 60,000 | 41,744 → 41,772 | 58,316 → 42,268 (-27.5%) | 322.46 [317.98–342.83] → 335.27 [331.10–345.06] |
| Repeated single-row inserts | 3,680,000 | 80,000 | 42,540 → 42,540 | 70,164 → 44,488 (-36.6%) | 464.75 [453.52–714.65] → 469.64 [458.03–483.66] |
| One bulk insert with 200,000 rows | 3,800,027 | 1 | 42,784 → 42,788 | 86,480 → 42,788 (-50.5%) | 610.41 [600.64–641.21] → 609.62 [595.84–868.51] |

The [driver and input generators](benchmarks/split_peak_rss.py) check exact
`sqlparse==0.6.1` output and the native route with both `strip_semicolon` values
in separate validation processes. Each build then runs nine fresh Linux
processes per script, one timed public `split(sql)` call per process with default
options. Timing uses `perf_counter()` and excludes imports and input generation.
RSS is the process lifetime high-water mark (`ru_maxrss`) after imports and
input generation, then again immediately after the call with the result still
live. An unchanged high-water mark does not imply zero allocations. The input,
delimiter indexes, and output list still contribute to memory use.

Both builds used the same checkout and lockfiles, CPython 3.13.15, Rust 1.99.1,
Maturin 1.16.0, and Linux 7.0.0-44-generic x86-64 (glibc 2.43) on an Intel Core
i7-10875H, pinned to logical CPU 2 for measurement. The baseline native source
was `8ab159efe29e3aeded409f6ecbe17241b058caf1`; the candidate was that base plus
the issue #7 changes to `src/lib.rs` and `src/splitter.rs`. The baseline worktree
already contained the benchmark driver. Release extension SHA-256 values:

- Before: `c7ac419e6e5d32e9521baa199fb260fd95b8284ae9bf696a31de80664887394e`
- After: `efe7da3c8c5b10fed9bd802acaf157b862aefef5524430677b96d24781e49581`

Run from each source state with the same driver and a new report path:

```bash
.venv/bin/maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release taskset -c 2 .venv/bin/python -m benchmarks.split_peak_rss --output /path/to/work/split-rss.json
```

## Mutable-marker final source — 2026-12-05

The separately approved [#114 marker-guard window](docs/milestone-3-rust-migration.md#approved-mutable-marker-final-source-window--2026-12-05)
passes final-source numerical, worker-quality and meaningful-RSS gates **with
control variance accepted under ADR 0005**. The unmodified strict verdict remains
**inconclusive**, not a passed control-stability gate. Earlier source-bound captures
and #112's historical inconclusive outcome are unchanged.

Linux x86-64 / CPython **3.13.15**, Rust **1.99.1**, Maturin **1.16.0**, audited release
wheel, CPU-2 affinity and `sqlparse==0.6.1`: one nine-worker pilot, two opposite-order
39-worker captures, all 13 frozen cases and seven GC-enabled batches per worker.
Exact recursive reference signatures, raw normalization, actual native calls,
dependency/source snapshots and installed-wheel bytes verify. Both owned controls
retain native scanning and Python grouping. No acceptance timing or build/test work
ran concurrently with measurements; no host tuning was applied.

| Complete public `parse()` candidate / owned family ratio | Forward | Reverse |
| --- | ---: | ---: |
| Short | 0.803499 | 0.809168 |
| Nested | 0.586558 | 0.589201 |
| Procedural | 0.879806 | 0.772848 |
| Unicode/comments | 0.857048 | 0.875131 |
| Multi-statement (all five members) | **0.733196** | **0.754182** |
| Wide-statement (all three members) | **0.558015** | **0.554412** |

Both success families meet 0.80 in both runs. Every selected case meets 1.10;
worst **0.879806**. Minimum worker-median CPU/wall is **0.998640** and minimum
batch **0.382686 seconds**, above the 0.95/0.25 floors. Pilot controls are stable;
retain forward `real_casewhen_procedure_4` control **0.902209** and reverse
`real_huge_select` **1.133197**, outside reciprocal-1.10 bounds. ADR 0005 accepts
only these control-stability failures; all other gates pass.

Five fresh processes per backend per frozen memory case (20 children) all raise
their warmed high-water marks. Meaningful native-inclusive median peak-RSS ratios
are **1.000138** (multi-1200-long-names) and **1.005704** (wide-600-long-names), below
1.20. Separate complete-call verification matches both probes' reference trees and
routes. The allocation consumed **943.758 seconds** of 7,200, with no aborted,
invalid or replaced timing/RSS attempt.

Baseline revision is `85fa6df0703c152302a257f0902eebc0afccba5d`; measured grouping
SHA-256 is `b8094a83b8d6f59aa1316c0b596c85f718ac1723d5a134c47f99c13249b62705`,
final grouping `192e8405933972ae0690b52d18fadad41233fabb9b04619990a64c1379bf4f6d`.
Measured CPython-3.13 wheel SHA-256 is
`84199f230ec170c1871f154b033f03709480c4bc363e5e1d367fe6cf52e9346a`;
native SHA-256 remains
`172ed396d56d63c0847ea2d77bed3b86597c9919e7d5513cf97c66a339b96cf8`.
All five final wheels differ from measured wheels only in the runtime enable bit
(plus updated attribution/provenance metadata outside the runtime package), with
identical native bytes. Final installed compatibility and default activation pass.
These ratios compare this bounded cluster with this package's owned grouping,
not upstream performance or fully native parsing.

Raw timing/RSS, allocation, source snapshots and offline analysis are local under
`reports/evidence/issue114-marker-guard-evaluation-20261205/`; candidate/final
matrices use the matching `candidate-matrix` / `activated-matrix-v2` paths. The
[final outcome](docs/milestone-3-rust-migration.md#mutable-marker-final-outcome--2026-12-05)
records commands, final artifacts, ten activation receipts, and the retained first
final-artifact build failure (concurrent Maturin staging; sequential preparation
then passed without repeating measurements). The slice is verified and unreleased;
publication is separate. Native segmentation, 11 remaining grouping passes, public
direct-pass native dispatch and full #97 acceptance remain incomplete.

## Final 14-pass grouping — 2026-12-03

**Source boundary after review:** the
[2026-12-04 mutable-marker guard repair](docs/milestone-3-rust-migration.md#mutable-marker-guard-repair--2026-12-04)
changes eligibility. The measurements below retain their original source identity
and do not qualify the repaired checkout. Its fresh final-source timing/RSS and
installed-artifact acceptance is pending a separately approved bounded protocol;
the prior allocation is consumed.

The [bounded #114 rollout](docs/milestone-3-rust-migration.md#issue-114-final-grouping-outcome--2026-12-03)
passes complete-call numerical, worker-quality and meaningful-RSS gates **with
control variance accepted under ADR 0005**. The unmodified strict reader still
reports **inconclusive**. This does not relabel #112 or claim control stability.
These are the user-approved **corrected-guard** final-source results, including
the two token-type member guards found during final review.

Linux x86-64 / CPython **3.13.15**, Rust **1.99.1**, Maturin **1.16.0**, release
extension, CPU-2 affinity, `sqlparse==0.6.1`: one nine-worker pilot and two
opposite-order 39-worker captures use all 13 frozen cases, seven GC-enabled batches
per worker, exact reference-tree signatures, actual native-call receipts, unchanged
family aggregation and audited installed-wheel bytes. Both owned controls retain
the native scanner and Python grouping. No other acceptance timing ran concurrently.

| Complete public `parse()` candidate / owned family ratio | Forward | Reverse |
| --- | ---: | ---: |
| Short | 0.785472 | 0.770601 |
| Nested | 0.582147 | 0.436642 |
| Procedural | 0.862356 | 1.081466 |
| Unicode/comments | 0.854347 | 0.871990 |
| Multi-statement (all five members) | **0.753525** | **0.665856** |
| Wide-statement (all three members) | **0.530896** | **0.565061** |

Both success families pass 0.80 in both runs; every selected case passes 1.10
(worst **1.081466**). Minimum worker-median process-CPU/wall is **0.994929**;
minimum measured batch is **0.492613 seconds**, above 0.25. Preserve reverse-run
control failures: nested-12 **0.780333**, nested-40 **0.660688**, procedural
function **1.126202**, multi-20 **0.612015** and multi-100 **0.900324**. Pilot and
forward controls are stable. ADR 0005 accepts only
control-stability variance; duration, CPU/wall, GC, routing, compatibility,
numerical and provenance checks pass. No host tuning or core reservation was used.

Five fresh processes/backend/case retain complete results for both frozen large
memory probes. All **20 children** raise their warmed high-water marks. Separate
complete-call checks match both probes' reference trees/routes. Native-inclusive
process-peak ratios are **1.001423** for multi-1200-long-names and **1.004518** for
wide-600-long-names, below 1.20. The allocation completes in **969.188 seconds**,
below its two-hour cap; no timing or RSS attempt was replaced.

Measured source is dirty over `4cbb4ecb23c35c3fd4fb6d7f8058729be2ad43d7`, grouping
SHA-256 `47e70e95d0828758b1f93b06efc6c98e1ad78c9ebe30a806bc6044a60db7b1bd`.
The audited CPython-3.13 wheel SHA-256 is
`cabc7e61328636d4aec0eec9366a0c2a01901763b5b6c36d889e04343cb8d87e`, native SHA-256
`172ed396d56d63c0847ea2d77bed3b86597c9919e7d5513cf97c66a339b96cf8`.
After acceptance, final runtime activation changes only the default enable bit;
the five final wheels have identical native bytes and pass installed compatibility
and default-activation checks. These compare this bounded cluster with this
package's owned grouping, not upstream or fully native parsing.

Raw logs/snapshots and replay are in ignored
`reports/evidence/issue114-guard2-evaluation-20261203/`; final wheel-byte and route
verification is in `reports/evidence/issue114-guard2-activated-matrix-20261203/`.
The [final outcome](docs/milestone-3-rust-migration.md#issue-114-final-grouping-outcome--2026-12-03)
records exact offline replay commands and artifact locations. Evidence publication
is separate. Native segmentation, the remaining 11 passes, public direct-pass
native dispatch and complete #97 acceptance remain outstanding; the slice is
verified and unreleased.

The first-build checkpoint remains retained separately under
`reports/evidence/issue114-final-evaluation-20261203/`: multi ratios
**0.767086 / 0.733932**, wide **0.529256 / 0.564326**, RSS **1.000275 / 1.004801**,
also accepted with control variance. Its source (`04d17c4a…`) lacked the two final
guards and therefore does not qualify the corrected build. Its matrices, launcher
preparation error before any child started, raw attempts and offline analysis are
unchanged. The user explicitly approved the new corrected-build allocation;
neither window reopens #112 or authorizes favorable repeats.

## Issue #130 control-drift diagnostic — 2026-12-02

**Diagnostic conclusion: cause-narrowed. Maintainer decision: kernel investment GO
with control variance accepted.** The maintainer waives the kernel control-stability
gate under #114 because process isolation cannot guarantee stable
CPU-frequency behavior on this host. This is an explicit risk-acceptance decision,
not a claim that the measured control-quality gate passed. The supervised protocol-v2 capture
completed all **16 workers** in **145.743 seconds**, using the release
extension SHA-256
`3e6fe9fb485ab62fac245172ee633287c3b25afdfa3c58b59540f23566b7a6a3`,
`sqlparse==0.6.1`, source revision `e94bff6a870c62caf794bf99ff4b07b59876afa2`,
and the fixed issue workloads. Both CPU-restoration receipts verified the original
`AllowedCPUs` and effective masks for `user.slice`, `system.slice`, and `init.scope`.

The uninstrumented owned-control pair for `nested_12` drifted outside 1/1.10–1.10
in both rounds; the other baseline case and all instrumented pairs were stable:

| Workload | Baseline round 1 | Baseline round 2 | Instrumented round 1 | Instrumented round 2 |
| --- | ---: | ---: | ---: | ---: |
| `real_casewhen_procedure_4` | 1.024295 | 1.056732 | 1.038866 | 1.040927 |
| `nested_12` | **1.115930** | **1.143904** | 1.013941 | 1.011358 |

The isolated baseline had CPU/wall ratios above **0.9970** and measured SMT-sibling
activity at or below **1.79%**; context-switch and migration counters were zero in
the instrumented phase. These observations do not support substantial sibling
contention or off-CPU waiting as the explanation for this run's nested drift.
Across 28 nested baseline batches, median per-call time and the mean of the
batch-bracketing CPU-frequency readings had a descriptive Pearson correlation of
**−0.952**. In both rounds, the slower `nested_12` worker also had lower
batch-bracketing frequency readings. This makes CPU-frequency variation the
leading narrowed contributor, not a demonstrated cause: the readings are endpoint
observations, not effective-frequency traces during execution.

Instrumented batches collected all six declared perf events with a 1.0 minimum
running fraction (no multiplexing); GC pauses were observed only in this phase,
with a maximum of **2.574 ms**. Baseline collection counts were similar within
each workload, but baseline GC pause duration was not measured, so GC effects are
not ruled out. The conditional `nested_12` mixed-stack sample retained **32,703
samples**; user stacks were dominated by `_PyEval_EvalFrameDefault` (**55.84%**),
with allocation/free at **3.95% / 3.93%**. Restricted kernel symbol visibility
limits that profile; it does not explain the control variation.

Raw worker reports, batch telemetry, source snapshots, stack sample, offline
replay and both restoration receipts are under
`reports/evidence/issue-130-control-drift-supervised-20261202-retry3/`. The
protocol-v1 eight-worker attempt remains preserved separately at
`reports/evidence/issue-130-control-drift-supervised-20261202-retry2/`; it is not
used for the outcome. The raw control ratios and #112's historical inconclusive
outcome remain unchanged. This decision unblocks #114 and waives only the
kernel control-stability requirement for the corrected candidate. The kernel
stays disabled until #114's remaining compatibility, dispatch, performance, memory,
installed-artifact and full-gate criteria are met. The waiver does not change those
gates or authorize production activation by itself. See
[ADR 0005](docs/adr/0005-issue-114-control-variance-waiver.md).

## Isolated formatter investment GO — 2026-11-25

The newly authorized, physically reserved-core window establishes **investment
GO for the existing narrow flat-SELECT candidate**, not final production or
installed-wheel acceptance. The [authoritative outcome](docs/milestone-3-rust-migration.md#formatter-window-outcome-and-bounded-rollout--2026-11-25)
retains all six families and exact checks. Measured source is
`5442caea2bc5b040a9190a8f1167b837c87b0205`, release extension SHA-256
`3e6fe9fb485ab62fac245172ee633287c3b25afdfa3c58b59540f23566b7a6a3`.

| Candidate / owned complete-call family ratio | Forward | Reverse |
| --- | ---: | ---: |
| Multi-statement (all five frozen members) | 0.163930 | 0.163497 |
| Wide statement (all three frozen members) | 0.046442 | 0.046314 |

All 13 primary cases remain included; five execute natively in each run. All
selected case ratios pass 1.10 (worst **1.008372**) and owned controls stay within
**0.988843–1.006740**. The independent v4 reader passes compatibility signatures,
routes, snapshots, provenance, GC, duration and CPU/wall requirements across both
captures. Fresh native-inclusive peak-RSS ratios are **0.809481 / 0.540358** for
the unchanged multi/wide memory probes, with all 20 fresh children raising their
high-water marks beyond input construction. Core reservation/cleanup and all
raw memory children were independently verified.

Raw captures, the exact native artifact/source snapshots, notices and replayable
checksummed analysis are retained locally under ignored
`reports/evidence/issue115-formatter-window-20261125/`; publication is separate.
No historical/frozen report changed. Final rollout source/dispatch changes still
need their own bounded release-build evidence and installed Linux interpreter
matrix; these candidate ratios do not apply to general formatting or #97 completion.

## Final guarded formatter protocol — 2026-11-25

The [reviewed final-source checkpoint](docs/milestone-3-rust-migration.md#final-source-readiness-after-review--2026-11-25)
prepares a separate release-verification protocol at
`reports/evidence/issue115-final-release-20261125/`; **no pilot, acceptance timing
or RSS capture has started**. It preserves all original families and quality gates,
one pilot, at most two opposite-order attempts with no replacements, and fresh
five-exec/backend/probe meaningful RSS. Closed investment evidence is unchanged.

Final runtime `__init__.py` SHA-256 is
`3904b160c39d5d98889767d1d94cfcc785ba8ace12db8620f6810d3ea0a629b6`.
The active native artifact is the exact audited CPython 3.13 release-wheel member,
SHA-256 `172ed396d56d63c0847ea2d77bed3b86597c9919e7d5513cf97c66a339b96cf8`;
the separately rebuilt, byte-different develop-release artifact is retained and
does not substitute for it. The sealed protocol records both identities and its
independent hash pin. Current-source correctness, the five-version installed
matrix and offline runner safety pass; those are prerequisites, not measurements.
The earlier candidate's ratios above do not establish final guarded-dispatch
performance or shipment acceptance.

## Final guarded formatter outcome — 2026-11-25

**Final-source formatter GO**, independently replayed and raw-audited against the
unchanged protocol-v4 rules. The [authoritative outcome](docs/milestone-3-rust-migration.md#final-source-formatter-outcome--2026-11-25)
records every family, host context and retained source/artifact identity. These are
complete public `format()` final-dispatch / forced-owned ratios on identical source:

| Family | Forward | Reverse |
| --- | ---: | ---: |
| Short | 0.082809 | 0.081202 |
| Nested | 1.003905 | 0.997785 |
| Procedural | 0.989807 | 0.990580 |
| Unicode/comments | 0.987112 | 1.001825 |
| Multi-statement, all five frozen members | 0.165045 | 0.165624 |
| Wide statement, all three frozen members | 0.046953 | 0.047530 |

Both primary families exceed 20% improvement in both runs; no selected regression
exceeds 10% (worst ratio **1.007991**). All 13 cases remain, five native per run.
Controls range **0.986772–1.019530**. All **78 workers / 546 values** pass quality
requirements: minimum batch **0.498163 s**, minimum median CPU/wall **0.998691**.

Fresh five-exec/backend/probe native-inclusive median peak RSS is
**85,900 / 106,268 KiB = 0.808334** for multi-statement and
**67,176 / 124,100 KiB = 0.541305** for wide-statement. All 20 children raise their
high-water marks beyond input construction and match exact reference results.
The one-pilot/two-capture session takes **963.398 s** through first restoration;
both cleanup receipts and live CPU settings verify, with no observer errors.
Whole-worker sibling activity reaches **0.4233%**; frequency endpoints span
**2.30–4.16 GHz** and the observer throttle counter rises **64,437**. No causal
frequency/thermal/isolation conclusion follows from these observations.

This measured source has `__init__.py` SHA-256 `3904b160c39d5d98889767d1d94cfcc785ba8ace12db8620f6810d3ea0a629b6`
and audited native SHA-256 `172ed396d56d63c0847ea2d77bed3b86597c9919e7d5513cf97c66a339b96cf8`.
Raw evidence, source/native snapshots, five installed wheels, notices, independent
reader replay and sealed `analysis.json` remain locally in ignored
`reports/evidence/issue115-final-release-20261125/`. `analyze.py --verify` checks
retained hashes/raw arithmetic without new measurements. Publication is separate.
The result covers the frozen restricted flat-SELECT/reindent-uppercase bundle on
local Linux/CPython 3.13, with installed correctness separately verified across
3.10–3.14. It establishes neither general formatter acceleration, an upstream
speedup comparison, cross-machine performance, nor #97 completion.

The [complete #115 bundle (restricted)](docs/evidence-access.md#issue-115)
is now published in the private, commit-pinned evidence archive. Its 1,582 original
files include all earlier failures and final captures; oversized observer logs are
losslessly gzip-encoded with original/stored checksums. Fresh retrieval verifies
all 3,673 repository-manifest entries, and the restoration helper verifies every
original byte. See [publication details](docs/milestone-3-rust-migration.md#issue-115-evidence-publication--2026-11-25)
and [retrieval commands](benchmarks/README.md#raw-evidence-storage). Original
source/build identities and outcomes are unchanged by publication.

## Issue #113 shared token pipeline — 2026-11-25 UTC

**Inconclusive; both private prototype switches remain disabled.** The
[authoritative outcome](docs/milestone-3-rust-migration.md#issue-113-outcome--2026-11-25-utc)
records profiles, commands, archived evidence, exact measured-source/build
identity, limitations and bounded estimates. Two independent CPU-2 release runs
reuse all 13 shared cases and protocol-v4 quality checks. Ratios are complete
`parse()` candidate/forced-owned medians, including public objects and all owned
grouping, not incremental gains over the active one-token cursor:

| Family | Forward | Reverse |
| --- | ---: | ---: |
| Multi-statement | 0.797 | 0.781 |
| Wide | 0.759 | 0.748 |

All selected cases stay below the 1.10 regression bound, and all workers meet
duration/CPU quality checks. Six unchanged controls fail stability in each run
(ranges 0.727–1.175 and 0.844–1.775), blocking GO. Meaningful five-worker isolated
peak-RSS ratios are **1.00032 / 1.00673**, with exact owned/reference recursive
result digests. Public-token iteration is compatibility-checked separately;
instrumented profiles expose expensive per-pull configuration snapshots and do
not establish public-token performance acceptance. Raw evidence is published in the
private archive pinned by the [evidence index (restricted)](docs/evidence-access.md#historical-source-reports);
fresh retrieval and offline verification passed on 2026-11-25. No installed-matrix
or native parsing shipment claim follows.

These are **pre-review measurements**, on Linux x86-64 / CPython 3.13.15, Rust
1.99.1, Maturin 1.16.0 and CPU 2. The dirty source over
`e626407ea48c22a8880826b0f246bb75cc0f6b73` is captured byte-for-byte in both runs;
release-extension SHA-256 is
`5833d38130f87211c1c789837ede397d925f680bc35e60cfd228651555ba6f87`.
Review subsequently repaired punctuation state, transaction-word classifications
and private-source dispatch. The corrected build does **not** inherit these
timing/RSS checks. No additional timing runs were taken after the stopping boundary.

| Other pre-review family | Forward | Reverse |
| --- | ---: | ---: |
| Short | 0.642 | 0.879 |
| Nested | 0.828 | 0.771 |
| Procedural | 0.710 | 0.931 |
| Unicode/comments | 0.925 | 0.896 |

All 78 workers pass duration/CPU checks (minimum batch **0.3657 s**, minimum median
CPU/wall **0.9970**); maximum individual candidate/owned ratio is **0.979**.
Instrumented public-token candidate/owned profile ratios of **1.40–4.54** expose
configuration-check overhead; they are not uninstrumented acceptance timings.
Five isolated workers per backend/input plus a separate reference worker retain
identical recursive result digests and raised high-water marks. The
[archived outcome (restricted)](docs/evidence-access.md#issue-113)
lists the original profiles, both timing/source-snapshot directories, decision,
memory and failed-attempt summaries. The
[review-fix receipt (restricted)](docs/evidence-access.md#issue-113)
records corrected-build checks separately. All 298 original files are byte-identical
in the 302-file bundle; retrieval verifies the complete 2,059-file repository
inventory. See the [retrieval recipe](benchmarks/README.md#raw-evidence-storage).

## Controlled timing and 14-pass kernel — 2026-11-18

The [bounded extension](docs/milestone-3-rust-migration.md#extension-outcome--2026-11-18)
uses fresh interleaved workers, seven normalized complete-call batches, automatic
GC enabled, source snapshots, CPU/wall observations and unchanged frozen families.
The invalid-duration v1 attempts and the one calibration repair are retained.

New controlled captures use protocol v4 and the single
[`m3-controlled-timing-dependencies.json`](benchmarks/m3-controlled-timing-dependencies.json)
inventory. It drives repository fingerprints, required source snapshots and
decision validation, including native/owned sources, build inputs, frozen
workloads and SQL sources, the structural comparator, and capture helpers. The
manifest itself is retained and verified. Reference/tool identities record the
pinned sqlparse sources, Python, rustc, maturin and extension hash with stable
logical names; machine-local absolute paths are not used as dependency identities.
V1–v3 captures and recorded outcomes remain historical and unchanged; the v4
reader will not upgrade them into fresh acceptance.
Focused verification passed with
`.venv/bin/python scripts/dev.py native-test tests/test_m3_controlled_timing.py -q`
(21 passed). `.venv/bin/python scripts/dev.py check` passed **1,151 Python
tests**, **17 Rust tests**, and strict native split acceptance **12/12**. No new
acceptance timing was run for this provenance change.

| Measured prototype / family | First run | Second run | Timing decision |
| --- | ---: | ---: | --- |
| 14-pass grouping kernel / multi | 0.644 | 0.641 | Numeric gain passes |
| 14-pass grouping kernel / wide | 0.560 | 0.558 | Inconclusive: one short worker CPU/wall 0.944767 < 0.95 |
| Formatting / multi | 0.163 | 0.153 | Numeric gain passes |
| Formatting / wide | 0.046 | 0.046 | Inconclusive: unchanged controls drift |

Kernel controls all stay within reciprocal 1.10 bounds and every candidate case
is faster than its owned-grouping control. Meaningful isolated kernel RSS ratios
are **1.0008 / 1.0049**. Formatting v2 controls still reach **1.300**, **0.778**
and **1.263** on selected cases; numerical gains cannot override those failures.
Both candidates remain disabled. The [verified index (restricted)](docs/evidence-access.md#pr-107)
links per-run samples, exact source snapshots, commands, diagnostics, timing/RSS
decisions and final installed compatibility. Compatibility repairs followed the
measurements; these ratios describe the recorded prototype, not fresh acceptance
of the latest corrected source. No gate was waived and no favorable extra repeat
was used to declare GO.

## Milestone 3 integrated follow-through — 2026-11-17

The [combined milestone outcome](docs/milestone-3-rust-migration.md#follow-through-outcomes-and-stopping-decision)
and [raw evidence index (restricted)](docs/evidence-access.md#pr-107) record the
predeclared repeats on Linux/CPython 3.13.15, pinned to CPU 2, release builds.
Ratios below are candidate/owned complete-call medians; families/cases are unchanged.

| Candidate / family | First run | Second run | Outcome |
| --- | ---: | ---: | --- |
| Active A / wide | 0.829 | 0.732 | Gain does not repeat at ≤ 0.80 |
| Active A / nested | 0.777 | 0.764 | Gain passes |
| Renewed B / multi | 0.167 | 0.181 | Numeric gain passes |
| Renewed B / wide | 0.045 | 0.044 | Inconclusive: independent owned-control drift |
| Cohesive C planner / multi | 0.864 | 0.874 | Fails required ≤ 0.80 |
| Cohesive C planner / wide | 0.683 | 0.646 | No-go overall; regression families also fail |

A's isolated peak-RSS ratios are **1.0195 / 1.0195**; C's are **0.999 / 1.000**
on meaningful large inputs. B's second owned controls reach **1.165** short,
**0.613** nested and **0.546** procedural, blocking a passing repeat despite
numeric candidate thresholds passing. All individual samples, routes, controls,
profiles, memory observations, failed attempts and fingerprints are retained.
No additional favorable repeats replace these outcomes. B and both C experiments
remain disabled. The [installed matrix (restricted)](docs/evidence-access.md#pr-107)
proves bounded hybrid compatibility on CPython 3.10–3.14, not performance or full
native processing. **Milestone 3 remains partial/blocked.** The original A GO below
retains its historical source/build identity; the new repeat does not reconfirm it.

## Milestone 3-A: resumable native token delivery — 2026-11-17

**Decision: GO for a bounded hybrid parse/parsestream slice.** The default
dispatcher now uses a resumable Rust token cursor for exact `str` inputs with no
encoding and the pristine default lexer. Native scanning feeds Python token-type
mapping, `StatementSplitter`, grouping and Python-owned mutable trees. Unsupported
input/configuration routes remain owned. This is not fully native parsing or
Milestone 3 completion.

The candidate was selected before implementation to avoid the rejected eager
token-pair bridge. It retains the input and advances one token per request; after
the splitter yields a statement, the resumed cursor observes live lexer changes
before requesting more tokens. The correctness preflight reuses all five
[issue #77 workloads (restricted)](docs/evidence-access.md#historical-source-reports) and compares
complete recursive trees and actual stage routes with sqlparse 0.6.1.

Each timing run uses three fresh worker processes per backend and case, two warmups
and seven complete `fast_sqlparse.parse()` samples per worker; an unchanged owned
control is alternated with the candidate. Candidate/owned ratios below 1.0 are
faster. Final enabled-source release runs 7 and 8 report:

| Family | Run 7 | Run 8 |
| --- | ---: | ---: |
| Short | 0.955 | 0.866 |
| Unicode | 0.943 | 0.902 |
| Multi-statement | 0.871 | 0.944 |
| Wide | 0.741 | 0.759 |
| Nested | 0.754 | 0.787 |

Wide and nested each clear the 0.80 gate in both separate final-source runs. Run 7
controls are stable for these families (1.017 wide, 1.000 nested); run 8 controls
are 1.075 wide and 1.101 nested, with the latter showing modest control drift.
All selected candidate/owned ratios are below 1.0, so none exceeds the 1.10
slowdown limit. Earlier reports 3–6 retain variability from the preceding source
revision, including a missed nested threshold and an unstable control. Small-family
effects are not generalized into a universal speedup claim.

After runs 7 and 8, route-report construction was centralized and the shared D
route diagnostic was integrated with the selected M3-A path. These diagnostic
changes did not alter the timed public parse path. The reports retain the exact
source fingerprints used for each measurement.

Three isolated fresh-process memory probes per backend parse the same
4,917,600-byte input containing 600 statements, each with 400 string-valued
columns. Candidate/owned median peak-RSS ratios were **1.021–1.022**, well within
the 1.20 gate. Exact routes, per-worker samples, controls, tree hashes, commands,
source/build fingerprints and environment provenance are retained in
[run 7 (restricted)](docs/evidence-access.md#historical-source-reports) and
[run 8 (restricted)](docs/evidence-access.md#historical-source-reports). Earlier runs 1–6
remain retained as candidate development evidence.

To reproduce, build release and use a **fresh output path** for each separate run:

```bash
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_a_token_delivery \
  --run-id repro-1 --output /path/to/work/m3-a-token-delivery-repro-1.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.m3_a_token_delivery \
  --run-id repro-2 --output /path/to/work/m3-a-token-delivery-repro-2.json
```

The harness checks owned and candidate outputs against the pinned reference before
timing; it includes dispatch, token mapping, Python allocation and tree creation.
Memory workers run in fresh processes and include native allocations in Linux
`VmHWM`. Serialize these measurements with sibling benchmark work on the same
host. See the [combined milestone outcome](docs/milestone-3-rust-migration.md#a-investigation-outcome--2026-11-17)
for compatibility checks, exact remaining boundaries and the production estimate.

## Rust complexity refactor — 2026-11-16

The [assessment](docs/rust-complexity-refactor.md#performance-assessment) and
[raw evidence](benchmarks/rust-complexity-20261116/README.md) compare release
baseline `f529822` with the private scanner/phrase/numeric/splitter refactor on
Linux x86-64 / CPython 3.12.14 / Rust 1.99.1 / sqlparse 0.6.1. All twelve frozen
batches and six short inputs were measured at public and direct-binding seams
with six processes, five values, one warmup and 0.05-second minimum sampling.
The initial baseline timed out; its completed entries and the separate remaining
run are retained alongside all candidate runs and warnings.

Initial public mean ratios span **0.849–1.036** and direct ratios **0.839–0.998**
(candidate/baseline; lower is faster). The three public means above baseline were
not statistically significant and reversed in the matched repeat. No reproducible
public/direct regression beyond observed variation was found. Pyperf instability
and unchanged Python-control drift remain: this is a local regression diagnostic,
not a blanket gain or new full reference/native acceptance aggregate.

Both release scaling reports pass all 160 paired exact output/route checks and
32 token comparisons. Native median timing ratios across 32 shapes span
0.819–1.097; the largest ratio is the smallest statement shape and does not
increase at larger sizes. Process peak-RSS median ratios are about 0.997–1.002;
these include the import baseline and untimed route check. See the assessment
for every workload ratio, limitations and exact reproduction commands.

## Milestone 3-B bounded formatting candidate — 2026-11-15

The profile-selected Rust flat-`SELECT` formatting candidate is **inconclusive and
parked**; public `format()` keeps the owned Python route by default. The frozen
[workload definition](benchmarks/m3-b-formatting-workloads-20261114.json) fixes the
`reindent=True, keyword_case='upper'` primary families and comparison bundles before
candidate timing. The [release preflight (restricted)](docs/evidence-access.md#historical-source-reports)
matched 39/39 selected option/case results; five of 13 primary cases and both memory
probes routed natively, while all other selected cases used the owned route.

Candidate/owned family ratios below 1.0 are faster. The two final release runs passed
both primary gain targets (at most 0.80), but the nested, procedural, and
Unicode/comments regression families exceeded 1.10 in separate runs, so the candidate
does not clear the complete investment gate.

| Frozen family | Run 9 | Run 10 | Gate |
| --- | ---: | ---: | --- |
| Multi-statement | 0.177 | 0.179 | Pass: ≤ 0.80 |
| Wide statement | 0.048 | 0.049 | Pass: ≤ 0.80 |
| Short | 0.094 | 0.082 | Pass: ≤ 1.10 |
| Nested | 1.116 | 1.568 | Fail: > 1.10 |
| Procedural | 0.829 | 2.147 | Fail: > 1.10 |
| Unicode/comments | 0.926 | 1.330 | Fail: > 1.10 |

Large isolated-process memory calls raised the high-water mark. Candidate/owned median
peak RSS ratios were **0.791** for multi-statement and **0.546** for wide input; the
paired [owned (restricted)](docs/evidence-access.md#historical-source-reports) and
[candidate (restricted)](docs/evidence-access.md#historical-source-reports) reports
retain all five fresh-process samples. See the [combined Milestone 3 plan](docs/milestone-3-rust-migration.md#b-investigation-outcome--2026-11-15)
for the decision, route limits, focused checks, and bounded follow-through estimate.

## Milestone 3-C native grouping candidate — 2026-11-17

The Rust `group_identifier_list` experiment preserves Python-owned public trees
and is disabled by default. The frozen [workload manifest](benchmarks/m3-c-grouping-workloads-20261117.json)
reuses M3-B SQL inputs. The [owned profile (restricted)](docs/evidence-access.md#historical-source-reports)
measured the candidate pass at 6.5% of inclusive grouping time on the wide family
and 6.1% on multi-statement input. The [candidate preflight (restricted)](docs/evidence-access.md#historical-source-reports)
matched reference trees and parent links for all 13 timing cases, with native
candidate routing for each parsed statement.

| Frozen family | Run 5 | Run 6 | Required candidate/owned ratio |
| --- | ---: | ---: | ---: |
| Multi-statement | 1.065 | 1.055 | ≤ 0.80 |
| Wide statement | 1.004 | 0.979 | ≤ 0.80 |

The candidate remained near parity, failed the complete-call gain gate, and the
procedural regression family reached 1.115 in run 5; decision: **no-go, parked**.
Both corrected isolated-process memory probes raised
process high-water marks; candidate/owned median RSS ratios were **1.001** for
multi-statement and **1.003** for wide input. The [run 5 owned (restricted)](docs/evidence-access.md#historical-source-reports),
[run 5 candidate (restricted)](docs/evidence-access.md#historical-source-reports),
[run 6 candidate (restricted)](docs/evidence-access.md#historical-source-reports), [run 6 owned (restricted)](docs/evidence-access.md#historical-source-reports),
[final decision (restricted)](docs/evidence-access.md#historical-source-reports), and
[memory report (restricted)](docs/evidence-access.md#historical-source-reports) retain per-case samples,
routes, source/build/environment fingerprints and verification outcomes. The
[combined milestone plan](docs/milestone-3-rust-migration.md#c-investigation-outcome--2026-11-17)
records the exact commands, direct-pass compatibility coverage and scope limits.
The v1/v2 memory pilot reports are retained but excluded: their input preparation
or parent preflight had already raised the high-water baseline before the child calls.

## Issue #77: owned parsing bridge investigation — 2026-11-14

The [bounded parsing investigation](docs/issue-77-parsing-investigation.md)
measured a native-token/owned-tree prototype on five complete-call workloads,
with a repeated unchanged control and isolated process RSS. Wide median timing
improved by 27–28% in three runs; nested improved by 18–22%. A lazy lexer-state
witness fails for the tested shared interface. **No-go for this prototype**;
neither production parse acceleration nor precise incremental memory is claimed.
The report links all samples, provenance, reproduction commands and limitations.

## Milestone 3-D parse memory diagnostics — 2026-11-17

The [fresh parse-memory report (restricted)](docs/evidence-access.md#historical-source-reports)
extends the frozen M3-B memory inputs to complete `parse()` calls. Each backend
and owned control ran in five fresh processes per case; all outputs matched the
sqlparse 0.6.1 recursive-tree digest, parent links remained valid, and every large
call raised the process high-water mark. The development extension was used on
Linux x86-64 / CPython 3.13.15. Candidate/owned median peak-RSS ratios were
**1.016** for 1,200 long-name statements (19.7 MB input) and **1.003** for the
600-column long-name statement (9.8 MB input); owned-control/owned ratios were
**1.000** and **1.000** respectively.

These are isolated native-inclusive `VmHWM` diagnostics, not performance acceptance:
the eager-token candidate still fails the lazy-configuration witness, and the report
does not evaluate the investment gate. Reproduce to a fresh path (the report retains
the exact original command):

```bash
FAST_SQLPARSE_BUILD_PROFILE=dev .venv/bin/python -m benchmarks.m3_acceptance \
  --mode parse-memory --repeat 5 \
  --output /path/to/work/m3-d-parsing-memory-replay.json
```

## Issue #78: ordered native word-prefix investigation — 2026-11-12

**Decision: leave the scanner unchanged.** A first-byte ASCII rejection in
`word_starts_with` produced lower sample means, but all selected pyperf series
warned of instability or insufficient samples, including after CPU pinning. The
unchanged configuration-snapshot comparator also shifted between runs. These
results do not establish a gain attributable to the candidate. The exact
[candidate patch](benchmarks/issue-78-candidate.patch) is retained for a future
controlled comparison; non-ASCII leading characters use the original matcher.

Baseline was clean source revision `0f0f4a5cdc524b3f985ca5a2e032d6f15f7e5612`,
which already contains the scanner refactor mentioned in the issue. Release
builds used CPython 3.13.15, sqlparse 0.6.1, rustc 1.99.1, Linux 7.0 x86-64,
Intel i7-10875H, pyperf 2.10.0. The timing files include source, native-extension,
wrapper, harness and frozen-manifest hashes and machine metadata; their dirty
flag may change during a run because pyperf creates the output file. The
candidate's only native-source change is the retained patch. Both builds passed
all 12 frozen exact token/split and actual-native-route checks before timing.

### Sampling

`perf stat true` reported hardware cycles as `<not supported>`. GDB 17.1
sampled leaf frames on repeated **direct native binding** calls at 5 ms
`ITIMER_REAL` intervals. `matched_word_end` / `scan` appeared in 116 / 65 of
300 stops for `SELECT 1;`, 67 / 46 of 150 for frozen `join_1000`, and 55 / 32
of 150 for frozen `procedural_1000`. The two frozen profiles ran concurrently.
The repeated binding includes Python result allocation and binding, but excludes
the public wrapper's lexer-configuration gate. Timer periodicity, GDB stops,
concurrent activity, compiler inlining and symbol resolution limit attribution;
these are sample frequencies, not CPU-time percentages or full-call profiles.

The exact short-case command was:

```bash
gdb -q --batch -ex 'set pagination off' -ex 'set debuginfod enabled off' -ex 'handle SIGALRM noprint nopass stop' -ex run -ex 'python exec("from collections import Counter\nc=Counter()\nfor i in range(300):\n f=gdb.newest_frame(); c[f.name() or \"<unknown>\"]+=1\n if i<299: gdb.execute(\"continue\", to_string=True)\nprint(c.most_common(20))")' --args .venv/bin/python -c 'import signal; import fast_sqlparse; signal.setitimer(signal.ITIMER_REAL, 0.005, 0.005); f=fast_sqlparse._native.split_if_supported; exec("while True: f(\"SELECT 1;\", False)")'
```

For each frozen profile, use the same GDB settings with 150 samples and
`c[gdb.newest_frame().name() or "<unknown>"]+=1`; the inferior command was:

```bash
.venv/bin/python -c 'import signal,fast_sqlparse; from benchmarks.corpus import load_case,load_manifest; case=next(c for c in load_manifest()["cases"] if c["id"]=="join_1000"); sql=load_case(case)[0]; f=fast_sqlparse._native.split_if_supported; signal.setitimer(signal.ITIMER_REAL,0.005,0.005); exec("while True: f(sql,False)")'
```

The other run substituted `procedural_1000`. Reproduce the sampling with GDB
driving the inferior, not by running that infinite-loop command alone.

### Timing and verification

After `uv sync --locked --no-install-project` and
`.venv/bin/maturin develop --locked --release`, the exact unpinned baseline
command was:

```bash
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.acceptance strict --output /path/to/work/issue78-baseline-strict.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.dispatch_profile --case short_simple --case simple_1000 --case join_1000 --case procedural_1000 --processes 4 --values 3 --warmups 1 --min-time 0.05 -o benchmarks/issue-78-prefix-before.json
```

After applying the candidate and passing focused, full-gate, release extended
and strict checks, the identical timing command wrote
[`issue-78-prefix-candidate.json` (restricted)](docs/evidence-access.md#historical-source-reports).
The longer candidate run used the same case list with `--affinity 3 --processes
12 --values 5 --warmups 2 --min-time 0.05` and wrote
[`issue-78-prefix-candidate-pinned.json` (restricted)](docs/evidence-access.md#historical-source-reports).
The candidate was then removed, release rebuilt and strict rerun, and the same
pinned command wrote [`issue-78-prefix-before-pinned.json` (restricted)](docs/evidence-access.md#historical-source-reports).
The [unpinned baseline (restricted)](docs/evidence-access.md#historical-source-reports) and all four raw
files retain pyperf values and metadata; `.venv/bin/python -m pyperf metadata <file>`
reproduces warnings and `.venv/bin/python -m pyperf compare_to <before> <candidate>`
compares the measurements. Runs were sequential, not randomized or interleaved.

| Pinned case | Public baseline | Public candidate | Direct baseline | Direct candidate |
| --- | ---: | ---: | ---: | ---: |
| short_simple | 23.4 ± 0.5 µs | 23.2 ± 0.7 µs | 1.81 ± 0.21 µs | 1.20 ± 0.03 µs |
| simple_1000 | 4.39 ± 0.18 ms | 3.40 ± 0.52 ms | 4.64 ± 0.62 ms | 3.49 ± 0.57 ms |
| join_1000 | 9.25 ± 0.36 ms | 6.05 ± 0.43 ms | 8.94 ± 0.22 ms | 6.01 ± 0.31 ms |
| procedural_1000 | 40.3 ± 9.3 ms | 28.4 ± 1.5 ms | 37.7 ± 1.5 ms | 27.4 ± 2.1 ms |

Values are means ± standard deviation, not accepted gains. Pinned direct simple
had 13–16% standard deviation; baseline public procedural had 23%, and other
measurements warned that samples could not establish less than 1% variation.
The unchanged snapshot comparator was 20.5 ± 0.5 µs baseline and 22.4 ± 1.8 µs
candidate. The public short comparison was not significant by pyperf. This is a
selected diagnostic subset, **not** the 12-case performance acceptance aggregate.
No fresh full performance or cross-platform acceptance is claimed.

Candidate checks: `.venv/bin/python scripts/dev.py native-test tests/test_tokenizer.py -q`
(67 passed); `.venv/bin/python scripts/dev.py check` (855 pytest and 17 Rust
tests passed, strict 12/12); release `FAST_SQLPARSE_BUILD_PROFILE=release
.venv/bin/python -m benchmarks.extended_verification` (2,048 exact tokens,
4,096 exact native splits, 256 concurrent native calls, four intended fallback
checks); release strict 12/12. The retained focused differential expands
observed coverage independently of the reverted candidate.

## Milestone 2 final release split measurement — 2026-11-11

The final-release candidate passed release-build strict correctness before
timing: all 12 frozen batches had exact token and split results, native routing,
zero fallback and zero mismatches. The timed run used the complete frozen
collection and all 24 reference/native public-call measurements on Linux x86-64,
CPython 3.12.14, Intel Core i7-10875H, Rust 1.99.1, sqlparse 0.6.1 and source
revision `0096f5d6a9bbbca322e81150d077720418524624`. The extension was built in
release profile. The corpus integrity check passed.

The README's higher-sampling invocation (`--processes 30 --values 5 --warmups 2
--min-time 0.5`) was attempted twice. The first run stopped at the 40-minute
execution limit after eight of 24 measurements; the second stopped at the
two-hour limit after 19 measurements. Neither partial run is aggregate evidence.
The complete run used reduced sampling to finish all cases:

```bash
.venv/bin/python scripts/dev.py check
.venv/bin/maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.acceptance strict --output /path/to/work/m2-release-strict.json
FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/python -m benchmarks.acceptance_timing --processes 6 --values 3 --warmups 1 --min-time 0.05 -o /path/to/work/m2-acceptance-timings-reduced.json
.venv/bin/python -m benchmarks.acceptance aggregate /path/to/work/m2-acceptance-timings-reduced.json
.venv/bin/python -m pyperf stats /path/to/work/m2-acceptance-timings-reduced.json
```

| Frozen batch | Reference mean | Native mean | Ratio |
| --- | ---: | ---: | ---: |
| simple_1000 | 127 ms | 4.53 ms | 28.12× |
| simple_10000 | 1.319 s | 47.2 ms | 27.93× |
| join_1000 | 318 ms | 9.27 ms | 34.30× |
| join_10000 | 3.303 s | 101.8 ms | 32.46× |
| subquery_1000 | 349 ms | 12.8 ms | 27.30× |
| subquery_10000 | 3.279 s | 119.1 ms | 27.52× |
| comments_1000 | 191 ms | 7.45 ms | 25.67× |
| comments_10000 | 1.915 s | 77.3 ms | 24.78× |
| unicode_1000 | 134 ms | 4.67 ms | 28.70× |
| unicode_10000 | 1.423 s | 52.1 ms | 27.35× |
| procedural_1000 | 1.092 s | 39.0 ms | 27.97× |
| procedural_10000 | 11.939 s | 648.9 ms | 18.40× |

The equally weighted geometric mean is **27.27×**, numerically above the 3×
criterion. The [retained raw pyperf file (restricted)](docs/evidence-access.md#historical-source-reports) has SHA-256
`dab0df50764c2f315a6a7d45021111b3fee18d664cbf764cd90ae3ee41e55b2f` and was
copied byte-for-byte from `/path/to/work/m2-acceptance-timings-reduced.json`.
The aggregate recorded release extension SHA-256
`9d415a4cfe936d917354bdcc6c3e19cca1af1b5bc3a5cb3fa963c52a888b4701`, native
source SHA-256 `087cc35a6add238b3349919402744606e7fa7f462fbc8cd7ca2971cb5068c2a1`,
wrapper SHA-256 `ff43f7061767eec6cacd0df979333d2d9bed9b1b60d72380ec4534c9be5e5e0d`,
and timing harness SHA-256
`13602a79c8c605ea84fcc134ba1d3165db5f0225b3cf57bba81b24dbbd73cca7`.

All 24 measurements emitted pyperf instability warnings, primarily that the
reduced sample set could not establish less than 1% variation; observed standard
deviations reached 18% on comments_1000 and 12% on procedural_10000. The same
pyperf instability warning appeared for each measurement reached by the two
higher-sampling attempts. The ratios are far above the threshold, but this is
lower-sampling, host-noisy evidence and does not establish a stable high-precision
estimate. The maintainer accepted the complete 12-batch result on 2026-11-11 as
meeting the numeric 3× criterion; the instability warnings remain part of the
reported result. See the [S15 acceptance report](docs/successor-s15-acceptance.md).
This run reports no performance shortfall or newly identified optimization target.

## S8 owned formatting diagnostic

The [S8 review follow-up](docs/successor-s8-formatting.md#review-follow-up-process-specific-timing-and-rss)
records paired timings and Linux per-exec peak RSS for wide, deep and
multi-statement `reindent` workloads on CPython 3.13.15, with matching output
hashes and [raw samples (restricted)](docs/evidence-access.md#historical-source-reports).
Three samples per route are insufficient to establish a performance advantage;
peak RSS includes imports and warmup and is not incremental allocation. Reproduce
using `.venv/bin/python -m benchmarks.successor_formatting_scaling --output
/path/to/work/s8-formatting-rss-new.json` with a fresh path.

## Short scanner refactor profile — 2026-11-06

This is a local diagnostic of `SELECT 1;`, not a performance acceptance run.
The original scanner was built from clean revision `91846753c3f0` in an
isolated checkout; the refactor was built from that revision with the `src/lib.rs`
working-tree changes. Both used release extensions, CPython 3.12.14, Rust
1.99.1, sqlparse 0.6.1 and pyperf 2.10.0 on Linux x86-64 and an Intel i7-10875H.
Both passed all 12 frozen strict token/split checks with native routing: the
original release build before timing, and the refactor's dev build before timing
and release build afterwards. Both also returned the expected short-input split,
native route and reference-equal tokens.

The focused dispatch profile used `--case short_simple --processes 8 --values 5
--warmups 2 --min-time 0.1 --affinity 6` in sequential runs, before then after.
CPU 6 used the powersave governor with turbo enabled; ASLR was enabled and no CPU
was isolated. Direct PyO3 split means were **1.90 ± 0.10 µs before** and
**1.81 ± 0.29 µs after** (40 values each). The medians were 1.89 and 1.70 µs;
the latter had eight high outliers. Pyperf marked both samples unstable and its
`compare_to` hid the direct binding comparison as not significant. Thus neither
the earlier apparent slowdown nor a speedup is established. Public-call means
were 26.7 ± 1.6 and 26.3 ± 1.4 µs, also unstable; the separate configuration
snapshot means were 23.7 ± 2.6 and 22.8 ± 2.1 µs. These independent measurements
are not an exact decomposition of a single call.

Linux perf events were unavailable because `perf_event_paranoid` was 4. Instead,
GDB 17.1 periodically stopped each release process with a 3 ms `SIGALRM` while
it repeatedly called the direct native binding on the same input. Of 1,000 leaf
samples, `matched_word_end` accounted for **342 before / 348 after**, and `scan`
for **222 / 219**; inclusive stacks containing `scan` accounted for **738 / 759**.
Other observed leaves included the PyO3 split wrapper (73 / 53), keyword table
classification (31 / 34), and delimiter indexing (21 / 23). Counts include
Python-loop and binding activity and inclusive counts overlap; GDB stop overhead,
periodic sampling, optimized inlining and incomplete symbols limit attribution.
They are diagnostic sample frequencies, not exact CPU-time percentages or proof
that the refactor caused a change.

The strongest native opportunity is to reduce repeated ordered word/phrase prefix
checks in `matched_word_end`. A candidate is an ASCII first-character prefilter
or prefix-grouped phrase dispatch, retaining reference first-match order and the
special Unicode case folds. The separate public-call snapshot measurement suggests
a larger short-input cost, but any change there must preserve detection of lexer
configuration and same-size keyword-value mutations. Neither candidate has been
implemented or benchmarked here.

Reproduction commands, run from each prepared checkout with distinct output paths:

```bash
uv run --locked --no-sync maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.acceptance strict
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.dispatch_profile --case short_simple --processes 8 --values 5 --warmups 2 --min-time 0.1 --affinity 6 -o /path/to/work/scan-after-focused.json
uv run --locked --no-sync python -m pyperf compare_to /path/to/work/scan-before-focused.json /path/to/work/scan-after-focused.json --table
uv run --locked --no-sync python -m pyperf stats --bench native_binding_short_simple /path/to/work/scan-after-focused.json
```

The original run used the same dispatch command with output
`/path/to/work/scan-before-focused.json`. Temporary local evidence includes those
two pyperf files, `/path/to/work/scan-profile-workload.py`,
`/path/to/work/scan-sampling.gdb`, and `scan-gdb-{original,refactor}.log` in the
same directory; these paths are not permanent project artifacts. The pyperf files
record source/extension/harness hashes and actual interpreter and extension paths.

The [issue #51 parsing bridge experiment](docs/parsing-bridge-feasibility.md)
records exploratory release-build parse, token conversion, allocation and memory
measurements with [raw runs](benchmarks/issue-51/). These compare reference-backed
experimental routes and are not Milestone 1 or successor performance acceptance.

## Milestone 2 reference formatting feasibility

[Issue #52](docs/issue-52-formatting-feasibility.md) records exact reference
output/failure witnesses, end-to-end time and Linux peak-RSS samples for lexical
and grouped formatting workflows, plus a limited cProfile breakdown. These are
sqlparse 0.6.1 reference-only results, not successor performance or split evidence.
The [raw report (restricted)](docs/evidence-access.md#historical-source-reports) retains every run.
The [follow-up (restricted)](docs/evidence-access.md#historical-source-reports) adds
sized single-statement trees and their grouping-limit failure witness.

Latest evidence: the [issue #21 assessment](docs/milestone-1-assessment.md)
records the complete local 0.6.1 run, 26.572× aggregate, separately measured
latency/tokenizer/native costs, scaling, memory and wheel smoke. The versioned
raw reports are under [`benchmarks/issue-21/`](benchmarks/issue-21/README.md);
the issue-20 0.6.0 run below remains historical evidence and is not relabeled.

The [0.6.1 migration](docs/sqlparse-0.6.1-migration.md) passes strict native
correctness and separately retains [scaling/RSS diagnostics (restricted)](docs/evidence-access.md#historical-source-reports).
Across 320 isolated-process records, all 160 paired outputs/routes and 32 canonical
token comparisons pass. Largest adjacent-size median-time ratios range from
1.032–1.722 native and 1.069–2.171 reference across the eight sampled families.
Native lifetime peak RSS is 39.76–40.31 MiB versus 22.74–30.43 MiB reference;
this includes interpreter/import baselines and the second routing-diagnostic call.
These local diagnostic runs overlapped other verification work and are not
controlled end-to-end speedup measurements. No 0.6.1 performance acceptance claim
is made. Reproduce the table with `uv run --locked --no-sync python
benchmarks/issue-29/summarize_resources.py`.

## Frozen complete collection — 2026-11-01

The six-family, 12-batch Milestone 1 acceptance workload is now frozen, with exact
sqlparse 0.6.0 outputs, input/output hashes, options, byte counts, and separate
repetition/statement/semicolon counts. See the
[corpus inventory and initial gaps](benchmarks/acceptance-data/README.md) and
[reproduction commands](benchmarks/README.md#frozen-acceptance-collection-v1).

The issue #13 development build now matches **12/12** frozen batch token streams
and split outputs, with **10 native / 2 fallback** routes; both comment batches
route natively. The bounded 448-case verification run matches all tokens and
splits, with **384 native / 64 fallback** routes. The 2 frozen fallback cases
are the procedural family. No new native timing run was performed, so the
previously measured six-case speedup and the full 12-case 3× criterion are not
updated by this compatibility result.

The release-extension baseline matches all 12 public split outputs: **8 native
routes, 4 fallback routes**. Exact tokens match 8/12 batches. The strict check
fails both subquery batches for lexical differences and both comment/procedural
batch sizes for fallback (procedural tokens also differ). The new timing command
refuses this incomplete run; no full acceptance ratios or aggregate are claimed.
The required final aggregate remains the equally weighted geometric mean of all
12 complete-public-call reference/native ratios, with no excluded families.

The historical inputs and results below are preserved. The old harness remains
`benchmarks/split.py`; use `python -m benchmarks.acceptance_timing` for future full
acceptance measurements. The native implementation was unchanged during freezing.

## Current measured subset — 2026-10-31

Historical checkpoint: "current" below refers to 2026-10-31 and its recorded
source, not the accepted successor or today's implementation.

Command supplied by the user:

```bash
uv run python benchmarks/split.py --processes 30 --values 5 --warmups 2 --min-time 0.5 -o benchmarks/split-stable.json
```

The local artifact records an Intel Core i7-10875H @ 2.30 GHz (16 logical CPUs), Linux x86-64, CPython 3.12.14, and pyperf 2.10.0, with the performance CPU governor and turbo disabled. The benchmarked extension's exact Rust compiler/build profile was not established by this assessment; include that provenance in the final acceptance run. The artifact is currently untracked.

The harness compares complete public calls, including dispatch and binding overhead, after asserting output equality. It requires actual native routing for simple, join, and Unicode cases. It permits comment fallback and omits native timing when fallback is selected. Nested-subquery and procedural families are absent from this run.

| Family | Script repetitions | Reference mean ± std dev | Native mean ± std dev | Speedup |
| --- | ---: | ---: | ---: | ---: |
| Simple | 1,000 | 201 ± 4 ms | 26.2 ± 0.3 ms | 7.67× |
| Simple | 10,000 | 2.01 ± 0.05 s | 261 ± 3 ms | 7.70× |
| Join | 1,000 | 467 ± 5 ms | 55.1 ± 0.4 ms | 8.48× |
| Join | 10,000 | 4.74 ± 0.04 s | 556 ± 5 ms | 8.53× |
| Unicode | 1,000 | 208 ± 3 ms | 29.5 ± 0.5 ms | 7.05× |
| Unicode | 10,000 | 2.08 ± 0.04 s | 300 ± 6 ms | 6.93× |

The geometric mean across these six ratios is approximately **7.70×**, calculated from the rounded reported means. This exceeds 3× on the measured native subset; it is not the complete acceptance aggregate. Scaling from 1,000 to 10,000 repetitions is approximately linear for these families.

### Short-input latency

| Family | Reference | Native public call | Speedup |
| --- | ---: | ---: | ---: |
| Simple | 202 ± 7 µs | 198 ± 5 µs | 1.02× |
| Join | 471 ± 18 µs | 227 ± 3 µs | 2.07× |
| Unicode | 210 ± 5 µs | 206 ± 5 µs | 1.02× |

Simple and Unicode single-input results are near parity given the variation. Several measurements carry pyperf's warning that samples do not establish less than 1% variation at its requested confidence. Do not treat the 1.02× ratios as established wins or describe the artifact as fully stable merely because of its filename.

### Comments and memory

The earlier comment timings (182 ± 4 µs, 164 ± 2 ms, and 1.64 ± 0.02 s at 1, 1,000, and 10,000 repetitions) measured only the reference path. Comments now route natively after token and split parity passed, but no native comment speedup or wrapper-fallback overhead was measured.

The historical artifact includes process RSS metadata, but does not establish a controlled reference-versus-native allocation comparison. The isolated-process comparison is now recorded under issue #17 below. Current code-visible costs include full lexer snapshots, repeated Python input scans, token-span materialization, uppercase/string allocations, and GIL retention; their relative contribution has not been established by a current end-to-end profile.

## Adversarial scaling and isolated process RSS — issue #17

The isolated-process harness is `benchmarks/scaling_memory.py`; reproduction and
interpretation details are in the [scaling/RSS instructions](benchmarks/README.md#adversarial-scaling-and-isolated-memory).
The complete paired measurements are checked in as
[`issue-17-scaling-memory.json` (restricted)](docs/evidence-access.md#historical-source-reports), with
the exact 5,000-tuple upstream-shape case in
[`issue-17-upstream-pathology.json` (restricted)](docs/evidence-access.md#historical-source-reports).

### Commands and environment

```bash
uv sync --locked --no-install-project
uv run --locked --no-sync maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -c "import fast_sqlparse, fast_sqlparse._native as n, sqlparse; print('wrapper=', fast_sqlparse.__file__); print('extension=', n.__file__); print('sqlparse=', sqlparse.__version__); print(fast_sqlparse._split_with_backend('SELECT 1;', None, False))"
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.scaling_memory --backend both --repeat 5 --timeout 30 --quiet --output benchmarks/issue-17-scaling-memory.json
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.scaling_memory --family upstream-tuples --sizes 5000 --backend both --repeat 5 --timeout 30 --quiet --output benchmarks/issue-17-upstream-pathology.json
```

Environment: Intel Core i7-10875H @ 2.30GHz (8 cores / 16 threads), x86_64,
Linux 7.0.0-42-generic with glibc 2.43; CPython 3.12.14; Rust 1.99.1;
uv 0.12.5; maturin 1.16.0; sqlparse 0.6.0; release extension. The records
include platform, source revision `2feb34f`, extension, native-source, and
benchmark-harness SHA-256 values, and build profile; `working_tree_dirty: true`
records the in-progress benchmark/evidence edits made from that baseline. Fresh child
processes independently ran every backend/case. The standard collection is 8
deterministic families × 4 input sizes (1,000 / 2,000 / 4,000 / 8,000 generated
units) × 5 repetitions × 2 backends: 320 isolated split-process measurements,
160 paired comparisons, 160 exact output matches, and 160/160 calls confirmed
native. Canonical token comparison adds 64 isolated processes for all 32 unique
input/backend combinations; all 32 native/reference token streams match exactly
by count and SHA-256 of ordered canonical `(token type, value)` pairs. Total:
384 isolated processes, no failures or 30-second timeouts. There are no random
generators or seeds. Input bytes and SHA-256 values, output hashes/counts,
routes, per-run durations, peak RSS, and baseline RSS are in the JSON. The
separate exact-shape upstream tuple case has 5/5 exact split pairs, 5/5 native
routes, and 1/1 canonical-token match (12 further isolated processes).

The comparison `test_dos_prevention.py::test_large_tuple_list_performance`
reproduces its 5,000 tuple `IN` statement (54,108 bytes) and measures public
`split` only. The upstream test's `sqlparse.format(..., reindent=True)` token
limit, deep-grouping limit, and expected formatting errors are grouping-only
protections; they are not claims about splitting limits and are not asserted by
this benchmark. The 1,000–8,000 balanced nesting cases similarly measure split,
not `parse` or grouping. All selected cases return one statement with matching
output hashes/counts between reference and native. Private canonical token
comparison uses the existing `_tokenize_native` seam versus pinned
`sqlparse.lexer.tokenize` and matches all 32 unique generated inputs.

### Observed scaling

Each cell below is the median of five isolated public-call elapsed times;
growth is the 8,000-unit median divided by the 1,000-unit median.

| Family | Reference at 8k | Native at 8k | Ref/native | Reference growth (1k→8k) | Native growth (1k→8k) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Large single statement | 199.6 ms | 16.2 ms | 12.32× | 8.20× | 2.84× |
| Balanced deep nesting | 160.5 ms | 10.3 ms | 15.59× | 7.71× | 2.13× |
| Repeated comment delimiters | 24.2 ms | 5.7 ms | 4.23× | 3.37× | 1.42× |
| Unmatched single quote | 4.3 ms | 4.2 ms | 1.03× | 1.29× | 1.14× |
| Unmatched block comment | 6.6 ms | 4.3 ms | 1.54× | 1.96× | 1.10× |
| Unmatched dollar quote | 4.2 ms | 4.3 ms | 0.96× | 1.16× | 1.09× |
| Large tuple list | 420.4 ms | 25.1 ms | 16.78× | 7.78× | 3.99× |
| Upstream tuple statement shape | 472.9 ms | 26.1 ms | 18.09× | 7.89× | 3.98× |

The highest median adjacent-size doubling factor was 2.19× (reference nesting);
native's highest was 1.76× (upstream tuple shape). The measured work
shows approximately linear or sublinear behavior across this range, with no
crashes, timeouts, output mismatches, or severe scaling regression observed.
The slowest measured case was reference splitting of the upstream-shaped 8,000
tuple input at 473 ms median. The separate exact 5,000-tuple reproduction
measured 305 ms reference versus 17.6 ms native (17.3×), with equal
one-statement output. Reference tuple RSS rises with input size and materialized
Python objects; `ru_maxrss` alone does not attribute the increase to a specific
allocation source.

### Isolated peak RSS and calibrated watch budgets

`resource.getrusage(RUSAGE_SELF).ru_maxrss` records each process's lifetime
high-water RSS (native allocations included), normalized to bytes; baseline is
sampled after backend imports and before constructing the SQL input. Reference
children do not load the accelerator; native children include the extension in
their baseline. The native route diagnostic is a second, untimed call after the
timed public result has been hashed and discarded; the reported high-water can
reflect either call. RSS does not attribute allocations to a function, and
subtracting baselines is contextual, not exact per-call allocation. Median
baseline was about 22.6 MiB reference versus 39.7 MiB native, a roughly 17.1 MiB
native startup/import premium. Across 8,000-unit runs, reference peak RSS
ranged from 22.6 MiB (unmatched block comment) to 30.0 MiB (upstream tuples);
native process peak was 39.5–40.0 MiB across these cases, generally at baseline.
This is an ordinary
absolute memory trade-off, not a blanket ratio gate.

Initial evidence calibrates a reproducible investigation rule: collect five
fresh-process runs per backend/case; compare medians at each adjacent 2× size;
flag a family for investigation when median time grows by more than 3× at any
doubling (observed maximum 2.19× reference / 1.76× native), or on any crash,
output mismatch, or 30-second child timeout. The 3× multiplier is an
investigation threshold, not an acceptance gate or cross-machine performance
claim; re-run flagged cases and minimize unexplained results. This bounded check
does not add default SQL size or nesting limits. It can miss behavior beyond
8,000 units and does not replace broader platform/hardware profiles.

The repository checks run after measurements were `uv run --locked pytest -q`
(609 passed), `uv run --locked --no-sync python -m benchmarks.acceptance check`
(verified frozen inputs, reference outputs, and pinned upstream sources),
`uv run --locked ruff check benchmarks/scaling_memory.py`,
`uv run --locked python -m py_compile benchmarks/scaling_memory.py`, and
`git diff --check` (all passed).

## Full acceptance protocol — performance evidence pending

Historical Milestone 1 checkpoint. The pending claim below predates the
[accepted Milestone 2 release measurement](#milestone-2-final-release-split-measurement--2026-11-11);
Milestone 1's independent platform gate remains separate.

The accepted [completion plan](docs/milestone-1-completion-plan.md) requires six frozen families: simple SELECTs, joins, nested subqueries, comments/comment attachment, Unicode, and mixed procedural scripts. These are now frozen at 1,000 and 10,000 script repetitions. Returned statement counts are recorded separately from repetitions and semicolon counts.

All 12 cases must match the reference exactly and execute natively. Evaluate at least 3× speedup using the equally weighted geometric mean of reference/native end-to-end timings across those 12 cases. Preserve existing cases and historical subset evidence; freeze the completed collection before further optimization. Do not omit fallback cases from the acceptance denominator to manufacture a pass.

Record hardware, OS, Python/Rust versions, extension build profile, source revision, dependency versions, input provenance, commands, per-case ratios, memory, scaling, and measured bottlenecks. Report short-input latency, throughput, fully materialized tokenizer comparisons, and native Criterion measurements separately. Profile confirmed costs before concluding that 3× is unmet; explicitly report any remaining shortfall without weakening compatibility or the frozen workload. See [benchmark instructions](benchmarks/README.md).

**Full-workload 3× acceptance remains unproven.**

## Issue #19 — integrated dispatch and native-cost profile

### Correctness and routing gate

On the release extension, `FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync
python -m benchmarks.acceptance baseline` reported exact split and canonical-token matches
for **12/12 frozen batches**, with **12 native / 0 fallback** routes. The verification
denominator was **452 split checks** (448 native, 4 compatibility fallback), **450 exact
token comparisons**, and 2 token exclusions for fallback inputs; all attempted splits and
native token comparisons matched. The independent generated portion was **64 case IDs /
128 split checks**. `python -m benchmarks.acceptance strict` passed **12/12 batches**, all
native. These are finite corpus results, not universal compatibility claims.

### Complete public-call timings

The baseline and after runs used the same frozen collection, release extension, host, and
short exploratory pyperf settings:

```bash
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.acceptance_timing --processes 3 --values 3 --warmups 1 --min-time 0.05 --quiet -o /tmp/issue19-acceptance-before.json
uv run --locked --no-sync python -m benchmarks.acceptance aggregate /tmp/issue19-acceptance-before.json
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.acceptance_timing --processes 3 --values 3 --warmups 1 --min-time 0.05 --quiet -o /tmp/issue19-acceptance-after.json
uv run --locked --no-sync python -m benchmarks.acceptance aggregate /tmp/issue19-acceptance-after.json
uv run --locked --no-sync python -m pyperf compare_to /tmp/issue19-acceptance-before.json /tmp/issue19-acceptance-after.json --table
```

The attempted diagnostic artifact command `FAST_SQLPARSE_BUILD_PROFILE=release uv run
--locked --no-sync python -m benchmarks.acceptance baseline --output
/tmp/issue19-baseline.json` failed while serializing fallback verification inputs:
`UnicodeEncodeError: 'utf-8' codec can't encode character '\ud800' in position 272805:
surrogates not allowed`. The traceback reaches `benchmarks/corpus.py:68`, where
`json_bytes()` encodes `json.dumps(..., ensure_ascii=False)` as UTF-8. Running `baseline`
without `--output` succeeds and provides the summaries recorded below; this report does not
need that diagnostic JSON artifact.

Both pyperf acceptance timing metadata records identify base revision
`1e7ff156cd27e69bbd1d036e523cf06e021d21f9` and a dirty working tree. The timing driver
`benchmarks/acceptance_timing.py` had identical blob
`5689593622415cc9c2777b03be268ece18946059` in the before and optimized source trees. The
before run used wrapper blob `070c24183d11408c01a634d8e89e738155ab9dee`; the after run used
optimized wrapper blob `c6e942571e68b5bfc3a35eb74c69b5c82b9f83dd`, subsequently committed as
`ef8810d`. Thus the public-call comparison used the same timing driver and varied the wrapper
implementation. The separate dispatch-profile harness was blob
`7102c2515eab9046483a34a1c5cec1dbe9dad7c6` (committed in `ef8810d`) and was not the driver
for these acceptance timings. The profiling harness and documentation were uncommitted during
measurement. The first run reported an exploratory **16.40×** geometric mean; the after run
reported **16.72×**.
All 12 individual ratios in each run exceed 11×, and the per-case means and sample
variability are in the generated pyperf files. However, the reduced 3-process / 3-value
configuration is not the accepted 30-process protocol, and run-to-run machine drift is
visible: pyperf `compare_to` reports a **1.09× slower** geometric mean for its significant
subset and hides 8/24 comparisons as not significant. Do not interpret these differing
aggregates as a performance change or as a stable 3× acceptance result. The prescribed
30-process protocol (`python -m benchmarks.acceptance_timing --processes 30 --values 5
--warmups 2 --min-time 0.5`) exceeded the 30-minute execution budget after six of 24
reference/native measurements; no complete standard-protocol artifact exists.

Rounded means ± standard deviation; each value is seconds per complete public call:

| Frozen case | Before reference | Before native | Before ratio |
| --- | ---: | ---: | ---: |
| simple, 1,000 | 0.133 ± 0.006 | 0.00750 ± 0.00047 | 17.68× |
| simple, 10,000 | 1.25 ± 0.03 | 0.0774 ± 0.0089 | 16.09× |
| join, 1,000 | 0.309 ± 0.004 | 0.0161 ± 0.0036 | 19.19× |
| join, 10,000 | 3.01 ± 0.24 | 0.137 ± 0.009 | 21.95× |
| subquery, 1,000 | 0.313 ± 0.020 | 0.0176 ± 0.0007 | 17.78× |
| subquery, 10,000 | 3.23 ± 0.14 | 0.191 ± 0.017 | 16.91× |
| comments, 1,000 | 0.201 ± 0.012 | 0.0151 ± 0.0004 | 13.26× |
| comments, 10,000 | 1.82 ± 0.06 | 0.151 ± 0.004 | 12.08× |
| Unicode, 1,000 | 0.129 ± 0.002 | 0.00735 ± 0.00006 | 17.49× |
| Unicode, 10,000 | 1.23 ± 0.02 | 0.0763 ± 0.0026 | 16.07× |
| procedural, 1,000 | 1.05 ± 0.07 | 0.0770 ± 0.0248 | 13.69× |
| procedural, 10,000 | 11.5 ± 0.5 | 0.674 ± 0.027 | 17.04× |

| Frozen case | After reference | After native | After ratio |
| --- | ---: | ---: | ---: |
| simple, 1,000 | 0.130 ± 0.004 | 0.00710 ± 0.00024 | 18.36× |
| simple, 10,000 | 1.31 ± 0.06 | 0.0777 ± 0.0092 | 16.93× |
| join, 1,000 | 0.318 ± 0.023 | 0.0142 ± 0.0002 | 22.37× |
| join, 10,000 | 3.34 ± 0.19 | 0.149 ± 0.004 | 22.34× |
| subquery, 1,000 | 0.324 ± 0.018 | 0.0211 ± 0.0020 | 15.31× |
| subquery, 10,000 | 3.45 ± 0.23 | 0.203 ± 0.025 | 16.96× |
| comments, 1,000 | 0.212 ± 0.006 | 0.0164 ± 0.0015 | 12.97× |
| comments, 10,000 | 2.07 ± 0.11 | 0.186 ± 0.011 | 11.14× |
| Unicode, 1,000 | 0.149 ± 0.009 | 0.00883 ± 0.00043 | 16.82× |
| Unicode, 10,000 | 1.68 ± 0.06 | 0.0968 ± 0.0039 | 17.38× |
| procedural, 1,000 | 1.28 ± 0.03 | 0.0721 ± 0.0051 | 17.74× |
| procedural, 10,000 | 12.0 ± 0.5 | 0.756 ± 0.016 | 15.84× |

### Python dispatch versus native work

`benchmarks/dispatch_profile.py` validates exact output and native routing for all 12 frozen
batches and six short inputs. The wrapper measurement includes Python dispatch/configuration
gate and native invocation; direct PyO3 measurement bypasses that wrapper gate but still
bundles Rust scanning/splitting, Python result allocation, and binding cost, with no internal
attribution available at this seam. The legacy Rust-only timing series excluded
Python binding and Python-configured character classes. It is retained as
historical evidence only and does not measure the current runtime-derived path.

```bash
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.dispatch_profile --processes 6 --values 5 --warmups 1 --min-time 0.05 -o /tmp/issue19-dispatch-profile.json
uv run --locked --no-sync python -m pyperf stats /tmp/issue19-dispatch-profile.json
```

Paired sorted-baseline versus optimized configuration-check means were **88.5 ± 1.7 µs**
and **26.5 ± 5.3 µs**, respectively, in the paired pyperf run. The reduction is consistent
with removing per-call sorting, but both pyperf outputs warned about instability; treat its
magnitude as suggestive, not a stable public-call win. The standalone comparator profile
also measured the old check at 98.2 ± 4.8 µs and the optimized check at 22.7 ± 0.9 µs in
separate runs; they are not a matched measurement and are not used as an accepted gain.

Post-change local checks recorded for this branch: `uv run --locked pytest -q` (620 passed),
Ruff passed, bounded verification (448/452 native split checks plus 4 fallback checks; 221
exact token passes plus 2 fallback exclusions; 64 generated IDs / 128 split checks), and
extended verification (2,048 exact tokens, 4,096 native splits, 256 concurrent calls). The
acceptance `check` and `strict` commands each passed 12/12 frozen batches. These results do
not establish unobserved Cargo checks or platform coverage.

The paired run's short-input public means (optimized / emulated old path) were: simple
27.9 / 100 µs; join 34.9 / 113 µs; subquery 38.0 / 109 µs; comments 30.3 / 104 µs;
Unicode 30.0 / 115 µs; procedural 30.5 / 106 µs. It also showed direct binding means of
1.92, 6.16, 7.31, 2.48, 3.61, and 3.23 µs respectively. These short public measurements
have pyperf variability warnings and are descriptive only, not universal claims. The
standalone 1,000-repetition simple surrogate scan measured 2.96 ± 0.66 ms; this Python scan
remains a substantial measured dispatch-side cost on long input and is the next candidate
for investigation.

The native-only Criterion profile was `split_1` **4.2041 µs** [4.1477, 4.2655], `split_1000`
**4.2601 ms** [4.1873, 4.3541], and `split_10000` **43.652 ms** [43.111, 44.241], from 100
samples per case. It is a standalone Rust cost baseline, not a substitute for end-to-end
public timings. The public `split` call on tiny inputs includes a much larger Python route
gate; on batches the Python surrogate scan also grows with input bytes.

### Bounded change and trade-offs

The only code optimization replaces sorting every keyword mapping on every call with direct
list/dictionary equality against copied pristine mappings. It still compares the complete
regex sequence, every keyword mapping, every key, and every value, so clear, regex changes,
keyword additions, same-size in-place value mutations, and restoration remain detectable.
No keyword-value mutation detection was dropped. The change targets a measured short-input
dispatch cost, but the matched acceptance aggregate did not show a stable win; no performance
acceptance claim is made. Another substantial cost is Python `_has_surrogate` scanning each
string before the native boundary. Any future reduction must keep lone-surrogate fallback and
actual per-call route evidence intact.

### Environment and provenance

Intel Core i7-10875H @ 2.30 GHz (8 cores / 16 threads), Linux x86-64, kernel
7.0.0-42-generic, glibc 2.43; CPython 3.12.14; Rust 1.99.1; uv 0.12.5; maturin 1.16.0;
pyperf 2.10.0; sqlparse 0.6.0; release extension. Extension SHA-256 was
`2a6039ef2a9b6b00609a200fca3c48823ab8570422a76c58e48d1411a202744f`; native source SHA-256
was `fdb5e483a9edf8a4fec4b338f04ad1debd26a4031d5f12f43f8ee98383f2b895`. Workload inputs,
outputs, and manifest remain the checked-in frozen acceptance v1 artifacts. No frozen input
changed. Timing files were generated under `/tmp` and are not versioned; the commands above
reproduce them.

## Issue #20 — defer surrogate detection to the native boundary

This initial implementation checkpoint is preserved below; the complete fresh
follow-up measurements and corrected verification record follow it.

The #19 profile identified Python's `_has_surrogate` full-input scan as a
substantial per-call dispatch cost (2.96 ± 0.66 ms for the 1,000-repeat simple
input in its exploratory profile). The public wrapper now attempts the native
`&str` binding without this pre-scan. PyO3's UTF-8 extraction rejects lone
surrogates with `UnicodeEncodeError`; the wrapper catches that conversion error
and performs the same reference fallback. This retains actual per-call routing
and leaves `_tokenize_native`'s diagnostic guard unchanged. A focused regression
checks leading, embedded, and trailing lone surrogates with both semicolon modes.

The rebuilt development extension passed `tests/test_split.py` (125 passed).
Release strict acceptance passed all 12 frozen batches (12 native, 0 fallback),
and bounded verification reported 448/452 native split checks, 4 compatibility
fallback checks, 221 exact token comparisons, and 64 generated cases / 128 split
checks. The fallback count is expected for non-native-compatible inputs.

An exploratory full profile was attempted with the documented six-process
command and a `surrogate_scan_baseline_*` comparator that reproduces the old
pre-scan while retaining the current configuration check. The run exceeded its
20-minute execution budget during `comments_10000`; its JSON output is incomplete
and was not used as an accepted before/after result. Early samples included
2.77 ± 0.23 ms for the Python surrogate scan, 4.64 ± 0.18 ms for current public
`simple_1000`, and 7.22 ± 0.33 ms for the old-scan comparator on that input.
Pyperf flagged instability on every sample, and these sequential measurements
are not a controlled paired comparison.

The profile now accepts repeatable `--case` arguments to bound execution while
still preflighting all required frozen and short inputs. A focused release run
completed for `simple_1000` and `simple_10000` using:

```bash
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.dispatch_profile --case simple_1000 --case simple_10000 --processes 1 --values 3 --warmups 0 --min-time 0.01 -o /tmp/issue20-focused-dispatch-fast.json
uv run --locked --no-sync python -m pyperf stats /tmp/issue20-focused-dispatch-fast.json
```

The within-profile current-public / old-scan-comparator means were 4.91 ± 0.02
ms / 8.12 ± 0.56 ms for `simple_1000`, and 51.8 ± 0.3 ms / 84.0 ± 7.4 ms
for `simple_10000`. This exploratory run had one worker process, three values,
no warmups, and pyperf reported unstable configuration-snapshot samples. It
provides a directional comparison but is too small and not the accepted
multi-process protocol; do not claim a stable quantified public-call benefit.
The complete artifact is outside the repository under `/tmp`.

At this initial checkpoint no new isolated memory/scaling run was performed;
code removes a Python scan and adds no retained allocation. Stable-configuration
concurrency is exercised by full pytest and `benchmarks.extended_verification`;
`benchmarks.verify` is a sequential bounded differential check. The initial full
gate stopped at Nextest with no Rust tests discovered; its downstream commands
were run independently. The follow-up below records fresh exact outcomes.
Final timing claims must use the adopted 0.6.1 reference and matching
release provenance after #29; existing 0.6.0 performance results remain
historical.

## Issue #20 follow-up — complete local 0.6.0 evidence

### Harness fixes and reproducibility

The dispatch profile now forwards every repeatable `--case` argument into pyperf
workers, keeping numeric worker task indices aligned with the parent. Previously
a non-prefix selection silently measured a different case. Workers also inherit
`FAST_SQLPARSE_BUILD_PROFILE`, and record wrapper/harness SHA-256 fingerprints
and resolved wrapper/extension paths. The parent preflights all 12 frozen and
six short inputs; filtered workers repeat the selected frozen checks outside
timing. The regression launches real workers with both `short_unicode` and
`short_procedural`, asserts all returned names, and checks worker provenance.

Acceptance timings now also fingerprint the wrapper and timing harness. The
aggregator rejects mixed fingerprints while continuing to accept uniformly
historical suites that predate those optional fields. Regression coverage checks
both kinds of mixed-source rejection.

Raw samples, calibration, metadata, complete pyperf statistics/warnings, native
Criterion samples/estimates, isolated RSS/scaling data, and a deterministic
summary are retained in [`benchmarks/issue-20/`](benchmarks/issue-20/README.md).
Its README provides the exact commands. The summary verifies release worker
metadata and records artifact SHA-256 hashes. Measurements ran serially; no
parallel verification was launched during timing.

### Public-call before/after comparator and native-cost profile

The complete profile used **6 processes × 5 values**, one warmup and 0.05-second
minimum samples. Every batch and short input passed exact-output/native-route
preflight. The old-scan comparator reproduces `9554b6b`'s complete public-call
control flow, including `split -> _split_with_backend`, tuple construction and
the unchanged warmed configuration gate/native binding. This is an in-process
before-path comparator, not a separate old extension build. The Rust engine is
unchanged by the surrogate-scan removal. Means ± standard deviations below are
milliseconds per call:

| Frozen case | Old-scan comparator | Current public | Direct native binding | Old/current |
| --- | ---: | ---: | ---: | ---: |
| simple_1000 | 7.464 ± 0.460 | 4.566 ± 0.138 | 4.416 ± 0.310 | 1.635× |
| simple_10000 | 76.055 ± 17.498 | 44.314 ± 0.745 | 46.805 ± 5.075 | 1.716× |
| join_1000 | 13.086 ± 0.170 | 8.864 ± 0.312 | 9.482 ± 1.355 | 1.476× |
| join_10000 | 128.236 ± 1.411 | 101.329 ± 28.099 | 88.271 ± 0.862 | 1.266× |
| subquery_1000 | 16.693 ± 0.267 | 11.014 ± 0.342 | 11.037 ± 0.373 | 1.516× |
| subquery_10000 | 168.535 ± 10.466 | 107.999 ± 1.848 | 108.390 ± 2.523 | 1.561× |
| comments_1000 | 13.777 ± 0.199 | 6.710 ± 0.085 | 6.970 ± 0.080 | 2.053× |
| comments_10000 | 141.671 ± 2.940 | 71.540 ± 0.616 | 75.626 ± 13.239 | 1.980× |
| unicode_1000 | 7.234 ± 0.113 | 4.492 ± 0.246 | 4.708 ± 0.718 | 1.611× |
| unicode_10000 | 77.356 ± 5.553 | 49.215 ± 2.386 | 46.275 ± 0.872 | 1.572× |
| procedural_1000 | 59.466 ± 6.414 | 37.403 ± 0.488 | 37.050 ± 0.439 | 1.590× |
| procedural_10000 | 650.998 ± 106.203 | 415.528 ± 59.341 | 421.660 ± 70.708 | 1.567× |

The comparator/current geometric mean is **1.616×**. These are sequential
within-profile means, not randomized/interleaved pairs. Pyperf reports instability
for most results, including 28% standard deviation on current `join_10000` and
23% on old-scan `simple_10000`. The consistent batch direction supports removing
the measured Python scan; **1.616× is a descriptive result, not a stable or
universal promised improvement**. No near-parity short-input win is claimed.

For short inputs, current public means are 25.3, 28.8, 30.5, 25.1, 25.2, and
25.6 µs (simple, join, subquery, comments, Unicode, procedural). Direct binding
means are 1.70, 5.72, 6.62, 2.37, 2.81, and 3.11 µs. The configuration gate is
**22.9 ± 1.8 µs**, confirming it dominates short-call overhead. The standalone
old Python scan on `simple_1000` is **2.79 ± 0.32 ms**.

Legacy Rust-only slope estimates with 95% bootstrap intervals were
**4.062 µs [3.936, 4.193]**, **3.975 ms [3.883, 4.084]**, and
**41.137 ms [40.445, 41.880]** for 1, 1,000 and 10,000 repetitions (100 samples
each). These native-only inputs differ from the frozen simple template and used
Rust character classes rather than the runtime-derived Python classes; do not
subtract them from Python binding measurements or interpret differences from
historical runs as a Rust gain. This legacy timing series cannot be reproduced
from the current runtime-derived implementation.

### Complete reference/native timing run

The prescribed **30 processes × 5 values**, two warmups, 0.5-second minimum
protocol completed all **24 measurements** (150 measured values each), taking
about 2 hours 23 minutes wall time. The aggregator validated all required
provenance and workload metadata. Means ± standard deviations are seconds per
complete public call:

| Frozen case | sqlparse 0.6.0 | Current native public | Reference/native |
| --- | ---: | ---: | ---: |
| simple_1000 | 0.13698 ± 0.00810 | 0.004872 ± 0.000230 | 28.12× |
| simple_10000 | 1.35353 ± 0.08301 | 0.051351 ± 0.004752 | 26.36× |
| join_1000 | 0.34874 ± 0.02050 | 0.010285 ± 0.000557 | 33.91× |
| join_10000 | 3.40830 ± 0.13711 | 0.102679 ± 0.004138 | 33.19× |
| subquery_1000 | 0.35253 ± 0.02041 | 0.013300 ± 0.001239 | 26.51× |
| subquery_10000 | 3.22375 ± 0.15304 | 0.120199 ± 0.003661 | 26.82× |
| comments_1000 | 0.20136 ± 0.00768 | 0.007421 ± 0.000507 | 27.13× |
| comments_10000 | 1.83697 ± 0.09449 | 0.079906 ± 0.002857 | 22.99× |
| unicode_1000 | 0.13548 ± 0.00497 | 0.004840 ± 0.000156 | 27.99× |
| unicode_10000 | 1.35201 ± 0.03981 | 0.050537 ± 0.001531 | 26.75× |
| procedural_1000 | 1.07265 ± 0.03645 | 0.040164 ± 0.001436 | 26.71× |
| procedural_10000 | 10.03537 ± 0.25161 | 0.425170 ± 0.014566 | 23.60× |

The equally weighted geometric mean is **27.343×**, numerically above 3× for
this complete local **0.6.0** run. Pyperf flags insufficient samples for less
than 1% variation on every measurement, plus a large outlier on native
`simple_10000`; keep the raw warnings rather than label the run fully stable.
This does not establish a final 0.6.1 performance result or complete milestone
acceptance. The earlier reduced-process/partial artifacts remain historical.

### Resources, residual costs, and remaining acceptance gaps

The fresh isolated-process run passed **160/160** ordered-output count/hash
pairs with native routing and **32/32** canonical-token count/hash pairs. It
covered eight pathological/scaling families at 1,000, 2,000, 4,000, and 8,000
units with five fresh processes per backend/size. No child failed or timed out.
The largest adjacent-size ratio of median elapsed time was **1.719× native**
and **2.127× reference** for doubling input size. These finite observations
show no severe scaling regression on the exercised inputs.

Native lifetime peak RSS spans **39.71–40.19 MiB**, versus **22.77–30.23 MiB**
for reference processes. Interpreter/import baselines and every raw repetition
are retained; RSS includes the native module's character-table initialization,
native allocations, and the untimed routing call. This is not a precise live
allocation attribution or a claim that the optimization reduced peak memory.
The change removes a streaming Python scan, retains the same native allocation
strategy, and pays conversion-exception/fallback overhead on lone surrogates.

Confirmed remaining costs are the ~23 µs configuration gate on short calls and
the bundled native-boundary work on batches: current public and direct-binding
times are close relative to their variance. That boundary includes scanning,
splitting, Rust/Python result allocation and bindings. This profile does not
individually attribute recognition, span storage, uppercase allocation, or GIL
costs. Further substantial native optimization would require internal allocation
or sampling profiles; no particular lookup/cache rewrite is justified by these
opaque measurements. There is **no measured below-3× shortfall** in the full
0.6.0 run. Remaining acceptance work is the validated #29 migration and matching
0.6.1 rerun, interpretation of variability, and #21's broader platform/milestone
assessment. No parallel-native-execution or broader compatibility claim follows.

### Provenance and exact verification outcomes

Intel Core i7-10875H, 16 logical CPUs; Linux x86-64 kernel 7.0.0-42-generic,
glibc 2.43; CPython 3.12.14; Rust 1.99.1; pyperf 2.10.0; sqlparse 0.6.0;
maturin 1.16.0 and locked Cargo/Python dependencies. Pyperf records the powersave
governor and turbo enabled; the host was not system-tuned, which limits precision.
Both timing suites identify base revision `466485189bf3305b240f904e047d2a8472494a0c`.
The measurement tree contained the follow-up harness changes; dispatch metadata
explicitly records its dirty status. Exact measured identities:

- Wrapper SHA-256: `3465e40651e3fa5ee683ea16ed15094a3beaf24e9ffa619192eacdf1a00ad1c9`.
- Dispatch harness: `dafbb642c18f6a5af0a6351e49e58a30954a5b9b8eace7ab65b52c5da222cca4`.
- Acceptance timing harness: `ead0322e1f5ae2543e0a09992b4ebe6a1a45a039a038583ecc0c887093bfe07e`.
- Release extension: `2a6039ef2a9b6b00609a200fca3c48823ab8570422a76c58e48d1411a202744f`.
- `src/lib.rs`: `fdb5e483a9edf8a4fec4b338f04ad1debd26a4031d5f12f43f8ee98383f2b895`.

The extension and wrapper were loaded from this checkout's `python/fast_sqlparse/`.
Rust sources and frozen input/output artifacts were unchanged in this follow-up.

- `python3 scripts/dev.py native-test tests/test_dispatch_profile.py tests/test_split.py -q`:
  initial worker regression exceeded its 180-second budget while every worker
  repeated the full dev-profile preflight. After the selected-worker fix, the
  focused pytest rerun passed **126 tests** in 38.60 seconds.
- `uv run --locked --no-sync pytest tests/test_dispatch_profile.py tests/test_acceptance.py::test_timing_report_rejects_partial_and_unvalidated_suites -q`:
  **2 passed** in 39.00 seconds after final harness changes.
- `python3 scripts/dev.py check`: Ruff, rustfmt and Clippy passed; stopped at
  `cargo nextest run --locked`, exit **4**, because **zero Rust tests** exist.
  The gate as a whole did **not** pass. Its downstream commands were executed
  independently rather than attributed to that stopped invocation.
- `cargo test --locked`: passed, **0 unit tests / 0 doctests**.
- `uv run --locked --no-sync python scripts/generate_keyword_tables.py --check`:
  passed for sqlparse 0.6.0.
- `python3 scripts/dev.py native-test`: rebuilt dev extension, verified checkout
  import paths and native smoke routing; **627 pytest tests passed** in 177.33 s,
  including stable-configuration threaded coverage and the real-worker regression.
- `benchmarks.verify`: **452** split checks (**448 native / 4 fallback**),
  **221 exact-token passes / 2 fallback exclusions**, **64 generated cases /
  128 split checks**; no native token mismatches.
- `benchmarks.extended_verification` on release: **2,048 exact tokens**,
  **4,096 native splits**, **256 native concurrent calls**, **4 fallback checks**;
  no token mismatches, unexpected routes or crashes (1.220 seconds).
- `benchmarks.acceptance check`: all **12** frozen inputs, exact reference outputs
  and pinned upstream sources verified. Release strict acceptance passed
  **12/12**, all native, before measurement; the final dev-profile
  `FAST_SQLPARSE_BUILD_PROFILE=dev uv run --locked --no-sync python -m benchmarks.acceptance strict`
  rerun also passed **12/12**, all native, with no split/token/routing gaps.
- Final `uv run --locked --no-sync ruff check .` and `git diff --check`: passed.
  `uv run --locked --no-sync python benchmarks/issue-20/summarize.py` verified
  that retained summary and full statistics match their source artifacts.

## Historical initial measurements

An earlier narrow local run on CPython 3.12.14/Linux recorded:

| Statements | sqlparse 0.6.0 | Native | Speedup |
| ---: | ---: | ---: | ---: |
| 1 | 0.000131 s | 0.000096 s | 1.37× |
| 1,000 | 0.129573 s | 0.003933 s | 32.94× |
| 10,000 | 1.328498 s | 0.039454 s | 33.67× |

Its batch geometric mean was approximately 33.30× on basic SELECTs with quoted text. These historical timings are directional and not comparable as the same experiment to the current expanded harness and dispatch implementation. They do not establish milestone acceptance.

The historical native-only Criterion run reported medians of 442.97 ns (`split_1`), 300.95 µs (`split_1000`), and 3.085 ms (`split_10000`). These were not rerun during the assessment and must not be compared directly to end-to-end Python timings.
