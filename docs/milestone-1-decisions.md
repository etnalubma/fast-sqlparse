# Milestone 1 design decisions

Status: the original two rounds were accepted and synthesized into [the milestone specification](milestone-1-spec.md). A partial implementation now exists. Three completion-planning rounds and the consolidated plan were accepted on 2026-10-31; see the [completion plan](milestone-1-completion-plan.md) and [completion specification](milestone-1-completion-spec.md). Acceptance remains pending.

## Accepted: input and compatibility contract

- Public split signature: `split(sql, encoding=None, strip_semicolon=False)` with upstream positional and keyword argument binding.
- Preserve reference handling of strings, bytes, `io.TextIOBase`, decoding failures, and lone surrogates, using compatibility fallback where necessary.
- Preserve exception types and intentional error messages; identical tracebacks are not required.
- Preserve observed quirks, malformed-input behavior, and token hierarchy semantics. Do not add default rejection rules or nesting limits.
- Automatically honor supported changes to upstream's default lexer through fallback, including registered keyword dictionary mutations. Concurrent lexer mutation and arbitrary monkeypatching are outside the guarantee.
- Pin `sqlparse==0.6.0` as a runtime dependency for fallback and canonical Python token types. Native scanning and splitting have no Python callbacks in their hot paths.

See [ADR 0001](adr/0001-reference-compatible-dispatch.md).

## Accepted: performance evaluation

- Freeze a deterministic corpus before optimization: simple queries, joins/subqueries, comments, Unicode, and procedural statements.
- Acceptance batch sizes were originally described as 1,000 and 10,000 statements; the completion rounds refine these to script repetitions, with returned statement counts recorded separately.
- Report each workload separately. Evaluate the 3× target using the geometric mean of end-to-end split speedup ratios across the frozen batch cases.
- Require exact output equivalence for every case and include compatibility-dispatch overhead.
- Report short-input latency, tokenizer timing, scaling, and memory separately.
- Only report performance measurements from hardware actually benchmarked.

## Accepted: support matrix

- Target CPython 3.10–3.14 on Linux, macOS, and Windows, verified with a practical CI matrix.
- Prebuilt wheel distribution is a separate release decision.
- PyPy and free-threaded CPython are outside the initial support claim.

## Accepted: public surface

- `split()` is the only supported public operation in Milestone 1.
- Provide a private tokenizer interface for tests and benchmarks, returning canonical upstream token types and exact values.
- Verify complete token sequence equivalence; public iterator semantics, including lazy evaluation and exception timing, are deferred.

## Accepted: customization detection and routing evidence

- Automatically detect configuration changes through `clear`, `set_SQL_REGEX`, `add_keywords`, and `default_initialization`, plus in-place changes to registered keyword dictionaries.
- Dictionary identity and size alone are insufficient: replacing an existing keyword's token type must also be detected.
- Do not globally patch upstream methods to track changes.
- Fall back conservatively whenever configuration equivalence with the native default cannot be established.
- Direct replacement of private lexer attributes, arbitrary monkeypatching, and concurrent lexer mutation are outside the guaranteed contract.
- Provide private diagnostics sufficient for tests and benchmarks to establish native versus fallback routing, without per-call logging or global last-backend state.
- Require the ordinary-string, default-configuration acceptance corpus to use the native engine; verify fallback equivalence separately.

## Accepted: performance shortfall policy

- Profile and optimize confirmed bottlenecks before concluding that the 3× target is unmet.
- If the target remains unmet, deliver the working compatibility-correct package and measurements, explicitly label the performance criterion not achieved, and document the bottlenecks and next optimization work.
- Do not weaken compatibility or alter the frozen acceptance workload to obtain a passing result.

## Accepted: completion round 1 — scope and sequencing

- Complete every remaining Milestone 1 gate rather than treating the measured native subset as a completed milestone.
- Complete and freeze the acceptance workload before further performance optimization, preserving prior cases and historical subset results.
- Require exact token and split comparisons, both stripping modes, explicit native routing, applicable upstream regressions, and reproducible generated cases before enabling each native family.
- Establish missing correctness and routing coverage before profiling and optimization. Preserve same-size keyword-mutation detection throughout.
- End with an evidence-backed milestone assessment; publication and prebuilt-wheel distribution remain separate decisions.

## Accepted: completion round 2 — native boundary and verification

- Freeze six acceptance families: simple SELECTs, joins, nested subqueries, comments/comment attachment, Unicode, and mixed procedural scripts. Use 1,000 and 10,000 script repetitions, producing 12 equally weighted batch ratios in the geometric mean.
- Record bytes, repetitions, reference-returned statement counts, options, hashes, expected outputs, and actual backend separately.
- Generate checked-in keyword/type tables from the pinned reference, preserving dictionary precedence, provenance, licensing notices, and reproducible drift verification. See [ADR 0002](adr/0002-reference-derived-native-lexer.md).
- Require native execution for all ordinary UTF-8-representable strings under the default lexer, including malformed SQL. Remaining SQL-content exclusions mean incomplete native coverage.
- Port the reference splitter closely before structural optimization, including block closing, state reset, GO, and comment attachment.
- Use every-PR and extended verification tiers. Calibrate exact generated-case counts and runtime budgets from initial measurements, and record them before using the tiers as completion gates.

## Accepted: completion round 3 — recognition and exit gates

- Preserve first-match recognition order with explicit native contextual/delimiter handlers. Select any regex dependency only after checking concrete rule semantics; do not substitute a generic SQL lexer or longest-match tokenization.
- Mix declarations, nested blocks, IF/CASE, loops, quoted semicolons, comments, and a following ordinary statement in the procedural performance template. Test malformed blocks, closing mismatches, transactions, GO, and whitespace-sensitive phrases separately against reference behavior.
- Measure peak process RSS in isolated processes, including native allocations and baseline context. Report memory differences without a new blanket memory-ratio target.
- Investigate large statements, deep nesting, adversarial delimiters, and scaling. Crashes and unexplained severe scaling regressions block completion.
- Execute five evidence-backed checkpoints: freeze corpus; complete tokenization; complete splitting/dispatch; verify/profile/optimize; assess completion. Token evidence precedes claims of splitter completion; tests run throughout.
- If the complete workload remains below 3× after measured optimization, mark performance acceptance unmet rather than substitute the historical subset aggregate.

## Design frontier

The user confirmed the consolidated completion plan. No product boundary decisions remain open. Dependency selection, calibrated verification budgets, concrete scaling checks, and measured optimization choices remain implementation tasks. The completion checkpoints have not been executed by documenting these decisions.
