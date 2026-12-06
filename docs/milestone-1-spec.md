# fast-sqlparse — Milestone 1: Native tokenization and statement splitting

Publication status: original local specification. This document synthesizes the original milestone request and the two accepted design-interview rounds. The partial implementation and three accepted completion-planning rounds are addressed by the [completion specification](milestone-1-completion-spec.md) and [execution plan](milestone-1-completion-plan.md). Acceptance remains pending; this specification is a contract, not evidence of completion.

## Problem Statement

Applications splitting large SQL batches incur substantial execution time and Python object overhead with sqlparse. They need faster statement splitting without changing results, input handling, or permissive treatment of malformed SQL. A generic SQL parser is not a substitute: the compatibility specification is the observable behavior of sqlparse 0.6.0, including token recognition precedence and splitting quirks.

## Solution

Deliver an installable Python package backed by a native Rust tokenizer and statement splitter. Ordinary supported inputs under the default lexer configuration execute natively; a compatibility layer preserves reference behavior for custom lexer configurations and inputs unsuitable for native UTF-8 representation.

Demonstrate splitting equivalence and tokenization equivalence across a reproducible corpus. Target at least 3× end-to-end batch-splitting speedup, with all dispatch and binding costs included. Deliver tests, repeatable benchmarks, CI, and documentation that distinguish demonstrated compatibility from unsupported behavior and measured performance from targets.

## User Stories

1. As a Python application developer, I want to install fast-sqlparse as a normal Python package so that I can use the native implementation without bespoke integration.
2. As a sqlparse user, I want the same split signature and positional argument semantics so that existing calls retain their meaning.
3. As a sqlparse user, I want the same ordered statement strings so that replacing splitting does not change downstream behavior.
4. As a sqlparse user, I want both semicolon-stripping modes to match the reference so that punctuation and trailing comments remain compatible.
5. As an application developer, I want bytes and text streams handled like the reference so that decoding and stream consumption remain predictable.
6. As an application developer, I want invalid arguments and decoding failures to retain reference exception behavior so that existing error handling works.
7. As an international application developer, I want Unicode identifiers, whitespace, and text preserved exactly so that data is not normalized or corrupted.
8. As a Python developer, I want lone surrogates handled through compatibility fallback so that valid Python string content is not rejected merely by the Rust boundary.
9. As a database-tool developer, I want semicolons inside quotes and comments ignored as statement boundaries so that scripts split correctly.
10. As a PostgreSQL user, I want dollar quotes and procedural blocks to follow reference behavior so that stored routines remain intact where upstream keeps them intact.
11. As a database-tool developer, I want nested parentheses, CASE expressions, transactions, and procedural constructs handled compatibly so that splitting respects the upstream state machine.
12. As a developer processing incomplete SQL, I want permissive malformed-input behavior so that the library remains useful without SQL validation.
13. As a sqlparse user, I want empty input, whitespace-only input, comment-only input, and empty statements preserved according to the reference so that edge cases are predictable.
14. As a lexer customizer, I want supported changes to the default lexer recognized automatically so that native acceleration does not silently bypass my configuration.
15. As a lexer customizer, I want in-place changes to registered keyword dictionaries recognized so that same-size value replacements are not missed.
16. As a maintainer, I want complete token-type and value comparisons so that reconstructed SQL alone cannot hide lexical incompatibilities.
17. As a maintainer, I want every discovered incompatibility captured in a regression test so that fixes remain durable.
18. As a developer handling untrusted SQL, I want pathological and security-regression inputs tested so that acceleration does not introduce crashes or severe scaling regressions.
19. As a concurrent application developer, I want repeated and multithreaded calls to be reliable so that ordinary shared use does not corrupt state.
20. As a performance evaluator, I want proof that acceptance cases actually execute natively so that fallback cannot masquerade as a working accelerator.
21. As a performance evaluator, I want frozen representative workloads and end-to-end measurements so that speedup claims reflect actual Python calls.
22. As an operator, I want latency, throughput, peak memory, and scaling reported so that I can judge trade-offs for my workload.
23. As a maintainer, I want native microbenchmarks and baseline profiles so that optimization follows measured bottlenecks.
24. As a package user, I want CI-backed support for the agreed Python versions and operating systems so that installation claims have evidence.
25. As a package user, I want explicit limitations and remaining differences so that I can assess compatibility before adoption.
26. As a project owner, I want an honest performance shortfall report if 3× is not reached so that compatibility is never sacrificed to a benchmark.

## Implementation Decisions

### Reference and package boundary

- Pin sqlparse 0.6.0 as both the differential oracle and a runtime dependency. Use its canonical Python token types and its implementation for compatibility fallback.
- The supported public operation is split, with parameters sql, encoding defaulting to None, and strip_semicolon defaulting to False, all positional-or-keyword.
- Preserve Python argument binding, reference truthiness behavior, return types, input handling, exception types, and intentional error messages. Identical tracebacks are not required.
- Accept reference-supported strings, bytes, and text streams. Preserve reference decoding and stream-read semantics rather than introducing general file-like duck typing.
- Handle lone-surrogate strings through fallback when they cannot enter the native UTF-8 representation. Preserve embedded NUL and ordinary Unicode without normalization.
- Provide a private tokenizer interface for differential testing and benchmarking. Public lazy iterator semantics and exception timing for tokenization are deferred.

### Native engine

- Use Rust edition 2024, PyO3, and maturin, with separate Rust source, Python package, test, and benchmark areas.
- Implement ordered native token recognition, preserving exact token text, boundaries, keyword classification, and the relevant upstream token-type hierarchy.
- Store internal token spans as UTF-8 byte offsets with compact token kinds; avoid one owned string per token where possible.
- Explicitly implement Python regex semantics that the selected Rust machinery cannot express. Do not substitute a generic SQL grammar or sqlparser-rs.
- Port the upstream token-driven splitting state machine, including parentheses, block nesting, semicolons, GO behavior, comment attachment, whitespace handling, and semicolon stripping.
- Preserve observed quirks, including case-sensitive GO handling and whitespace-sensitive closing-keyword behavior where confirmed against the reference.
- Produce final statement strings from native input spans where compatible. Keep native computation independent of Python token objects and avoid callbacks in scanning and splitting hot paths.
- Expose a private native extension through a minimal Python compatibility layer. Detach from the interpreter during substantial Rust-only work when ownership and lifetimes make that safe.
- Add no new default SQL rejection rules or nesting limits.
- Completion requires native routing for all ordinary UTF-8-representable strings under the default lexer, including malformed input. Remove SQL-content routing exclusions after differential verification; remaining exclusions mean incomplete native coverage.
- Generate checked-in keyword/type tables reproducibly from the pinned reference, preserving dictionary precedence, provenance, and licensing notices. Implement ordered recognition with explicit contextual/delimiter handlers and port splitter transitions closely before structural optimization; see the completion specification for the accepted strategy.

### Custom lexer compatibility

- Automatically detect changes made through clear, set_SQL_REGEX, add_keywords, and default_initialization, plus in-place changes to registered keyword dictionaries.
- Do not rely solely on dictionary identity or size; changing an existing keyword's classification must be detected.
- Do not globally patch upstream methods to track mutations.
- Fall back whenever equivalence to the native default configuration cannot be established. Include detection overhead in end-to-end performance results.
- Concurrent lexer mutation, direct replacement of private lexer attributes, and arbitrary monkeypatching are outside the guaranteed contract.
- Provide private routing diagnostics sufficient to establish native versus fallback execution without per-call logging or global last-backend state.

### Performance acceptance

- Before native implementation, establish baseline timings, profiles, memory measurements, and scaling using a pinned reproducible environment.
- Freeze deterministic acceptance inputs before further optimization. Use six separate families: simple queries, joins, nested subqueries, comments/comment attachment, Unicode, and mixed procedural scripts, each at 1,000 and 10,000 script repetitions. Record reference-returned statement counts separately from repetitions and semicolon counts, along with bytes, hashes, options, generation rules, and exact expected outputs. Preserve existing cases and historical subset results.
- Evaluate the 3× target using the equally weighted geometric mean of reference-to-native end-to-end split timing ratios across all 12 frozen batch cases; publish every individual ratio as well.
- Require exact splitting equivalence and verified native routing for the ordinary-string, default-configuration acceptance corpus.
- Measure tokenizer comparison separately, materializing complete Python-visible token results on both sides. Native-only measurements supplement rather than replace end-to-end evidence.
- Use pyperf for Python measurements and Criterion for native microbenchmarks. Report short-input latency, throughput, peak memory, and scaling separately from the acceptance aggregate.
- Report hardware, operating system, Python and Rust versions, dataset sizes, measurement commands, baseline and native timings, ratios, memory changes, and compatibility counts. Memory reporting must make clear whether native allocations are included.
- Profile and optimize confirmed bottlenecks if the target is missed. If it remains unmet, deliver the working package and label the performance criterion not achieved; do not weaken compatibility or change the frozen workload to manufacture a pass.

### Tooling and support

- Use uv for Python environment management, pytest for tests, Ruff for Python quality checks, and cargo fmt and cargo clippy for Rust checks.
- Target CPython 3.10–3.14 on Linux, macOS, and Windows using a practical CI matrix covering the supported versions and platforms.
- CI must run compatibility tests, quality checks, and package build/install verification. Only claim observed CI and benchmark results.
- Deliver setup, usage, architecture, limitations, compatibility evidence, and measured benchmark documentation, alongside the installable package and repeatable harnesses.

## Testing Decisions

### Test boundaries

- The highest primary boundary is the public split operation: compare full outputs or failures against the pinned reference for identical calls.
- The private tokenizer boundary compares complete ordered sequences of canonical token types and exact values. Reconstructing input text alone is insufficient.
- Private routing diagnostics establish whether compatibility dispatch selected the native or reference implementation. These diagnostics must reflect actual routing, not merely eligibility estimates.
- These boundaries were accepted during the design interview. The repository has no existing implementation or test suite to reuse; upstream lexer, splitter, regression, and security tests provide prior art.

### Required coverage

- Short and long SELECTs; multi-statement scripts; joins; nested subqueries; large batches containing thousands of statements.
- Comments, comment hints, whitespace and line endings; single-, double-, backtick-, and dollar-quoted forms; semicolons within quoted text and comments.
- PostgreSQL procedural blocks, transaction forms, nested BEGIN/END, CASE, loops, parentheses, and GO separators.
- Empty, whitespace-only, comment-only, malformed, and incomplete input; unmatched delimiters and punctuation; both semicolon-stripping modes.
- Unicode token boundaries, identifiers and case behavior, Unicode whitespace, embedded NUL, and lone-surrogate fallback.
- Valid and invalid bytes, explicit and implicit encodings, text streams at nonzero positions, unsupported input types, positional/keyword binding, and non-boolean option truthiness.
- Each supported lexer customization method; mutation of registered keyword values without size changes; repeated configuration changes and restoration of defaults.
- Repeated calls and multithreaded calls under a stable lexer configuration; avoid claiming support for concurrent configuration mutation.
- Very large statements, deep nesting, adversarial delimiter runs, and applicable upstream security/pathological-complexity cases. Distinguish splitting regressions from upstream grouping-only protections.
- Use property-based differential testing and fuzzing where useful, preserving seeds or minimized failing examples. Turn every discovered incompatibility into a regression case.
- Use bounded deterministic generated cases in every-PR verification and larger multi-seed, adversarial, concurrency, scaling, and measurement runs in extended verification. Calibrate and record exact counts and runtime budgets from initial measurements before declaring those tiers completion gates.
- Measure peak process RSS in isolated processes with baseline context, including native allocations. No blanket memory-ratio threshold is added; crashes and unexplained severe scaling regressions block completion.

### Evidence and gates

- Inspect the pinned lexer, keyword tables, splitter, filter stack, token definitions, and relevant tests before implementation; executable differential tests resolve source-derived assumptions.
- Verify tokenization equivalence before building on it for native splitting. Run relevant tests after each implementation step and the complete suite before final reporting.
- Require no unexplained differential mismatches in the supported corpus. Report test counts, pass rates, exclusions, and remaining differences rather than claiming universal compatibility.
- Treat performance measurements as measured evidence on identified hardware; do not substitute unstable shared-runner timing thresholds for the reproducible benchmark report.

## Out of Scope

- Token grouping, Python Statement or Identifier trees, full parse compatibility, and formatting.
- SQL validation, AST generation, query optimization, and dialect-specific semantic parsing.
- A supported public tokenizer iterator API in this milestone.
- Arbitrary monkeypatching, direct private lexer attribute replacement, and concurrent lexer configuration mutation.
- Identical Python tracebacks.
- PyPy and free-threaded CPython support claims.
- A requirement to publish prebuilt wheels; distribution is a separate release decision.
- Compatibility claims beyond evidence gathered against the pinned reference and documented support contract.

## Further Notes

- Implement incrementally: reference inspection and baseline fixtures; native tokenizer and equivalence checks; native splitter and equivalence checks; Python integration; complete verification; measured optimization; final documentation. Minimal bindings may be introduced earlier when necessary to exercise differential tests.
- The accepted design is also recorded in the project glossary, milestone decision record, and the reference-compatible-dispatch ADR.
- The final completion report must describe architecture, changed files, executed checks and results, differential pass rate, benchmark results, remaining limitations, bottlenecks, whether 3× was achieved, and a recommended next milestone. If incomplete, distinguish precisely what works from what remains.
- The completion specification is the publication artifact for the remaining work. Its publication status is recorded there; creating or updating local documentation does not itself publish an issue or satisfy implementation gates.
