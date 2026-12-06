# Milestone 1 completion plan

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Status: accepted by the user after three design rounds and final confirmation on
2026-10-31. Checkpoint 1's 0.6.0 corpus remains frozen. Native-completion and
optimization tickets #7–#20 are closed. The [#29 migration report](sqlparse-0.6.1-migration.md)
records local 0.6.1 validation; the [#21 local assessment](milestone-1-assessment.md)
passes correctness and the measured performance target, with cross-platform evidence
still outstanding. Security
reports use the maintainer-approved local-file workflow. Baseline counts below
are historical.

## Objective and baseline

Complete Milestone 1 under the adopted sqlparse 0.6.1 compatibility contract,
following the accepted [migration specification](sqlparse-0.6.1-compatibility-spec.md).
Preserve 0.6.0 artifacts and historical results. The original
[specification](milestone-1-spec.md), [decisions](milestone-1-decisions.md), and
[ADR 0001](adr/0001-reference-compatible-dispatch.md) remain applicable except for
the superseded reference version. [ADR 0002](adr/0002-reference-derived-native-lexer.md)
records the accepted lexical strategy.

The assessed implementation passes 43 local pytest tests. Its main 21-input split corpus routes 9 cases natively and 12 through compatibility fallback; its 15 exact native token comparisons pass. These counts are bounded evidence, not universal compatibility. The supplied benchmark demonstrates approximately 7.70× geometric-mean speedup across six native batch cases, with no native comment timings or procedural workload. See [benchmark evidence](../BENCHMARKS.md).

The completion specification is [Milestone 1 completion](milestone-1-completion-spec.md), published as [GitHub issue #6](evidence-access.md#historical-development-records) with `ready-for-agent`. This plan orders execution; the specification defines the resulting contract.

## Accepted scope

- Keep `split(sql, encoding=None, strip_semicolon=False)` as the only supported public operation and sqlparse 0.6.1 as the reference and runtime fallback.
- Require native routing for all ordinary UTF-8-representable strings under the default lexer, including malformed SQL. Remove SQL-content routing exclusions incrementally after differential verification.
- Preserve compatibility fallback for reference-supported non-string inputs, lone-surrogate strings, and custom lexer configurations. A missing extension may retain source-checkout fallback, but cannot satisfy native acceptance.
- Preserve supported configuration-mutation detection, including same-size keyword-value changes, without globally patching upstream methods.
- Generate reference-derived keyword/type tables and use ordered native recognition. Port the reference splitter closely before optimizing its structure.
- Do not weaken compatibility, narrow the frozen workload, or substitute fallback correctness for native evidence to obtain acceptance.
- Assess completion before deciding package publication or prebuilt-wheel distribution.

## Acceptance workload

Freeze these families at 1,000 and 10,000 script repetitions: simple SELECTs, joins, nested subqueries, comments/comment attachment, Unicode identifiers/quoted text, and mixed procedural scripts. The resulting 12 batch-case speedup ratios receive equal weight in the geometric mean. Preserve existing inputs and historical results; the initial freeze adds missing coverage rather than silently rewriting prior cases.

The procedural template mixes routine declarations, BEGIN/END, nested blocks, IF/CASE, loops, quoted semicolons, comments, and a following ordinary statement to reveal state-reset errors. Focused correctness cases separately cover malformed blocks, mismatched closers, transaction forms, GO, and whitespace-sensitive closing phrases. The pinned reference defines expected results even when they are surprising.

Each frozen case records generation rules, input hashes, bytes, script repetitions, reference-returned statement count, options, and exact expected outputs. Validate the reference outputs before implementing against them. Script repetitions, returned statement counts, and semicolon counts are distinct.

## Checkpoint 1 — Freeze the contract and corpus

Work:
- Preserve the supplied benchmark as historical subset evidence and freeze the complete acceptance collection before further performance optimization.
- Acquire the pinned upstream regression sources with version provenance and licensing notices.
- Record current token mismatches, split mismatches, and actual fallback routes separately.

Exit evidence:
- Reproducible versioned cases and reference outputs.
- Acceptance assertions require actual native execution; current exclusions appear as gaps, rather than omitted native timings.
- No subsequent workload changes to improve the score.

## Checkpoint 2 — Complete native tokenization

Work:
- Generate checked-in reference keyword/type tables with dictionary precedence and a reproducible drift check.
- Implement ordered recognition, missing token categories, compound tokens, contextual rules, Unicode behavior, and malformed-delimiter behavior.
- Map rules explicitly to upstream and avoid repeated failed-delimiter suffix scans.

Exit evidence:
- Exact ordered token types and values match the expanded corpus, applicable upstream regressions, and bounded deterministic generated cases.
- Every discovered mismatch has a retained regression case; no unexplained token mismatches remain in the verification corpus.

## Checkpoint 3 — Complete native splitting and dispatch

Work:
- Port block closing, state reset, GO, whitespace/comment attachment, and semicolon-stripping transitions closely from the reference.
- Exercise both stripping modes and reference argument binding, option truthiness, input handling, and errors.
- Remove SQL-content exclusions family by family after token, split, and routing verification; retain the agreed representation/configuration fallback boundary.

Exit evidence:
- Exact results and verified native routing for all acceptance cases and ordinary-string verification cases.
- Correct reference fallback and supported customization detection.
- No remaining SQL-content heuristic defining a permanent acceleration boundary.

Checkpoint 2's token evidence is a prerequisite for claiming checkpoint 3 complete. Tests run throughout, not only at checkpoint exits.

## Checkpoint 4 — Verify, profile, and optimize

Every-PR verification covers curated token and split differentials, applicable upstream regressions, native-routing assertions, input/encoding/error semantics, customization behavior, and bounded deterministic generated cases with fixed seeds.

Extended verification covers larger multi-seed runs, repeated and multithreaded calls under a stable lexer, large statements, deep nesting, adversarial delimiters, scaling, isolated-process peak RSS, complete public-call benchmarks, separately materialized tokenizer benchmarks, and native microbenchmarks. Minimize and retain every discovered mismatch.

Calibrate exact case counts and runtime budgets from initial measurements and record them before the tiers become completion gates. These are evidence-driven implementation tasks, not permission to skip required coverage.

Profile complete public calls after correctness and routing coverage is established. Optimize confirmed costs in dispatch, scanning, allocation, or bindings without losing same-size keyword-mutation detection. Record correctness evidence and measured benefit for performance changes.

Exit evidence:
- No unresolved differential mismatches, crashes, or unexplained severe scaling regressions.
- Reproducible verification commands, seeds, budgets, and results.
- Peak process RSS comparisons in isolated processes, including native allocations and baseline context. Report ordinary memory trade-offs without adding a blanket memory-ratio acceptance threshold.

## Checkpoint 5 — Assess completion

The #29 migration checkpoint precedes final assessment: validate the adopted
dependency, current-source inventory, generated provenance, frozen integrity and
old/new behavior independently of native gaps. See the
[migration report](sqlparse-0.6.1-migration.md). The maintainer-approved
[local security-report workflow](../SECURITY.md) replaces the email-contact
requirement; the [split-only maintenance contract](../MAINTENANCE.md) records
ownership and scope. Final compatibility, performance and
platform claims require fresh 0.6.1 evidence; preserve all historical 0.6.0 results.

Run and report the applicable Python/Rust checks, package build/install verification, and observed practical CPython 3.10–3.14 Linux/macOS/Windows CI coverage. Configuration alone is not a passing result.

Publish architecture, changed files, executed checks, differential counts and exclusions, native/fallback coverage, every batch ratio, the 12-case geometric mean, short-input latency, throughput, tokenizer timings, native timings, scaling, memory, machine/toolchain/build provenance, limitations, and measured bottlenecks. Refresh status documents to match observed evidence.

The performance gate is at least 3× geometric-mean end-to-end speedup across all 12 frozen batch cases, each with exact equality and actual native routing. Include dispatch and binding costs. The #21 local 0.6.1 assessment measured 26.572× on this workload; its pyperf variability warnings and unobserved cross-platform matrix remain explicit limitations. If the target remains unmet after measured optimization, deliver the working implementation and evidence but explicitly mark the performance criterion unmet; do not call the full milestone accepted.

## Remaining implementation choices

No further product decisions remain from the interview. Regex dependency selection, exact verification budgets, scaling-check details, and optimization order require measurements during execution. Record those choices and their evidence without weakening the accepted contract.

## Documentation and distribution

Keep the glossary limited to terms, the ADR focused on the architectural trade-off, this plan focused on execution, and the completion specification focused on the deliverable. Update compatibility and benchmark reports from observed results. Package publication and prebuilt-wheel distribution are separate later decisions.
