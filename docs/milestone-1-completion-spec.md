# Milestone 1 completion: native compatibility and full acceptance evidence

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Status: accepted specification, synthesized from three approved design rounds and the user's final confirmation on 2026-10-31. Published as [GitHub issue #6](evidence-access.md#historical-development-records) with the `ready-for-agent` label. The public split, private tokenizer, and per-call routing test seams were explicitly accepted. This document specifies remaining work; it does not claim implementation completion.

Reference amendment (#29, 2026-11-04): the adopted reference is now sqlparse
0.6.1 following [migration validation](sqlparse-0.6.1-migration.md). Historical
problem/baseline evidence below retains its original 0.6.0 identity. The accepted
[migration and split-only maintenance specification](sqlparse-0.6.1-compatibility-spec.md)
adds maintenance release-readiness obligations; the native boundary, frozen
workload and ≥3× acceptance requirement remain unchanged.

## Problem Statement

Developers need faster SQL statement splitting without changing sqlparse 0.6.0 results, input behavior, lexical quirks, or permissive handling of malformed SQL. The existing accelerator demonstrates useful speedups for a limited subset, but reference fallback masks comment and procedural gaps, token coverage is incomplete, and the benchmark does not implement the complete acceptance collection.

The assessed suite passes 43 local tests, including 15 exact native token comparisons. Of the main 21 split examples, only 9 execute natively; 12 use fallback. The supplied six native batch cases yield approximately 7.70× geometric-mean speedup, but that subset cannot establish the full 3× criterion. Users need a completed implementation and evidence that clearly distinguishes native compatibility, fallback compatibility, measured speedup, and unmet criteria.

## Solution

Complete the original milestone with reference-derived native tokenization, a closely ported native splitter, and native routing for all ordinary UTF-8-representable strings under the default lexer. Preserve reference fallback for representation/input and customization boundaries. Freeze the complete deterministic acceptance workload before further optimization, verify actual execution and exact results, profile confirmed costs, and publish a reproducible compatibility and performance assessment.

## User Stories

1. As an application developer, I want the existing split signature and positional/keyword binding preserved, so that replacing sqlparse splitting does not change calls.
2. As a sqlparse user, I want complete ordered statement strings to match the pinned reference, so that downstream behavior remains unchanged.
3. As a sqlparse user, I want both semicolon-stripping modes and option truthiness preserved, so that existing punctuation handling remains compatible.
4. As a developer handling incomplete SQL, I want malformed ordinary strings processed natively with reference behavior, so that acceleration does not introduce rejection rules.
5. As a developer processing quoted text, I want words such as BEGIN and comment markers inside literals to retain native routing, so that textual eligibility heuristics do not disable acceleration.
6. As a developer processing comments, I want hints, line endings, trailing comments, and comment attachment preserved, so that statement boundaries remain exact.
7. As a developer processing routines, I want declarations, nested blocks, conditionals, loops, and following statements split like the reference, so that scripts retain the same structure.
8. As a developer processing transactions and GO separators, I want reference case and whitespace quirks preserved, so that compatibility is not replaced by a generic SQL interpretation.
9. As an international application developer, I want Unicode boundaries, case behavior, whitespace, quoted values, and embedded NUL preserved, so that data is not normalized or corrupted.
10. As a Python developer, I want lone surrogates to use compatibility fallback, so that Python string content unsuitable for UTF-8 does not fail at the native boundary.
11. As a caller using bytes or text streams, I want reference decoding, stream consumption, and failures preserved, so that existing input handling remains valid.
12. As a caller supplying invalid arguments, I want reference exception types and intentional messages, so that error handling remains compatible.
13. As a lexer customizer, I want supported configuration methods and same-size keyword-value mutations detected, so that acceleration never bypasses my configuration.
14. As a maintainer, I want generated native keyword/type tables to preserve reference precedence, so that handwritten vocabulary does not silently drift.
15. As a maintainer, I want native recognition to preserve first-match ordering and contextual rules, so that matching vocabulary alone cannot conceal lexical differences.
16. As a maintainer, I want complete canonical token-type/value comparisons, so that reconstructing the input cannot hide tokenization mismatches.
17. As a maintainer, I want explicit actual-backend diagnostics, so that passing fallback comparisons cannot masquerade as native compatibility.
18. As a maintainer, I want upstream regressions and generated cases with reproducible provenance and seeds, so that broad verification can be repeated.
19. As a maintainer, I want every discovered mismatch minimized and retained, so that fixes remain durable.
20. As a concurrent caller, I want repeated and multithreaded calls under a stable configuration to be reliable, so that shared use does not corrupt state.
21. As a developer handling adversarial input, I want large statements, deep nesting, and failed delimiters checked for crashes and scaling regressions, so that acceleration remains usable on difficult inputs.
22. As a performance evaluator, I want frozen simple, join, subquery, comment, Unicode, and procedural workloads, so that speedup reflects representative splitting rather than a selected fast subset.
23. As a performance evaluator, I want script repetitions and returned statement counts reported separately, so that procedural workloads are not mislabeled.
24. As a performance evaluator, I want complete public-call timings with native routing, so that dispatch, binding costs, or fallback cannot invalidate comparisons.
25. As a performance evaluator, I want every batch ratio and the full geometric mean published, so that I can audit the 3× criterion.
26. As an operator, I want short-input latency, throughput, peak RSS including native allocations, and scaling reported separately, so that I can assess workload trade-offs.
27. As a maintainer, I want profiles before optimization and before declaring a performance shortfall, so that changes address measured bottlenecks.
28. As a package user, I want observed platform tests and build/install evidence distinguished from CI configuration, so that support claims have evidence.
29. As a project owner, I want checkpoint exits and remaining limitations documented honestly, so that partial implementation is not reported as full acceptance.
30. As a project owner, I want a working compatibility-correct implementation and an explicit shortfall report if 3× remains unmet, so that performance never overrides correctness.

## Implementation Decisions

### Contract and native boundary

- Adopt sqlparse 0.6.1 as the pinned reference, runtime fallback, and source of canonical Python token types. The only supported public operation remains split, with sql, encoding defaulting to None, and strip_semicolon defaulting to False, all positional-or-keyword.
- Preserve return values, input handling, reference option truthiness, exception types, intentional error messages, malformed-input behavior, and observable quirks. Identical tracebacks are not required. Add no default SQL rejection rules or nesting limits.
- Completion requires native execution for all ordinary UTF-8-representable strings under the default lexer, including malformed inputs. Remove SQL-content exclusions incrementally after exact token, split, and routing verification. Remaining content exclusions mean incomplete native coverage.
- Retain fallback for reference-supported non-string inputs, lone-surrogate strings, and custom lexer configurations. Source-checkout fallback when the extension is absent cannot satisfy native acceptance.
- Detect clear, set_SQL_REGEX, add_keywords, default_initialization, and in-place registered keyword mutations, including same-size value replacements. Do not globally patch upstream methods. Concurrent mutation, arbitrary monkeypatching, and direct private attribute replacement are outside the guarantee.
- Retain private tokenizer and per-call actual-backend diagnostics; do not add a public tokenizer API, per-call logging, or global last-backend state.

### Native lexical data and engine

- Generate checked-in keyword/type tables reproducibly from the pinned reference. Preserve first-dictionary-wins precedence, source/version provenance, and licensing notices; add generated-table drift verification.
- Implement an ordered recognizer corresponding to upstream first-match rules, with explicit contextual and delimiter handlers. A generic SQL lexer, longest-match strategy, or dictionary vocabulary alone is insufficient.
- Cover complete relevant token categories, compound tokens, Python-compatible contextual/Unicode behavior, quoting, comments, and malformed delimiters. Do not infer compound recognition rules from every multiword dictionary key.
- Maintain a rule-by-rule reference mapping. Select a regex dependency only after verifying concrete semantics; regular expressions may support matching rules but cannot replace ordering or explicit unsupported semantics.
- Avoid repeated failed-delimiter suffix scanning and investigate adverse scaling. Preserve compact UTF-8 token spans and native computation without Python token objects or callbacks in scanning/splitting hot paths.
- Port the reference splitter closely, including compatible closing-keyword behavior, block types, state reset, parentheses, GO, whitespace/comment consumption, and stripping. Preserve reference quirks before structural optimization.
- Profile before optimizing dispatch, scanning, allocation, or binding costs. Preserve customization detection. GIL handling must preserve ownership and behavioral correctness; no parallel execution claim follows from the current implementation.

### Frozen acceptance collection

- Preserve current benchmark cases and historical subset results. Complete and freeze the collection before further performance optimization.
- Use six separately reported families: simple SELECTs, joins, nested subqueries, comments/comment attachment, Unicode identifiers/quoted text, and mixed procedural scripts.
- Use 1,000 and 10,000 script repetitions for each family, giving 12 batch cases. Record generation rules, hashes, bytes, repetitions, reference-returned statement counts, options, and exact expected outputs. Do not equate repetitions with returned statements or semicolon counts.
- The procedural template mixes routine declarations, BEGIN/END, nested blocks, IF/CASE, loops, quoted semicolons, comments, and a following ordinary statement. Validate and freeze reference outputs before implementing against them.
- Every acceptance case must match exactly and execute natively. Fallback is a failed native acceptance check, not a case to omit from timing aggregates.
- Evaluate at least 3× using the equally weighted geometric mean of all 12 reference/native complete public-call timing ratios, including dispatch and binding costs. Publish every ratio. Do not alter frozen inputs or compatibility to obtain a pass.
- Report one-repetition latency, throughput, fully materialized tokenizer comparisons, and native microbenchmarks separately from the batch aggregate.

### Execution and assessment

- Execute five evidence-backed checkpoints: freeze contract/corpus; complete tokenization; complete splitting/dispatch; verify/profile/optimize; assess completion.
- Tokenization evidence is a prerequisite for claiming splitter completion. Run relevant checks throughout execution rather than deferring correctness until final verification.
- Calibrate exact deterministic-case counts, extended-run budgets, and scaling checks from initial measurements. Record them before using the verification tiers as completion gates; they must cover the agreed behaviors.
- Measure reference and accelerated peak process RSS in isolated processes, including native allocations and baseline context. Report memory trade-offs without introducing a blanket memory-ratio acceptance threshold.
- Investigate large statements, deep nesting, adversarial delimiter runs, and input-size scaling. Crashes and unexplained severe scaling regressions block completion.
- Preserve the target of CPython 3.10–3.14 on Linux, macOS, and Windows through a practical CI matrix, plus build/install verification. Claim observed results only.
- Identify hardware, OS, Python/Rust versions, dependency versions, source revision, extension build profile, workload provenance, commands, measurements/variation, compatibility counts/exclusions, and confirmed bottlenecks in the final report.
- If full-workload speedup remains below 3× after measured optimization, deliver the working implementation and evidence with performance acceptance explicitly unmet. Do not call the full milestone accepted.

## Testing Decisions

### Accepted test seams

- The highest primary seam is the existing public split operation. Compare complete outputs or failures for identical calls against the pinned reference; test positional/keyword binding, decoding, stream behavior, options, and customization through that boundary.
- Use the existing private tokenizer seam for full ordered canonical token-type/value comparison, not input reconstruction or internal implementation assertions.
- Use existing per-call routing diagnostics to establish actual native versus fallback execution. Native eligibility alone is not execution evidence.
- These seams were accepted during the interview and the final plan confirmation. No new public API or lower-level testing interface is required by this specification.

### Coverage and prior art

- Extend the existing split, tokenizer, routing, and customization examples. Use pinned upstream lexer, splitter, regression, and applicable security/pathological tests with recorded provenance and licensing.
- Cover simple/long queries, joins/subqueries, comments/hints, line endings, quotes and dollar tags, placeholders, complete token vocabulary, procedural and transaction forms, parentheses, GO, empty input/statements, malformed delimiters, and both stripping modes.
- Cover Unicode boundaries/case/whitespace, embedded NUL, surrogate fallback, bytes/encodings/failures, streams at nonzero positions, unsupported inputs, argument binding, option truthiness, every supported customization method, same-size mutations, and restoration of defaults.
- Keep reference oddities as expected behavior. Test procedural malformed blocks, mismatched closing keywords, transaction forms, GO, and whitespace-sensitive closing phrases independently of the mixed performance template.
- Distinguish applicable splitting/pathological behavior from upstream grouping-only protections. Test stable-configuration concurrency without claiming concurrent mutation support.
- Minimize and retain every discovered mismatch as a regression. Record generated-case seeds and reproducible failures.

### Verification tiers and gates

- Every PR runs curated differentials, applicable upstream regressions, actual-routing assertions, input/error/customization coverage, and bounded deterministic generated cases with fixed seeds.
- Extended verification adds larger multi-seed runs, repeated/multithreaded calls, adversarial inputs, large statements/deep nesting, scaling, isolated RSS, complete public-call benchmarks, tokenizer timings, and native microbenchmarks.
- Require no unresolved differential mismatches in the verification corpus, no crashes, and no unexplained severe scaling regressions. Report denominators, pass rates, native/fallback counts, and exclusions rather than claim universal compatibility from finite samples.
- Complete applicable Python/Rust quality checks and build/install verification. CI configuration is not evidence that a job passed.
- Use pyperf end to end and Criterion for native measurements. Treat statistical warnings explicitly and do not impose noisy shared-runner timing gates. Verify performance on identified hardware with recorded build provenance.

## Out of Scope

- Parsing/grouping trees, formatting, validation, AST generation, query optimization, or dialect-semantic parsing.
- A supported public tokenizer iterator or its lazy exception-timing contract.
- Arbitrary monkeypatching, direct replacement of private lexer attributes, or concurrent lexer mutation.
- Identical tracebacks, PyPy, or free-threaded CPython support claims.
- A new blanket requirement to use less memory than the reference.
- Changing frozen cases or weakening compatibility to manufacture a passing speedup.
- Package publication and prebuilt-wheel distribution; these require a separate later decision.
- Claims of complete compatibility beyond the measured corpus and supported contract.

## Further Notes

- This specification refines the original milestone rather than replacing its compatibility obligations. The agreed completion boundary is stronger than the current content-based dispatch implementation.
- The accepted execution order and exit evidence are recorded in the [completion plan](milestone-1-completion-plan.md); the architectural trade-off is recorded in [ADR 0002](adr/0002-reference-derived-native-lexer.md). Use the [glossary](../GLOSSARY.md) to distinguish native routing, compatibility fallback, script repetitions, and returned statement counts.
- Current results and limitations are recorded in [benchmark evidence](../BENCHMARKS.md) and [compatibility evidence](../COMPATIBILITY.md). Neither the historical 33.30× narrow result nor the current 7.70× subset establishes complete acceptance.
- The final report must include architecture, changed files, executed checks, differential compatibility counts, all benchmark ratios and the aggregate, remaining limitations, measured bottlenecks, explicit 3× status, and a recommended next milestone. State precisely what works and remains if any criterion is incomplete.
