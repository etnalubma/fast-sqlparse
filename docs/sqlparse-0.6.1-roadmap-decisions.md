# sqlparse 0.6.1 roadmap decisions

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Status: accepted; shared understanding confirmed on 2026-11-02.
This records the completed roadmap assessment and settled decisions, not an
implemented reference upgrade or a passing 0.6.1 compatibility result.

Specification: [sqlparse 0.6.1 compatibility and maintenance](sqlparse-0.6.1-compatibility-spec.md),
published as [GitHub issue #29](evidence-access.md#historical-development-records)
with the `ready-for-agent` label.

## Settled decisions — 2026-11-02

1. Propose sqlparse 0.6.1 as the compatibility target for the current milestone,
   conditional on differential validation. Preserve historical 0.6.0 evidence.
   Retain the existing native-completion and performance requirements.
2. The initial reliability proposition is a maintained, compatible statement
   splitter. Parsing, formatting, token-tree APIs, and the CLI remain beyond the
   current milestone; expanding that surface requires a later product decision.
3. The compatible split API preserves the adopted reference's observable results
   and errors, including known bugs. Behavior-changing corrections require a
   separate future decision. Compatibility does not require reproducing upstream
   runtime complexity; pathological resource use remains a reliability concern.
4. Add a bounded 0.6.1 migration checkpoint before final compatibility and
   performance acceptance, allowing native-completion work to continue. Validate
   frozen reference cases, public results and errors, tokens, customization, and
   routing; update the pin, provenance checks, and contract together. Investigate
   every observed difference and revisit migration scope if needed. Generate
   separately identified 0.6.1 evidence rather than relabeling 0.6.0 results.
5. Maintenance covers every supported call to the public split API, including
   calls executed by the Python fallback. Investigate supported fallback failures
   and explicitly decide the remedy. A fork or maintained copy is not required
   immediately; consider one when a demonstrated defect requires it.
6. Start with best-effort maintenance backed by published evidence, without
   guaranteed response or fix deadlines. Publish the supported API, reference
   version, tested platform matrix, bug-reporting and private security-reporting
   routes, known limitations, and release changes. Capture confirmed
   supported-scope defects as reproducible regression cases. Distinguish public
   compatibility, native routing, and performance evidence.

## Evidence informing these decisions

sqlparse 0.6.1 was published on November 1, 2026 and announced the end of upstream
maintenance. Inspection of the tagged 0.6.0-to-0.6.1 diff identified no changes to
the lexer, keyword tables, statement splitter, or public split implementation.
The changed newline-serialization helper is used by formatting, outside the
ordinary split execution path. This is source-inspection evidence, not a passing
differential run against 0.6.1.

- [Release metadata](https://pypi.org/pypi/sqlparse/0.6.1/json)
- [Tagged changelog](https://github.com/andialbrecht/sqlparse/blob/0.6.1/CHANGELOG)
- [Release comparison](https://github.com/andialbrecht/sqlparse/compare/0.6.0...0.6.1)

The repository's effective reference remains 0.6.0 until the migration is
implemented and validated. Existing evidence must not be relabeled as 0.6.1
evidence. A 0.6.1 performance claim requires measurement against that reference.

## Roadmap impact

Source inspection suggests a bounded reference-and-validation migration rather
than a native engine redesign. No implementation effort estimate or passing
0.6.1 compatibility result has yet been established. Native-completion work can
continue, but final acceptance must use the adopted reference. The migration
checkpoint includes updating the reference contract, dependency and provenance
checks, validating behavior, and retaining separately identified evidence.

The additional release-readiness work is the public maintenance contract and its
reporting routes, scope, platform evidence, limitations, and regression process.
This does not expand the current milestone into a replacement for sqlparse's
formatting or parsing APIs. Existing native-completion and performance gates
remain in force.

## Next execution step

Use these accepted decisions as the brief for updating the executable roadmap
with the migration checkpoint and maintenance release-readiness work. No further
design questions are open within this assessment's scope.
