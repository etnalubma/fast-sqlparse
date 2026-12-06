# Milestone 2: sqlparse successor specification

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Status: accepted product contract, 2026-11-04; implementation and Linux final
acceptance delivered through S15. Derived
from the [accepted decisions](sqlparse-successor-decisions.md). The
[assessment](sqlparse-full-surface-assessment.md) describes evidence and
uncertainty; the [plan](sqlparse-successor-plan.md) defines execution order.
The 2026-11-05 review amendment names this Milestone 2 and narrows its initial
platform acceptance to Linux; the split-only Milestone 1 contract is unchanged.
The 2026-11-06 issue #54 amendment incorporates individually approved surface
decisions and a conditional, staged roadmap recommendation. Continuation through
the staged compatibility/runtime-independence roadmap was authorized in #65.
The Linux CPython matrix and final split acceptance are complete in #75/#76;
optional acceleration remains separately gated.

## Objective

Provide a maintained successor covering the agreed sqlparse 0.6.1 public and
extension surface, with explicit migration to `fast_sqlparse` and selective
native acceleration. Preserve observable behavior unless a divergence is
explicitly approved. Complete and assess the split-only Milestone 1 under its
existing contract; this specification does not expand that milestone.

## Required deliverables

1. **Owned foundation:** attributed Python components, hierarchical token types,
   token classes, exception types, lexer configuration, and filter infrastructure.
   Preserve upstream license/provenance obligations and project licensing.
2. **Parsing and trees:** `parse()` and `parsestream()` with reference-compatible
   inputs, outputs, iteration/failure behavior, grouping, inspection, navigation,
   mutation, parent links, identity relationships, and resource-limit behavior.
   Include reference-compatible calls to `TokenList._pprint_tree()` and its output.
3. **Formatting:** option validation/coercion, supported filters, exact output,
   serialization, interacting options, and state across multiple statements.
4. **Public tokenization and extensions:** supported lexer operations and filter
   interfaces, including customization changes and restoration. Python execution
   is acceptable for supported custom configurations.
5. **CLI:** `fast-sqlformat` and `python -m fast_sqlparse`, with the agreed
   upstream-compatible argument and behavior surface. Verify stdin/files,
   encodings, output, errors, exit status, and file effects. Provide an
   equivalent pre-commit hook for SQL files, with in-place reindentation by
   default and customizable arguments; verify installation and file effects.
6. **Migration and coverage:** explicit import/command migration, reproducible
   integration examples, complete surface classification, supported platforms,
   known limitations, dependency status, and separate native/performance claims.
7. **Individually agreed callable/data surface:** deliver the supported symbols,
   submodule paths, subclass seams and read-access guarantees in
   [issue #54 decisions Q5–Q90](sqlparse-successor-decisions.md#issue-54-feasibility-amendment--2026-11-06)
   and the [amended inventory](issue-50-surface-inventory.md). Include direct
   navigation/utilities, formatter helpers, `group` and all 25 individual passes,
   grouping-data reads, filter helper calls and specified class identities.
   Direct-call coverage supplements public-operation tests. The individually
   excluded internal APIs retain no separate direct-call/override guarantee,
   but their effects through supported operations remain required.
8. **Package identity and typing:** `__version__` identifies the successor
   distribution, separately from the compatibility reference. The approved
   `__all__` is `split`, `parse`, `parsestream`, `format`, `cli`, `engine`,
   `filters`, `formatter`, `sql`, `tokens` (an explicit difference from upstream).
   Install `py.typed`; retain adopted public-entry-point annotations using owned
   classes, without a fully annotated-library promise or new runtime restrictions.

CLI deliverables include callable `cli.create_parser()` and `cli.main(args=None)`.
Help/usage identify `fast-sqlformat`; `--version` prints only the successor
version. Hook ID and executable entry are `fast-sqlformat`, default args
`--in-place --reindent`, Python environment and SQL selection; actual release
version and hook example revision are later execution decisions.

The full-release coverage matrix must classify every discovered surface as
supported, intentionally excluded, or deferred, with rationale. Ambiguous
publicly accessible symbols require an explicit decision, not silent exclusion.
Deferred or excluded surfaces must appear alongside the full-coverage claim;
they must not conceal missing agreed deliverables.

## Compatibility boundaries

- Initially use Python-owned token objects as recorded in
  [ADR 0004](adr/0004-python-owned-successor-objects.md).
- Support documented object behavior and exported extension contracts, including
  direct child-list mutation where exposed by the reference. Arbitrary private
  replacement and internal monkeypatching are not guaranteed.
- Permit coexistence with upstream. Token objects/classes, exceptions, and
  mutable configurations form separate families; cross-package interchangeability
  and shared lexer state are not promised. Custom filters must migrate imports.
- The existing `split()` observes upstream's default lexer configuration. Staged
  implementations retain that behavior until they switch split to the owned
  lexer; thereafter upstream configuration no longer affects split. Record the
  release/version boundary and document migration to `fast_sqlparse.lexer` for
  future maintainers. Test both sides of the transition and isolation after it.
- Preserve supported malformed-input behavior, input handling, reference errors,
  and configurable safeguards. An unfinished upstream feature initially retains
  its observable failure.
- A behavior-changing correction requires a reproducible witness, regression,
  old/new behavior, impact assessment, explicit approval, release notes, and an
  appropriate version boundary. There is no initial global compatibility mode.
- Runtime complexity improvements that preserve behavior are permitted. New
  rejection rules or changed limits require compatibility review.
- Supported helper quirks are part of compatibility: `remove_quotes('')` raises
  `IndexError`; `utils.offset`/`indent` do not restore state when the context body
  raises. The validator retains unknown option keys without promising effects,
  and overwrites `indent_char` from `indent_tabs`; direct stack construction
  retains its distinct behavior. Corrections require the divergence process.
- Explicitly support `OutputFilter._process` as the approved subclass seam and
  `TokenList._pprint_tree` calls. Supporting normal `NameAliasMixin` use on
  compatible token-list subclasses does not guarantee unrelated replacements of
  private name helpers. The approved grouping tuples and class match attributes
  support reads, not replacement as built-in customization. Documented grouping
  limits remain writable; dynamic canonical token descendants remain supported.

## Acceptance contract

Each completed stage requires the applicable full pinned upstream tests plus
targeted differential evidence, explicit exclusions, no unresolved mismatches
within its claimed corpus, and reproducible integration workflows. Structural
comparison must inspect token classes, group shape, values/types, parent
relationships, navigation, and mutation sequences; flattened SQL is insufficient.
Run the upstream baseline separately from an applicable successor-targeted run.
Record the import adaptation or harness and verify that the latter exercises
`fast_sqlparse`, including its corresponding classes and extension points; a
passing run against the reference alone does not count. Report collected and
executed counts, exclusions, and failures for each run.

Keep the original upstream xfail markers in the adapted suite and explicitly
report the two xfail and one xpass outcomes. Add independent behavioral assertions
for active `right_margin` failure, Python-output multi-statement quoted whitespace,
and the observed successful comment/newline regression. A mark is not evidence of
successor compatibility and must not mask a mismatch in supported behavior. Keep
the adaptation manifest reconciled to all 540 reference node IDs; report additional
direct-helper, mutation, extension, coexistence and installed-integration tests
separately. Newly discovered ambiguous APIs require individual scope decisions.

Full successor acceptance additionally requires:

- All agreed deliverables complete and the coverage matrix reviewed.
- Clean installation and supported operation with upstream sqlparse absent at
  runtime; the pinned reference remains a development/test dependency.
- Isolated lexer/configuration behavior when both packages are installed.
- CLI effects and migration examples verified.
- Resource regression checks appropriate to the expanded surface, with crashes
  and unexplained severe scaling failures resolved before acceptance.
- Successful successor tests and clean installed-package checks on Linux for
  each of CPython 3.10, 3.11, 3.12, 3.13, and 3.14. Verify installation and
  supported operation without upstream installed in each clean environment.
  Matrix configuration is not evidence of a successful run.
- A fresh final-release-build split acceptance measurement, after any
  split-affecting changes, that meets the existing
  ≥3× equally weighted geometric mean across all 12 frozen batches, with exact
  outputs and native routing for every batch. Retain complete public-call timing,
  provenance, and per-batch results under a fresh evidence path.
- Published compatibility, routing/native coverage, time, memory, and remaining
  gaps, without inferring one claim from another.

Milestone 1 retains its own independent split performance and platform acceptance
criteria. New operations have representative end-to-end benchmarks and no
inherited universal 3× requirement. Set new targets only after profiling. Use
fresh evidence paths; preserve frozen corpora, historical reports, and provenance.

### Feasibility recommendation and first checkpoint

Issue #54 recommends a conditional go for staged owned compatibility/independence,
no-go for shipping the current reference-backed bridge, and conditional go for
later production-bridge investigation. Initial parse/format performance may
resemble the reference. A native bridge is not a prerequisite for the full
successor claim; selecting/shipping one requires compatible routing, owned-tree
behavior and complete-call time/memory evidence against the owned baseline.

The approved provisional delivery envelope is 12–24 engineer-weeks for one
experienced engineer substantially full-time, excluding optional acceleration;
it is not measured throughput or a deadline. The [plan](sqlparse-successor-plan.md#revised-effort-and-first-checkpoint)
defines the first owned-foundation checkpoint and re-estimation/continuation gate.
That checkpoint preserved upstream-observing split behavior and verified owned
tokenization, families/configuration isolation and applicable installed
successor-targeted tests with a negative import-origin control. Separate
implementation authorization was required before starting; #60 authorized the
checkpoint and #65 subsequently authorized the staged continuation.

## Release and maintenance rules

Staged releases may expose completed stages with precise supported scope,
limitations, dependency status, and native coverage. Reserve the full successor
claim for the complete acceptance boundary and explicitly qualify the initial
claim as Linux-only. macOS and Windows builds, testing, and support claims are
deferred to [issue #49](evidence-access.md#historical-development-records);
that follow-up does not block Linux-only Milestone 2 acceptance. Maintaining
Python/fallback paths is part of ownership, not an exemption from supported
behavior investigation. This specification creates no guaranteed
incident-response deadlines.

## Outside the initial contract

- SQL validation, semantic ASTs, query optimization, and dialect-semantic parsing.
- Native execution of every API or custom lexer/filter.
- Cross-package object interchangeability or transparent `sqlparse` namespace
  replacement.
- True bounded-memory input streaming beyond reference behavior.
- macOS/Windows and PyPy/free-threaded Python support claims, and arbitrary
  internal monkeypatching, in the initial Milestone 2 release.

Release version numbering, publication mechanics, exact acquired-source layout,
and new performance targets are later execution decisions. Publishing issues,
packages, commits, or PRs requires explicit authorization.
