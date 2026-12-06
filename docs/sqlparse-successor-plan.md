# Milestone 2: sqlparse successor execution plan

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Status: accepted direction, 2026-11-04; issue #54 synthesis amendment, 2026-11-06.
Phase 0 feasibility and implementation authorization are complete. S1–S15 are
delivered; the final Linux acceptance is recorded in
[the S15 report](successor-s15-acceptance.md).
This plan is the execution map; the specifications define the unchanged exit
criteria.
The [specification](sqlparse-successor-spec.md) defines acceptance and the
[decisions](sqlparse-successor-decisions.md) record approved trade-offs.
The 2026-11-05 review amendment names this plan Milestone 2 and makes its initial
release Linux-only; cross-platform follow-up is tracked in
[issue #49](evidence-access.md#historical-development-records).
The maintainer approved [decisions Q1–Q94](sqlparse-successor-decisions.md#issue-54-feasibility-amendment--2026-11-06)
and authorized the staged compatibility/runtime-independence roadmap in issue
#65, subject to its stated planning and compatibility boundaries. Optional
production acceleration remains outside scope without separate approval.

## Relationship to current work

Preserve the [Milestone 1 completion plan](milestone-1-completion-plan.md) and
its acceptance criteria. Its [assessment](milestone-1-assessment.md) records an
outstanding platform-evidence gap; Milestone 2's Linux-only gate does not change
that result or its cross-platform criteria. Successor research can inform later
work without changing the Milestone 1 finish line. Determine current issue and
dependency status at execution time rather than assuming completion.

## Phase 0 — Feasibility and scope calibration

Historical provisional budget: 1–2 engineer-weeks for one experienced engineer
working substantially full-time. It is not measured elapsed effort or a deadline.

### A. Inventory and baseline

- Acquire the complete pinned upstream suite with provenance and license notices
  in a fresh location. Preserve existing frozen/historical artifacts.
- Enumerate entry points, submodules, classes/methods, options, extension contracts,
  errors, limits, and CLI behavior. Classify each surface, including unfinished
  APIs, and bring ambiguous scope decisions back to the user.
- Assess test applicability, collect actual case counts, run the relevant
  baseline, and explain exclusions and known failures. Do not substitute the
  existing selected upstream subset for this exercise.
- Design a separately reproducible successor-targeted upstream test run; verify
  imports and exercised classes resolve to `fast_sqlparse`, not the reference.
  Report its counts, exclusions, and results separately from the baseline.

### B. Parsing bridge experiment

- Isolate a native tokenization → compatible Python objects → grouping path.
- Explore token-preserving statement segmentation without split/retokenize cycles.
- Compare group shape, token types/values, navigation, parent links, and mutation
  observations against the pinned reference.
- Measure end-to-end time, conversion/allocation costs, and memory on representative
  short, large, Unicode, multi-statement, and difficult inputs.

### C. Formatting experiment

- Measure representative lexical-only and grouped-tree formatting pipelines.
- Include interacting options and multiple statements; verify output and failures
  before timing. Identify whether scanning, grouping, object handling, or rendering
  dominates. Do not predict formatter speedups from split results.

### D. Ownership and isolation assessment

The Phase 0 [ownership and split-transition assessment](sqlparse-successor-ownership-assessment.md)
proposes the source layout, switch tests, evidence migration and independence gate.
It is an assessment, not authorization to implement the successor.

- Propose the attributed-source layout and upstream development-reference setup.
- Assess runtime dependency removal, including split fallback, canonical token
  types, input handling, and custom configurations.
- Check separate lexer state, class families, and migrated custom-filter imports
  when upstream and successor coexist.
- Plan the split switch from upstream to owned lexer state, including the change
  in upstream customization behavior, transition tests, and migration guidance.

### Exit gate

The [issue #54 assessment](sqlparse-full-surface-assessment.md) consolidates
reproducible artifacts/commands, provenance, actual outcomes, time/memory,
witnesses, uncertainty and scope decisions from #50–#53. It recommends no-go for
shipping the prototype bridge, conditional go for later bridge investigation,
and conditional go for a staged owned successor. Initial parsing/formatting may
use owned Python with reference-like performance; new acceleration is outside
the first compatibility release's critical path. This replaces the undivided
3–6-month hybrid estimate with the breakdown below. A rejected acceleration
strategy need not reject the maintained-successor goal.

Authorization was recorded in #60 for S1–S4 and in #65 for continuation through
the staged compatibility/runtime-independence roadmap. Both decisions exclude
optional acceleration. No further implementation authorization is a prerequisite
for the final acceptance tasks; #75 and #76 have now completed.

## Implementation stages after checkpoint approval

| Stage | Work | Required exit evidence |
| --- | --- | --- |
| 1. Owned foundation | Token types/classes, exceptions, lexer configuration, filters, attribution | Successor-targeted applicable upstream tests, separate owned classes/configuration, split behavior preserved until the documented lexer transition |
| 2. Parsing and trees | Public parse/stream APIs, grouping, inspection, mutation, limits | Structural and behavioral differentials, mutation/identity sequences, failure/resource checks |
| 3. Formatting | Validation, filters, serializers, options and state | Exact text/error differentials, interacting options, multi-statement and resource regressions |
| 4. CLI and independence | Entry points, pre-commit hook, file/stdin handling, packaging, migration, dependency removal | CLI and installed-hook/file-effect checks, Linux install/use without upstream on CPython 3.10–3.14, successor tests, integration examples; fresh frozen split performance acceptance on the final release build |
| 5. Selective acceleration | Profile-driven improvements to proven bottlenecks | Preserved behavior and customization, actual execution evidence, end-to-end timing/memory |

Foundation precedes trees and tree-dependent formatting; CLI depends on formatting.
Performance experiments may occur early, but shipping optimizations requires the
relevant compatibility evidence. Stage 4's full-release gate includes all agreed
public surfaces, including public tokenization and extensions from the foundation.
These broad stages group deliverables; the slice graph below defines actual
blocking relationships. S1–S4 is a checkpoint within the foundation, not a claim
that all filter infrastructure is complete. The split transition can precede CLI.

### Revised effort and first checkpoint

Approved provisional planning envelope: **12–24 engineer-weeks** for one experienced
engineer working substantially full-time, covering compatibility and runtime
independence, not optional new acceleration. These judgment-based ranges are not
measured delivery throughput or deadlines. They include verification and adoption
work, rather than estimating from upstream line count.

| Workstream | Engineer-weeks |
| --- | ---: |
| Successor-targeted test adaptation, scope manifest and import-origin guards | 1–2 |
| Attributed owned foundation, lexer, token/class families and isolation | 2–3 |
| Parsing, grouping/direct helper APIs, mutation and resource checks | 2–4 |
| Formatting, filters, serialization and extension contracts | 2–4 |
| Owned split transition, diagnostic and configuration migration | 1–2 |
| CLI, pre-commit and installed-artifact integration | 1–2 |
| Whole-package independence, Linux matrix, final performance and documentation | 2–4 |
| **Workstream subtotal** | **11–21** |
| Integration/investigation allowance | 1–3 |
| **Overall planning envelope** | **12–24** |

Rows are effort allocations, not independent calendar schedules; split work can
branch after foundations, while formatting depends on parsing. The first proposed
checkpoint is S1–S4 below: attributed owned foundations, public tokenization,
separate object/configuration families, applicable successor-targeted tests with
a negative origin control, and preserved upstream-observing split. Re-estimate
and request continuation approval at that exit. The expanded direct APIs and
installation/resource evidence remain risks even when adopting existing Python.

Optional bridge/formatting acceleration was excluded from the original effort
range. The [issue #77 parsing investigation](issue-77-parsing-investigation.md)
records a no-go for its tested prototype and a separate low-confidence production
allowance; formatting investigation remains separately gated in #94. Ship an
optimization only with behavior, actual-route and complete-call timing/memory
evidence. Do not inherit split's 3× threshold for other operations.

### Proposed implementation slices

The S1–S15 and A1 slices below are tracked by published issues. S1–S15 have
completed; A1 is optional and requires separate scope approval for each operation.
The parsing-only investigation was approved; production optimization is not.
Each exit includes
focused checks and the code gate where code changes; recorded case counts, provenance
and exclusions are required at every claimed stage. Only the named delivered
surfaces must exist for a slice's exit; later APIs cannot be an implicit
prerequisite.

| ID | Deliverable | Genuine blockers | Independently verifiable exit evidence |
| --- | --- | --- | --- |
| S1 | Complete-source adoption and successor-test manifest foundation | Separate implementation authorization | Retain #50 archive/notices; source-to-owned manifest format and per-node adaptation ledger reconcile all 540 baseline IDs; stage applicability and approved exclusions/differences explicit. Reproducible adaptation of a separate suite copy, no `sys.modules` oracle aliasing. |
| S2 | Owned token hierarchy, exceptions, base token/tree classes and required utilities | S1 | Attribution and own imports; canonical aliases/parents/dynamic descendants; constructor, identity, cached-value, list mutation, navigation and utility quirk differentials; separate upstream/successor families. Corresponding adapted cases and direct-helper checks target actual owned objects. |
| S3 | Owned configurable lexer, keywords and public tokenization | S2 | Exact canonical type-path/value comparisons; methods, regex precedence, same-size dictionary mutation, restoration, bytes/streams/surrogates and lazy errors; both directions of state isolation. Installed origin checks for delivered modules; split still observes upstream and retains existing routes. |
| S4 | Foundation test-run guards and checkpoint report | S1–S3 | Installed applicable successor-targeted run, counts/node IDs/exclusions and class/module execution origins; deliberate upstream import negative control fails. Stable-configuration behavior and coexistence verified; existing split/customization checks preserved. Revised estimate and explicit continuation decision. |
| S5 | Owned statement splitter/filter-stack core and parse-stream boundary | S4 and continuation approval | Export/submodule class identity; token-preserving segmentation, input/encoding/errors, pre-/statement/post-filter order and replacement behavior, iterator timing. Ungrouped statement boundaries retain whitespace; no split/reparse equivalence shortcut. Resolve eager grouping/filter import edges with owned infrastructure or deferred resolution, not upstream delegation or an implicit S6 prerequisite. |
| S6 | Owned grouping, public parse/parsestream and all direct grouping APIs | S5 | Applicable parse/grouping/regression/resource suite plus recursive class/type/value, links, navigation, alias, identity and mutation differentials; direct calls to `group` and each of 25 passes; class-data reads, limit configuration/failures and `_pprint_tree` output. |
| S7 | Lexical formatting, validation and serializer/output filters | S5 | Owned formatting entry point for precisely stated option subset; exact output/errors, option mutation/coercion/order, unknown keys and direct helper behavior; lexical/output-filter state and `OutputFilter._process` subclass seam. Keep full-format claim pending S8. |
| S8 | Complete grouped formatting and filter extensions | S6, S7 | Applicable full formatting tests, interacting options/multiple statements, helper/module identities, custom filter lifecycles, explicit Q73 assertions in addition to unchanged upstream marks, and representative time/memory/resource evidence. No unmeasured native formatter claim. |
| S9 | Complete owned split fallback behind a private seam | S5 | Against separately configured oracle: bytes, streams/positions, surrogate, invalid inputs/encodings, boolean and side-effectful nonboolean stripping, missing extension/native failure, recursion translation; keep public split's existing upstream-state behavior until S10. |
| S10 | Atomic owned-lexer split switch and evidence migration | S3, S9 | Move snapshot/pristine state, canonical native mapping and fallback together; independently configured oracle comparisons, native default routes and both directions of isolation. Canonical hierarchy comparison plus local family-identity checks; all diagnostics/acceptance consumers migrated consistently; pre-/post-switch artifact tests and versioned migration guidance. Actual version chosen separately. |
| S11 | CLI entry points and callable CLI APIs | S8 | Installed `fast-sqlformat` and `python -m fast_sqlparse`; parser/main, help/version identity, stdin/files/encodings, stdout/stderr/status, multiple-file and destination/file effects. Import/command negative control catches accidental upstream execution. |
| S12 | Installed pre-commit integration | S11 | Hook ID/entry `fast-sqlformat`, SQL selection, Python environment, default in-place reindent and custom args; actual clean pre-commit installation/invocation and resulting file effects. Choose concrete example revision at release execution. |
| S13 | Whole-package independence and package artifact audit | S8, S10–S12 | All agreed runtime/extension imports owned; remove runtime oracle dependency only after chain audit. Build wheel/sdist with notices, `py.typed`, correct metadata/version/exports and dev-only oracle; outside-checkout clean installed smoke of every surface without upstream, plus separate both-installed isolation. |
| S14 | Linux CPython acceptance matrix and complete coverage review | S13 | Actual applicable successor tests and clean no-upstream supported-operation evidence for each CPython 3.10–3.14; reconcile stage ledger/540 baseline nodes, direct APIs and additional integration/resource cases. Resolve crashes, unexplained severe scaling and in-scope mismatches. Matrix configuration alone cannot pass. |
| S15 | Final release split performance and consolidated acceptance | S14; final release build after all split-affecting changes | Frozen integrity, exact output/canonical token/native-route preflight for 12/12 batches; complete public-call timing, all 12 ratios and ≥3× equally weighted geometric mean, variation/warnings/source-build-environment provenance at fresh paths. Publish coverage, resource, independence, matrix and remaining gaps with Linux-only qualification. |
| A1 | Optional production bridge or formatter optimization investigation | Owned baseline for the affected operation (S6 for parsing, S8 for full formatting); separate scope/approval | Profile real end-to-end costs; define input/configuration routing, preserved identity and failures, actual execution, controlled time and isolated RSS comparisons; choose a production interface/targets only from evidence. No production optimization is approved by #54. |

The maintainer approved the bounded S1–S4 foundation checkpoint in #60. S1's
source-adoption and test-ledger artifacts and their precise evidence boundary are
recorded in [the S1 report](successor-s1-source-adoption.md). At that time #60
did not authorize work beyond S4; continuation was separately gated by #65.
The [S2 report](successor-s2-foundation.md) records owned foundation scope and
the applicable adapted and differential evidence.
The [S4 checkpoint report](successor-s4-checkpoint.md) records installed-origin
and negative-control results, the 47 applicable S2/S3 adapted cases, preserved
split routing, remaining gaps, and the revised **9–19 engineer-week** estimate.
The maintainer approved continuation in #65 and closed that decision issue.
S5's owned statement pipeline and its bounded evidence are recorded in the
[S5 report](successor-s5-statement-pipeline.md). This does not authorize optional
acceleration or work beyond the approved compatibility/runtime-independence
roadmap.
The S6 implementation and bounded parsing/grouping evidence are recorded in the
[S6 report](successor-s6-parsing-grouping.md). The S4 report records the exact
authorization and checkpoint-closure chronology; issue closure ordering alone is
not evidence of review.
The [S9 report](successor-s9-owned-split.md) records the privately exercised
owned split fallback and its input/error/option differentials. The subsequent
[S10 transition](successor-s10-split-transition.md) moves public `split()` to
owned lexer state and records the version boundary.

S7's lexical formatting subset is recorded in the [S7 report](successor-s7-formatting.md).
The [S8 follow-up](successor-s8-formatting.md#follow-up-reindent-implementation-and-local-verification)
records grouped and reindent filters and their bounded local verification.
The [S11 report](successor-s11-cli.md) records installed CLI and callable API
verification against the successor wheel and the upstream origin negative control.
The [S12 report](successor-s12-pre-commit.md) records clean consumer checks using
both a local hook definition and a GitHub repository-hook revision.
The [S13 report](successor-s13-independence.md) records runtime dependency
removal and local built-artifact, no-oracle and coexistence checks. The #75
dependency on #74 is closed.
The [S14 report](successor-s14-linux-matrix.md) records successful Linux
CPython 3.10–3.14 installed acceptance on the S13 source revision. The
[S15 report](successor-s15-acceptance.md) records final strict frozen correctness,
the accepted performance aggregate and consolidated Linux-only acceptance.

The historical execution graph allowed S7 alongside S6 and S9/S10 independently
of grouped formatting and CLI. Whole-package independence required both branches,
the agreed extension/CLI surface and split transition; S13 is now complete. The
S15 evidence must be rerun if future split-affecting changes invalidate its
final-build provenance. No other required Milestone 2 task remains.

## Verification workflow

For execution checkouts, prepare dependencies with
`uv sync --locked --no-install-project`. Follow [AGENTS.md](../AGENTS.md) and
[benchmarks/README.md](../benchmarks/README.md) for current commands, provenance,
and artifact handling. After native changes use
`.venv/bin/python scripts/dev.py native-test <pytest-path-or-node>`; code changes
require focused checks followed by `.venv/bin/python scripts/dev.py check`. The
latter includes strict frozen native acceptance. New successor acceptance checks supplement,
rather than replace, the existing split gate. The code gate is not the timed
performance gate: before full Milestone 2 acceptance, run the existing frozen
12-batch public-call timing protocol on the final release build, after any
split-affecting changes, and establish its ≥3× geometric mean with exact output
and native routing for every batch.

Keep compatibility, actual native execution, and performance conclusions separate.
Publish source/build/environment metadata for measurements and observed platform
results. Do not turn unexecuted CI configuration into support evidence.

## Documentation and release evidence

- Keep deliverables in the specification, execution updates here, and trade-offs
  in ADRs. Update the decision record for newly approved scope changes.
- Record demonstrated coverage in [COMPATIBILITY.md](../COMPATIBILITY.md) and
  measurements in [BENCHMARKS.md](../BENCHMARKS.md), with new evidence paths.
- Provide workflows for inspection, mutation/serialization, custom lexers and
  filters, interacting formatting options, and CLI stdin/files.
- Each staged release states supported surfaces, deferred/excluded APIs, upstream
  dependency status, native coverage, migration steps, and known gaps.
- The full-successor claim for Milestone 2 explicitly states Linux-only support;
  macOS and Windows work is deferred to issue #49 and does not block that claim.
- Document the version boundary where split stops observing upstream lexer state,
  with configuration migration examples for future maintainers.
- Package versions, publication/distribution mechanics, and operation-specific
  optimization targets need later decisions; this plan does not authorize
  publication, issue/status changes, commits, or PRs.
