# Adopt sqlparse 0.6.1 and establish split-only maintenance

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Status: accepted specification, synthesized from six approved decisions and final
shared-understanding confirmation on 2026-11-02. Specifies future work; it does
not establish an implemented upgrade or passing 0.6.1 acceptance results.

Implementation update (2026-11-04): dependency/provenance migration and local
differential/native validation are recorded in the
[migration report](sqlparse-0.6.1-migration.md). The accepted decisions below are
retained as the specification's original baseline. Final milestone assessment
remains outstanding.

Reporting amendment (2026-11-04): the maintainer requested local security reports
instead of email. The [local-file workflow](../SECURITY.md) and Git-ignored
`reports/security/issue-29.md` replace the pending private-contact deliverable for
this checkpoint. No email configuration or external submission service is required.

Published as [GitHub issue #29](evidence-access.md#historical-development-records)
with the `ready-for-agent` label.

## Problem Statement

Developers adopting fast-sqlparse need fast, predictable statement splitting
against the final sqlparse release and a clear maintenance owner. sqlparse 0.6.1,
published November 1, 2026, announced the end of upstream maintenance. The current
fast-sqlparse contract, runtime dependency, generated-data provenance, and frozen
evidence target 0.6.0.

Source inspection identified no changes to upstream lexer rules, keyword tables,
statement splitting, or the public split implementation between these releases.
That observation does not prove differential compatibility. Silently changing a
dependency or relabeling existing measurements would leave users unable to tell
which behavior and performance claims were actually verified.

Maintenance also needs an explicit boundary: a maintained statement splitter is
not automatically a maintained replacement for upstream formatting and parsing.
Supported calls that use compatibility fallback nevertheless remain part of this
project's public responsibility.

## Solution

Add a bounded migration checkpoint targeting sqlparse 0.6.1 before final milestone
compatibility and performance acceptance. Validate behavior, investigate every
observed difference, and update the reference contract, dependency, and provenance
checks together. Preserve 0.6.0 historical evidence and identify all new evidence
by its actual reference version.

Continue native-completion work with existing acceptance requirements. Establish
a best-effort maintenance contract for the supported public split API across
native and fallback execution, backed by documented reporting routes, tested
platform evidence, known limitations, and reproducible regressions.

## User Stories

1. As an application developer, I want compatibility with the final sqlparse release, so that my migration does not depend on a superseded reference.
2. As a caller, I want the existing split signature and argument binding preserved, so that my call sites continue to work.
3. As a caller, I want complete ordered statement strings preserved, so that downstream execution receives the same statements.
4. As a caller, I want both semicolon modes and supported option truthiness preserved, so that punctuation handling remains compatible.
5. As a caller handling malformed SQL, I want reference behavior preserved, so that maintenance does not introduce new rejection rules.
6. As a caller handling bytes, streams, or unusual strings, I want supported input handling and failures preserved, so that fallback remains compatible.
7. As a lexer customizer, I want supported configuration changes and restoration detected, so that native routing respects my rules.
8. As a user, I want known upstream quirks preserved in the compatible API, so that fixes do not silently change my results.
9. As a maintainer, I want every reference-version difference investigated, so that an apparently small upgrade cannot conceal a contract change.
10. As a maintainer, I want exact tokenization comparisons, so that matching split results cannot hide lexical drift.
11. As a maintainer, I want actual per-call routing evidence, so that fallback cannot masquerade as native equivalence.
12. As a maintainer, I want dependency, generated data, and provenance checks aligned with the adopted reference, so that checks validate the intended release.
13. As an auditor, I want historical 0.6.0 evidence retained, so that earlier claims remain reproducible.
14. As an auditor, I want newly collected evidence labeled with its actual reference and build provenance, so that results cannot be mistaken for older measurements.
15. As a performance evaluator, I want the frozen acceptance workload preserved, so that the reference migration does not select easier cases.
16. As a performance evaluator, I want new measurements against 0.6.1, so that a 0.6.1 speedup claim has direct evidence.
17. As a roadmap contributor, I want native-completion work to continue during migration, so that reference adoption does not require an unnecessary engine redesign.
18. As a project owner, I want a migration checkpoint before final acceptance, so that the milestone finishes against one coherent reference.
19. As a user, I want maintenance ownership for supported fallback calls, so that a dependency boundary does not leave my bug unowned.
20. As a user processing difficult inputs, I want pathological resource use investigated, so that compatibility does not require reproducing upstream inefficiency.
21. As a bug reporter, I want a documented reporting route and scope, so that I can submit an actionable supported-surface defect.
22. As a security reporter, I want a documented private reporting route, so that sensitive reports reach the project privately.
23. As a maintainer, I want confirmed supported-scope defects retained as reproducible regressions, so that subsequent releases do not repeat them.
24. As a package user, I want tested platforms distinguished from configured CI coverage, so that I can assess actual support evidence.
25. As a user, I want known limitations and release changes published, so that I can judge upgrades accurately.
26. As a project owner, I want a best-effort maintenance commitment without fixed response deadlines, so that the published promise matches available capacity.
27. As a developer seeking formatting or parsing support, I want the split-only boundary explicit, so that I do not mistake this release for a full sqlparse successor.

## Implementation Decisions

- The target is sqlparse 0.6.1, conditional on differential validation. The
  effective reference remains 0.6.0 until the migration is implemented and
  validated; documentation must distinguish the target from observed status.
- Retain the existing public split interface, supported input and customization
  contract, native boundary, and compatibility fallback. Add no new public API.
- Preserve the adopted reference's observable results and errors, including
  quirks and known bugs. Behavior-changing corrections require a separate
  decision; do not silently incorporate unreleased upstream proposals.
- Compatibility does not require identical runtime complexity. Investigate
  pathological resource use without introducing new default rejection rules or
  otherwise silently changing the supported behavioral contract.
- Update runtime dependency and lock data, reference-version guards, generated
  lexical-data provenance, upstream-source acquisition/inventory, verification
  harness metadata, and reference-contract documentation coherently. Retain
  upstream licensing and attribution. Even byte-identical generated tables need
  truthful source/version provenance.
- Preserve frozen inputs, historical expected outputs, acquired sources, and
  recorded 0.6.0 results. Collect separately identified 0.6.1 validation evidence;
  do not overwrite or relabel historical artifacts. Use explicit versioned
  provenance where reference data differs, rather than weakening integrity checks.
- Compare frozen reference cases under 0.6.1. Investigate every observed
  difference and retain reproducible witnesses. Revisit migration scope if a
  real contract difference emerges; do not silently rewrite expectations to pass.
- Add the migration checkpoint before final compatibility and performance
  acceptance. Native-completion work may continue. A passing reference migration
  is distinct from passing strict native acceptance: pre-existing native gaps
  remain explicit and cannot be hidden by fallback.
- Retain all existing milestone acceptance requirements, including native
  execution of the full ordinary-string boundary and the frozen 12-batch
  workload. Retain the at-least-3x equally weighted geometric-mean end-to-end
  speedup criterion and existing shortfall-reporting policy. Make a 0.6.1
  performance claim only from measurements against 0.6.1 after correctness and
  native-routing prerequisites pass.
- Own supported public split failures across both execution routes. Investigate
  confirmed fallback defects and explicitly decide a remedy. A maintained copy
  or fork is a possible later response to a demonstrated need, not an immediate
  deliverable or an automatic expansion into upstream's entire API.
- Publish the supported API and exclusions, adopted reference, tested platform
  matrix, bug-reporting route, private security-reporting route, known
  limitations, and release changes. The commitment is best effort, without
  guaranteed response or fix deadlines.
- Capture confirmed supported-scope defects as reproducible regression cases.
  Separate public compatibility, native equivalence/routing, and performance
  claims in reports. Report measured platform results rather than infer support
  from configured jobs.
- Integrate the checkpoint and maintenance release-readiness obligations with
  the existing milestone roadmap, preserving its native implementation sequence
  and final assessment obligations.

## Testing Decisions

- Reuse the already-approved seams: public split behavior is the primary seam;
  the private tokenizer supplies exact canonical token-type/value comparisons;
  existing call-scoped routing diagnostics prove actual execution. No additional
  public testing interface is needed.
- Test externally observable behavior, not recognizer implementation details.
  Compare complete ordered outputs or failures for identical reference and
  accelerated calls, both semicolon modes, argument binding, option truthiness,
  encoding/stream handling, malformed input, Unicode, surrogate fallback,
  supported customization, and restoration to defaults.
- Extend existing public differential, tokenizer, customization, and acceptance
  tests. Reuse deterministic generated cases, applicable upstream regressions,
  and frozen corpus integrity checks. Preserve seeds, source provenance, and
  licensing. Source-diff inspection is supporting evidence, never a substitute
  for executing these checks.
- Record the old/new reference comparison independently of native gaps. Include
  the exact input/options and old reference, new reference, accelerated result
  or failure, and execution route for each relevant mismatch. Preserve original
  witnesses alongside minimized regressions.
- Retain the acceptance harness distinction between integrity/reference checks,
  diagnostic baseline runs, and strict native acceptance. A successful baseline
  or public comparison through fallback must not satisfy native acceptance.
- Verify generated-data drift, provenance consistency, historical artifact
  integrity, and rejection of incompatible timing provenance using the existing
  generator and harness checks.
- Run applicable Python/Rust quality checks and rebuilt-extension/install
  verification. Use existing verification tiers for repeated calls,
  stable-configuration concurrency, adversarial scaling, and isolated-process
  memory; retain their existing completion requirements.
- Collect final performance evidence with a release build, matching source and
  extension provenance, all required batch ratios, variation, and the complete
  aggregate. Do not time a partial or fallback-containing collection as passing
  native acceptance.
- Verify maintenance documentation gives usable reporting routes and accurately
  states scope, reference version, observed platform coverage, limitations, and
  best-effort commitments. No numerical response-time SLA is introduced.

## Out of Scope

- Parsing/grouping, formatting, token-tree APIs, a public tokenizer, validation,
  or a CLI expansion.
- Automatically adopting open upstream fixes that change splitting behavior.
- An immediate fork, vendoring of the whole dependency, or assumption of
  maintenance responsibility for every upstream API or backlog item.
- Guaranteed response/fix deadlines, paid support, or a new funding model.
- Relabeling historical measurements, changing frozen workloads to manufacture
  acceptance, weakening native-routing requirements, or lowering the speedup gate.
- New concurrent lexer mutation, arbitrary monkeypatching, platform, interpreter,
  or publication promises beyond the existing milestone scope.

## Further Notes

- This specification refines the existing milestone's reference target and
  maintenance release readiness. It does not mark existing native-completion
  work as done or assert universal compatibility from finite checks.
- The accepted roadmap decisions from the completed interview are the source of
  this specification. Existing [completion requirements](evidence-access.md#historical-development-records)
  continue to apply; their 0.6.0 target must be reconciled when the migration is
  implemented, without rewriting historical evidence.
- Related roadmap: [parent #6](evidence-access.md#historical-development-records),
  native-completion work #14-#15, verification/platform work #16-#18, profiling
  and optimization #19-#20, and final assessment #21. This specification adds a
  checkpoint before final acceptance rather than replacing those deliverables.
- Upstream sources: [release metadata](https://pypi.org/pypi/sqlparse/0.6.1/json),
  [tagged changelog](https://github.com/andialbrecht/sqlparse/blob/0.6.1/CHANGELOG),
  and [release comparison](https://github.com/andialbrecht/sqlparse/compare/0.6.0...0.6.1).
- No implementation effort estimate, differential pass, or 0.6.1 performance
  result has been established by this specification-writing task.
