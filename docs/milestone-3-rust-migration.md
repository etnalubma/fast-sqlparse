# Milestone 3: native SQL-processing migration

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Status: **partial; broader native parsing/grouping/formatting acceptance remains incomplete**, 2026-12-05.
Execution began with #98/#99 under explicit user assignments. A's bounded hybrid
route passes installed compatibility on CPython 3.10–3.14; the integrated repeat
does not reconfirm its two-family gain gate. Renewed B is inconclusive and the
broader C candidate is no-go; both remain parked. Full native segmentation,
grouping, formatting and integrated acceptance remain incomplete. This document
combines the milestone contract, decisions and execution plan.

**Archive-backed historical outcomes are not independently verifiable by public
readers.** Links marked restricted lead to the
[evidence-access statement](evidence-access.md), not private captures. Recorded
outcomes, source/build identities and stopping boundaries remain unchanged.

2026-11-18 update: the broader 14-pass kernel is implemented and passes installed
compatibility across the five interpreters. Its measured prototype clears numeric
gain/regression and RSS gates, but misses one predeclared host-quality check; it
remains disabled and inconclusive. Formatting also remains inconclusive.

2026-11-23 update: #112's bounded protocol-v4 evaluation concluded locally with
**both candidates inconclusive**. The kernel stopped at its pilot's control-drift
failure; the formatter completed its two acceptance attempts and fresh meaningful
RSS checks, but first-run control drift blocks GO. See the
[window outcome](#issue-112-bounded-protocol-v4-window--2026-11-22).

2026-11-25 infrastructure update: the maintainer-run core-isolation diagnostic
completed with stable owned controls and verified restoration. Its before round
was already free of observed sibling activity; it does not establish causality or
a candidate GO. See the [diagnostic outcome](#maintainer-run-isolation-outcome--2026-11-25).

Later 2026-11-25 update: the separately authorized isolated formatter window
produced a **verified formatter investment GO**, including both timing sequences
and meaningful RSS. Production rollout/final artifacts remain separate; see the
[new outcome and bounded rollout](#formatter-window-outcome-and-bounded-rollout--2026-11-25).

Final 2026-11-25 update: the guarded flat-SELECT formatter now passes final-source
timing/RSS and the five-version installed matrix. Automatic dispatch is implemented
within its frozen boundary; the changes remain unreleased. See the
[final-source outcome](#final-source-formatter-outcome--2026-11-25). The wider M3
obligations and the historical #112 inconclusive outcome remain unchanged.

2026-11-30 status reconciliation: PR #119 merged and its narrow formatter GO is
published. #112 remains historically inconclusive; #115's literal prerequisite
has not been amended, and this status note does not authorize a tracker edit. A
ready-to-post amendment is retained at
[`docs/tracker-drafts/issue-115-prerequisite-clarification.md`](tracker-drafts/issue-115-prerequisite-clarification.md).
The version-pinned [#112 archive (restricted)](evidence-access.md#issue-112)
preserves its inconclusive result; the [published #115 archive (restricted)](evidence-access.md#issue-115)
contains the replacement-window and final-source evidence. The formatter
implementation is verified and unreleased; full M3 remains partial.

2026-12-03 maintainer decision: after the issue #130 cause-narrowed diagnosis,
the maintainer accepts residual control variance and grants a **kernel investment
GO with variance accepted**, unblocking #114. This explicitly waives the kernel
control-stability requirement under #114; it does not claim
that #112 achieved a GO or that its original gates passed. #112 remains historically
inconclusive, and the kernel remains disabled until #114's remaining compatibility,
performance, memory, installed-artifact and full-gate requirements are met. See
[ADR 0005](adr/0005-issue-114-control-variance-waiver.md).

Later 2026-12-03 update: #114's guarded 14-pass grouping slice is automatically
enabled after numerical/worker-quality/RSS acceptance with ADR 0005's control
variance accepted, final installed Linux CPython 3.10–3.14 verification, and the
full local gate. It remains unreleased. See the
[final grouping outcome](#issue-114-final-grouping-outcome--2026-12-03).

2026-12-04 review repair: in-place mutations of list-valued grouping markers now
select owned execution. Focused and full local correctness gates pass; fresh
final-source installed/timing/RSS acceptance for the changed eligibility boundary
is pending. See the [repair record](#mutable-marker-guard-repair--2026-12-04).

2026-12-05 final-source update: the separately approved mutable-marker window passes
numerical/worker-quality/RSS gates with ADR 0005 control variance accepted. Final
default-enabled artifacts pass on all five Linux CPython versions and the full
local gate passes. See the [current final outcome](#mutable-marker-final-outcome--2026-12-05).
The bounded slice is verified and unreleased; historical captures remain source-bound.

## Reading paths

Read the contract and applicable amendments for the assigned task, then its
relevant outcome. Dated experiments preserve their measured source/build and do
not themselves reopen an investigation window.

The guarded flat-SELECT formatter and repaired 14-pass grouping slice shipped in
[0.2.0](https://pypi.org/project/fast-sqlparse/0.2.0/). "Unreleased" in the dated
records refers to those checkpoints. Full Milestone 3 remains incomplete.

| Task | Sections |
| --- | --- |
| Establish required scope and ownership | [Completion boundary](#objective-and-completion-boundary), [architecture](#architecture-and-parallel-workstreams) |
| Plan implementation | [Execution sequence](#execution-sequence), [authorization/escalation](#standing-authorization-and-escalation), [lean tracking](#lean-tracking-and-documentation) |
| Verify behavior or installed artifacts | [Correctness/routing](#correctness-and-routing), [shared workload](#shared-workload-and-commands), [harness selector](../benchmarks/README.md#choose-a-workflow) |
| Evaluate performance or memory | [Investment gate](#performance-and-memory-investment-gate), [controlled-timing extension](#stable-timing-and-grouping-kernel-extension--2026-11-18), [extension outcome](#extension-outcome--2026-11-18) |
| Issue #112 acceptance decision | [Bounded protocol-v4 window and outcome](#issue-112-bounded-protocol-v4-window--2026-11-22); both candidates inconclusive; archive published and retrieval verified |
| Issue #130 diagnostic / #114 entry decision | [Issue #130 outcome](#issue-130-supervised-outcome--2026-12-02), [variance waiver](adr/0005-issue-114-control-variance-waiver.md); historical entry decision; see [#114 rollout](#issue-114-final-grouping-outcome--2026-12-03) for subsequent verification |
| Accepted grouping slice (#114) | [Mutable-marker final outcome](#mutable-marker-final-outcome--2026-12-05), [approved protocol](#approved-mutable-marker-final-source-window--2026-12-05); verified, unreleased, control variance accepted. [Prior outcome](#issue-114-final-grouping-outcome--2026-12-03) and [ADR 0005](adr/0005-issue-114-control-variance-waiver.md) retain their source/authorization boundaries |
| Issue #115 infrastructure blocker | [Control-drift diagnosis](#issue-115-control-drift-diagnosis--2026-11-25); SMT sibling activity is the leading explanation; no new acceptance window |
| Issue #115 narrow formatter rollout and tracker reconciliation | [Frozen production boundary](#frozen-115-production-boundary), [final-source outcome](#final-source-formatter-outcome--2026-11-25), [ready-to-post prerequisite amendment](tracker-drafts/issue-115-prerequisite-clarification.md); PR #119 merged, verified and unreleased; #112 remains inconclusive |
| Replacing an acceptance prerequisite | [Authorization checkpoint](#acceptance-window-authorization-checkpoint); approval and matching tracker amendment are considered together |
| Issue #113 shared token pipeline | [Selected interface](#issue-113-shared-token-pipeline-investigation--interface-selection), [outcome and separate API contracts](#issue-113-outcome--2026-11-25-utc) |
| Investigate a prior candidate | [A cursor](#a-investigation-outcome--2026-11-17), [B formatting](#b-investigation-outcome--2026-11-15), [C grouping](#c-investigation-outcome--2026-11-17), [D acceptance](#d-shared-acceptance-outcome--2026-11-17) |
| Reconcile later evidence | [Integrated stopping decision](#follow-through-outcomes-and-stopping-decision), [review follow-up](#review-follow-up--2026-11-18), [storage boundary](#evidence-storage-boundary--2026-11-21), [predicate matrix](#differential-token-predicate-matrix--2026-11-21) |

### Issue #114 bounded rollout protocol — 2026-12-03

Assignment of #114 starts a **three-engineer-day implementation/verification cap**
for the existing corrected kernel, with no new engine or rule expansion. Preserve
reference pass order: passes 0–9 and 24 stay Python; passes 10–23 may use the native
arena with Python-owned construction/mutation. Unsupported trees, aliases/shared
storage, subclasses, nonplain cached values/flags, customized grouping interfaces
and nondefault limits stay owned before native mutation. Canonical custom keyword
types remain eligible where the kernel's existing predicates support them. Public
direct-pass functions and token-preserving segmentation remain owned.

The historical #112 outcome stays inconclusive. ADR 0005 supplies the corrected
kernel's investment GO with control variance accepted throughout #114; no other
gate changes. Keep default cluster dispatch disabled during preparation. Reuse
rebuilt-native differential/predicate/generated/identity tests and the full local
gate, then the existing installed Linux CPython 3.10–3.14 driver, adding activation
receipts for both complete public parsing operations and applicable customization.
Audit each installed package/native byte against its retained release wheel.

Before any final-source timing, freeze the source/artifact hashes and record the
commands in a fresh ignored `reports/evidence/issue114-*` directory. Allocation:
**one pilot, at most two opposite-order complete timing captures**, and **one RSS
collection of five fresh processes per backend/case**. Use controlled protocol v4,
all frozen kernel cases/families, CPU 2, seven batches at least 0.25 seconds each,
enabled natural GC, identical reference signatures and actual native-call receipts.
Both owned controls retain the native scanner and Python grouping. Preserve every
attempt, including aborted/invalid captures; no replacements or favorable retries.
Serialize shared-host measurements, with a **two-hour total measurement cap**.
Retain unmodified control ratios and the original strict decision alongside a
separate ADR-0005 interpretation; never call control stability passed when waived.
Require two-family ratios at most 0.80, every selected case at most 1.10, every
worker's median CPU/wall at least 0.95, complete provenance/route/GC/duration checks,
and meaningful native-inclusive isolated peak RSS at most 1.20 of owned.

Only after these gates pass may the default enable bit change; then rebuild final
wheels and rerun focused/full and installed checks. Record that bit-only activation
separately from measured source identities. Any material computation, eligibility
or dispatch change after measurement requires fresh evidence under a separately
predeclared bounded protocol, rather than reusing the consumed allocation. A failed
mandatory gate leaves default dispatch disabled and records partial/blocked scope.
No release, tracker update, commit or publication is authorized by this protocol.

## Objective and completion boundary

Move built-in SQL processing into Rust while preserving the agreed sqlparse
0.6.1 public and extension surface. Retain the accepted **Linux x86-64 / CPython
3.10–3.14** platform boundary. The [successor specification](sqlparse-successor-spec.md)
defines behavioral compatibility; [S15](successor-s15-acceptance.md) records
Milestone 2 acceptance, not native parsing or formatting acceptance.

For ordinary UTF-8-representable strings under the default lexer, completion
requires native computation for:

- Lexical scanning and token-preserving statement segmentation.
- All 25 built-in grouping passes, through parsing and supported direct-pass APIs.
- All functioning built-in formatting options and their supported combinations,
  including SQL, Python and PHP output serialization.

Preserve exact values and outputs, group classes and shape, token identity,
mutable child lists, parent links, navigation, supported subclasses and filters,
lazy consumption/configuration behavior, errors and configurable resource limits.
Preserve upstream quirks, including the active `right_margin` failure; this is
not a feature-correction milestone. Public tokenization retains its compatible
iteration and customization behavior when integrated with native scanning.

The following may remain Python:

- Public token/tree objects and extension-facing behavior.
- Supported custom lexers and Python filters.
- Compatibility input handling, including supported non-string inputs and lone
  surrogates.
- CLI argument/file handling and utilities without demonstrated migration value.

A Rust-owned public object model is outside scope. macOS/Windows remain separate
[issue #49](evidence-access.md#historical-development-records) work; PyPy and
free-threaded CPython are outside the accepted scope. Milestone 1's independent
platform gate remains unchanged.

If a required area cannot pass the investment gate, mark the migration partial
or blocked and request a scope decision. Correct Python fallback does not
establish migration completion.

## Architecture and parallel workstreams

Retain [ADR 0004's Python-owned public objects](adr/0004-python-owned-successor-objects.md).
Permit a Rust-internal formatting tree alongside Python-owned parsing trees:
ordinary `format()` returns a string and need not materialize public objects.
Share scanning, token kinds, grouping rules and tests where practical, without
requiring a universal tree abstraction.

| Stream | Initial investigation | Production destination | Dependencies |
| --- | --- | --- | --- |
| A — Token pipeline | Resumable native scanning, configuration timing, lookahead and token-preserving segmentation | Compatible native token consumption for parsing/formatting | Shared foundation |
| B — Formatting | Profile complete owned calls; test a bounded built-in transformation slice | Native built-in filters, internal grouping and serialization | Starts independently; shared token delivery integrates A |
| C — Parsing/grouping | Profile and prototype selected passes on Python-owned trees | Native grouping behind parsing and direct-pass APIs | Starts independently; complete native parsing integrates A |
| D — Verification | Reuse corpora, route checks and differential harnesses | Shared correctness, timing, memory and installed-artifact evidence | Starts immediately and supports A–C |

### A candidate selection — 2026-11-17

Before implementation, A selected one candidate: a Rust token cursor that emits
one token per request into the existing Python `StatementSplitter`. The cursor
retains the original Python string and a UTF-8 byte resume position; it maps
native token kinds to owned token types only when each token is delivered. This
preserves Python-owned segmentation and trees while avoiding the rejected eager
token-pair bridge. The experiment remains disabled in the default dispatcher.

The cursor is considered only for exact `str` inputs with no encoding and the
pristine default lexer. It must expose the reference's one-token lookahead: the
splitter pulls the first non-whitespace/comment token of the following statement
before yielding the current statement. Observe lexer configuration when lazy
iteration resumes after that yield, before requesting any further token; if it
changed, continue with the owned lexer from the cursor's current character
boundary. Non-string/stream inputs, encodings, lone surrogates and initially
customized lexers remain on the owned route. Native token errors and Python
grouping/error behavior must preserve their observable timing; unexpected native
failures must not be hidden by fallback.

The unanswered question is whether this resumable interface preserves exact
complete and lazy parsing behavior, including live lexer changes at the
lookahead boundary, while improving complete-call performance after per-token
binding and conversion costs. The owned profiles and lazy-state witness from
[#77](issue-77-parsing-investigation.md) are the baseline evidence; the rejected
eager bridge will not be re-run as the candidate.

Before B and C implement overlapping grouping machinery, record a small interface
agreement here: shared rule ownership, token representation, conversion boundaries
and mutation responsibilities. Avoid both accidental duplicate engines and an
abstraction that forces native formatting to manipulate Python objects throughout.

### B/C initial interface agreement — 2026-11-15

For the first B candidate selected from complete-call profiles, **B owns a
formatting-private Rust token/group representation and its formatting rules**;
it receives SQL text, uses the Rust scanner's `Kind` and source-byte-span
`LexToken` representation where useful, and returns formatted text without
materializing Python token or tree objects. **C owns parsing/grouping rules and
public-tree construction/mutation**; its public `Statement`/`Token` identity,
parent links and mutable child lists remain Python-owned. No shared group tree or
universal conversion layer is introduced. The streams may reuse scanner token
kinds/spans and differential fixtures, but grouping behavior and mutable-tree
responsibilities remain stream-specific. This is a narrow ownership boundary for
the B experiment, not a claim that C has implemented or accepted a production
grouping interface.

Assign one integration owner and an owner for each active slice. Workers use
isolated worktrees with coordinated ownership of shared dispatch/binding files.
Correctness work and independent implementation may run concurrently; integrate
in dependency order. Serialize performance acceptance measurements on the same
host so migration benchmarks do not compete with each other.

## Execution sequence

1. **Establish interfaces and verification.** Use the owned Python implementation
   as baseline. Reuse the [#77 investigation](issue-77-parsing-investigation.md)
   and its lazy-configuration witness. Its eager-token bridge is a rejected
   production candidate, not a starting implementation. Define resume position,
   input lifetime, token mapping, reference-compatible lookahead/configuration
   observation, error timing and route diagnostics.
2. **Investigate in parallel.** Give each major new interface an initial cap of
   two engineer-days. A tests a different compatible token interface; B and C
   profile their complete owned operations and test profile-selected candidates;
   D supplies shared checks. Record go/no-go/inconclusive with limitations and a
   production scope/effort estimate. Passing candidates proceed directly into
   bounded implementation; park failed/inconclusive candidates while independent
   work continues.
3. **Deliver incremental slices.** Implement explicit dispatch for verified
   input/configuration boundaries. Retain the owned route for unmigrated supported
   configurations. Verify focused behavior, the full local gate, complete-call
   time/memory and installed artifacts before declaring a slice shipped. Do not
   add catch-all fallback that conceals unexpected native failures.
4. **Close coverage and accept the integrated build.** Expand through all required
   grouping passes and formatting combinations. Recheck integrated parsing and
   formatting against the owned baseline, the Linux interpreter matrix and the
   existing strict native split gate. Publish only demonstrated native coverage.

The logical order is shared token infrastructure, formatting expansion, then
complete parsing/grouping; it does not serialize independent investigations or
require every helper to become a standalone deliverable.

## Acceptance and verification

### Correctness and routing

Reuse the complete applicable adapted upstream suite plus direct differential
checks. Inspect recursive tree classes/shape, token types/values, parent links,
identity and mutation sequences rather than flattened SQL alone. Cover direct
grouping APIs, custom-filter lifecycles, subclasses, lazy lexer changes, encoding,
errors and resource limits. Preserve the upstream xfail/xpass accounting and
independent behavioral assertions required by the successor contract.

Record actual routes per operation/stage. Native scanning followed by Python
grouping is a hybrid path, not fully native parsing. Python-owned result objects
at the public boundary are compatible with fully native processing, provided
the required processing stages execute in Rust.

### Performance and memory investment gate

Apply these gates to independently useful integrated slices, not each supporting
helper. Helpers still require exact correctness and are measured within their
parent slice.

| Measure | Required result |
| --- | --- |
| Complete public-call median time | At least 20% lower on two relevant workload families, repeatable across separate runs |
| Regression | No selected workload family more than 10% slower |
| Isolated process peak RSS | No more than 20% growth, using sufficiently large inputs to expose meaningful memory differences |
| Compatibility | No unresolved mismatch in the applicable acceptance set |

Include Python dispatch, conversion and allocation costs. Shared infrastructure
must demonstrate an integrated parsing/formatting benefit; scanner microbenchmarks
alone do not qualify. Record all selected workloads, separate-run variation,
baseline controls, native-inclusive RSS, routes and source/build/environment
provenance. Import/warmup-dominated high-water measurements alone are inconclusive
for incremental memory behavior. Final acceptance remeasures integrated parsing
and formatting; it does not inherit splitting's 3× target.

### Shared workload and commands

Maintain one reusable acceptance set: short queries, Unicode, multi-statement
scripts, wide and deeply nested statements; formatting combinations; comments,
procedural and malformed SQL; lazy configuration, custom filters, tree mutation
and resource errors. Reuse real-world SQL already present in repository corpora,
retaining provenance. Keep correctness broad and the timed subset practical.
Add regression witnesses rather than independent benchmark collections per phase.

Prepare once with `uv sync --locked --no-install-project`. After native changes,
rebuild and run relevant tests with `.venv/bin/python scripts/dev.py native-test
<pytest paths and flags>`, then `.venv/bin/python scripts/dev.py check`. The latter
includes strict frozen native split acceptance. Use an explicit release build for
measurements, following [harness and provenance requirements](../benchmarks/README.md).
Select existing operation-specific harnesses or extend them as the slice requires;
this plan does not imply a new unified harness already exists.

Before a slice is declared shipped, verify applicable successor tests and installed
artifact behavior across CPython 3.10–3.14 on Linux x86-64, including no-upstream
operation and coexistence/customization isolation. Final acceptance repeats these
checks on the integrated release build. Local gates alone do not establish the
installed matrix or performance acceptance.

## Standing authorization and escalation

The user's assignments to #98 and #99 on 2026-11-17 are the explicit Milestone 3
start instructions. From that date, workers may investigate, implement, verify and
update local progress within this scope without per-phase approval. For work under
this milestone, this policy supersedes the older per-experiment approval
requirements in #77/#94; those issues retain their history.

For M3-C, the user explicitly initiated work by providing issue #101 on
2026-11-17. That instruction started the bounded investigation described below.

Escalate only for compatibility/completion-scope changes, investigation budget
extensions, public object-model replacement, unresolved cross-stream design
conflicts or acceptance-gate exceptions. A failed experiment is not itself a
reason to stop unrelated work. Commits, pushes, issue creation/updates and PR
publication still require explicit authorization.

### Acceptance-window authorization checkpoint

Before approving a replacement or separately scoped acceptance window, record in
the same decision interaction: (1) the exact superseded prerequisite, (2) the
original outcome and a commitment to preserve its evidence, (3) the replacement
scope, budget, protocol and unchanged gates, and (4) the proposed tracker amendment
that reconciles the dependent issue. Approval to run the window does not itself
authorize posting that amendment: request tracker-edit permission explicitly. Until
permission is given and the amendment is posted, retain a ready-to-post draft and
mark the literal tracker prerequisite unreconciled. A later GO or closure summary
does not convert a historical no-go/inconclusive result into GO.

For the concrete #115 case, #112's formatter outcome remains inconclusive. The
maintainer separately authorized the new formatter window, which achieved GO, and
the separately approved final-source verification also achieved GO. PR #119 merged
with the bounded implementation. The proposed reconciliation is available in the
[#115 tracker draft](tracker-drafts/issue-115-prerequisite-clarification.md); it
does not reopen #112, alter any capture, close #97 or authorize further measurement.

## Lean tracking and documentation

This is the authoritative milestone document. Keep a compact coverage/progress
table and short experiment outcomes here, linking detailed machine-readable
evidence with exact commands and provenance. Preserve frozen inputs, historical
reports and upstream attribution; write fresh evidence paths.

Reuse [#77](evidence-access.md#historical-development-records) for parsing history
and successor links, and [#94](evidence-access.md#historical-development-records)
for formatting scope. When publication is authorized, create implementation issues
only for actionable bounded slices, containing scope, dependencies, acceptance
checks and a link here. Avoid a speculative ticket tree or duplicated contracts.

Update `COMPATIBILITY.md`, `BENCHMARKS.md` and `CHANGELOG.md` when a slice ships or
changes a public claim. Create an ADR only for a consequential architecture change;
the current approach retains ADR 0004. No separate phase/experiment narrative
reports are required. Terminology belongs in [the glossary](../GLOSSARY.md).

### Issue #113 shared token-pipeline investigation — interface selection

The issue assignment starts a new **two-engineer-day total** window including
profiles, one prototype, correctness, measurement and documentation. Existing
kernel/formatter timing windows are independent and are not reopened here.

Fresh release profiles of complete owned and active cursor `parse`/`parsestream`
calls and owned public tokenization reuse the M3 shared profile inputs. On multi/
wide inputs, active grouping/navigation takes approximately 68–70% of exclusive
cProfile time, delivery 1.3%, native scan/binding 1.0–1.3%, Python segmentation
4.1–4.4%, and public constructors 3.7–4.4%. Owned public scanning takes 89–90%.
Native scan and binding allocations cannot be separated by cProfile; these are
instrumented attribution, not speedup measurements. This predicts limited parsing
headroom and argues against a universal eager token bridge.

**Selected bounded prototype:** extend the existing source-retaining cursor with
one-statement token delivery; reuse `SplitState` without changing string splitting.
Public token iteration uses the same cursor one token at a time. Keep both private
switches disabled by default. Define the contracts before implementation:

| Contract | Public tokenization | Parse/parsestream segmentation |
| --- | --- | --- |
| Source lifetime/resume | Cursor retains Python `str`, delimiter index and UTF-8 byte offset; Python tracks character continuation | Same cursor; one statement vector and at most one scanned lookahead span, not whole-script pairs |
| Mapping/objects | Exact native kind → owned canonical token type, exact text | Same mapping; Python constructs `Token`/`Statement`, all grouping/mutations remain owned |
| Consumption | One scan per pull; no token prefetch | Stop after scanning the first token excluded from the completed statement, retain its original type/value without processing its split transition |
| Configuration | Observe the bound lexer at first pull and every subsequent token; switch permanently to owned continuation on change | Observe on first pull and statement resumption; process already-consumed lookahead unchanged, then scan subsequent tokens under current configuration |
| State ownership | Rust scanning; Python compatibility/configuration | Rust split state only within each batch; reset before retained lookahead; owned splitter handles continuation after a change |
| Errors/unsupported | Lazy input/encoding errors; bytes, streams, surrogates, custom lexers/subclasses use owned handling; propagate native failures | Same; custom pipeline/preprocess stays owned; Python grouping preserves limits/error timing |
| Integration | Separate private lexer switch, independently checked API | Separate private parse switch; no claim of fully native parsing or shipped delivery |

Owned continuation must match regexes against the original full source at its
character resume offset (including lookbehind), rather than re-lexing a suffix
with lost left context. Live regex/keyword replacement, in-place dictionary edits,
clear/reset and post-lookahead changes are separate witnesses. Default split's
strict native boundary and string results are not the segmentation API.

Measurement freezes all 13 shared M3 parse cases, complete calls including Python
objects and unchanged grouping, two independent forward/reverse controlled runs,
GC enabled, existing control/CPU/batch quality checks, and meaningful isolated RSS.
Compare the useful integrated prototype with forced-owned parsing and separately
report the active cursor baseline; helper-only speedups cannot establish GO.
No favorable repeats or host tuning; failure to meet gates parks the prototype.

#### Issue #113 outcome — 2026-11-25 UTC

**Decision: inconclusive; both switches remain disabled.** The pre-review build's
two complete-call runs passed numerical gain/regression and meaningful RSS checks,
but failed independent control stability. Subsequent compatibility repairs change
that measured source; the corrected build has no fresh timing/RSS acceptance.
No shipped public-token, fully native parsing or installed-matrix claim follows.

| Independently checked surface | Actual stages and remaining boundary |
| --- | --- |
| `lexer.tokenize` / `Lexer.get_tokens` | Opt-in one-token native scanning with exact mapping and every-pull live configuration; full-source owned continuation retains lookbehind. Default remains owned; snapshot overhead blocks a production recommendation |
| Delivery into `parse` / `parsestream` | Same source-retaining cursor and exact mapping; public objects and grouping remain Python-owned. Existing one-token delivery stays default |
| Token-preserving segmentation | Opt-in Rust state processes one statement, retains the already-consumed lookahead unchanged, and switches to owned continuation after configuration changes. This is hybrid parsing, not public-tokenization acceptance |
| Compatibility handling | Bytes, streams, encodings, surrogates, custom lexers/subclasses/filters and resource errors retain owned handling; unexpected native failures propagate lazily |

Shared/generated and direct witnesses cover exact recursive trees, parents,
retained identity/lists, navigation, mutations, GO, Unicode, procedural/malformed
inputs and lazy configuration. Review added native witnesses for parentheses after
`BEGIN`, `Name`-typed `TRAN`/`DISTRIBUTED`, and default-path filters whose iterables
carry unrelated `statements` metadata. These repairs also preserve native split.
Rebuilt focused verification passes **447 tests**; final corrected-build checks
are recorded in [compatibility coverage](../COMPATIBILITY.md#shared-token-pipeline-prototype).

The [measurement ledger](../BENCHMARKS.md#issue-113-shared-token-pipeline--2026-11-25-utc)
retains measured-source identity, ratios and limitations; the
[harness recipe](../benchmarks/README.md#issue-113-shared-token-pipeline) holds exact
commands. The [archived outcome (restricted)](evidence-access.md#issue-113)
indexes profiles, both timing attempts, memory workers and failed-attempt summaries;
the separate [review-fix receipt (restricted)](evidence-access.md#issue-113)
records corrected-build checks. All 298 original files remain byte-identical.
The [source index (restricted)](evidence-access.md#historical-source-reports) pins the private archive;
fresh retrieval and offline verification passed for all 2,059 inventoried files on
2026-11-25. Installed acceptance remains outstanding; publication changes no gate.

**Effort:** approximately **0.75 engineer-day equivalent**, including review repairs
and verification (session estimate; within the two-day cap, no extension).
**Conditional production estimates:** statement delivery/segmentation **3–5
engineer-days** to harden the private interface/input boundary and verify installed
Linux CPython 3.10–3.14 artifacts plus final-dispatch performance against owned and
active-cursor controls; public tokenization **3–5 engineer-days** for separately
bounded live-configuration/delivery work and independent correctness, performance,
RSS and installed evidence. Both require no-upstream/coexistence isolation; neither
estimate includes grouping migration or speed-gates the supporting cursor alone.
Neither slice proceeds on this decision. New measurement/interface work needs a
bounded assignment; unrelated work and the full #97 completion boundary remain.

### B investigation outcome — 2026-11-15

- The frozen [workload definition](../benchmarks/m3-b-formatting-workloads-20261114.json)
  covers provenance-backed upstream SQL and synthetic short, nested, multi-statement,
  and wide cases. The owned cProfile evidence is
  [here (restricted)](evidence-access.md#historical-source-reports). It measured
  grouping and token-tree traversal as dominant on wide/multi inputs; scanner regex
  cost alone did not justify a scanner-only candidate.
- The profile-selected prototype is a formatting-private Rust flat-`SELECT` parser
  and renderer using the native scanner and returning a Rust `String`; it materializes
  no Python token tree. It routes only the exact normalized `reindent=True,
  keyword_case='upper'` bundle and recognized flat-SELECT syntax. Other syntax,
  options, custom lexer state, custom filter components, and changed grouping limits
  stay on the owned pipeline. Unsupported native candidates return to owned execution
  explicitly; unexpected native errors are not caught. The default dispatcher keeps
  this candidate parked pending a decisive gate.
- Release preflight matched all 39 frozen option/case comparisons exactly, including
  error observations. Five of 13 primary cases and both memory probes executed through
  the candidate; the remaining primary cases and all comparison bundles used owned
  Python. See the [route and differential report (restricted)](evidence-access.md#historical-source-reports).
- Across the two final captured release runs, multi-statement family candidate/owned
  ratios were **0.177** and **0.179**; wide-statement ratios were **0.048** and
  **0.049**. The frozen regression-family summaries were unstable: nested **1.116 / 1.568**,
  procedural **0.829 / 2.147**, and Unicode/comments **0.926 / 1.330**; the short family
  was **0.094 / 0.082**. Because applicable runs exceed the 1.10 regression limit,
  this is **inconclusive**, not a passing production candidate. Raw
  [run 9 owned (restricted)](evidence-access.md#historical-source-reports),
  [run 9 candidate (restricted)](evidence-access.md#historical-source-reports),
  [run 10 owned (restricted)](evidence-access.md#historical-source-reports), and
  [run 10 candidate (restricted)](evidence-access.md#historical-source-reports)
  retain every case's samples, routes and source/build/environment fingerprints.
- Isolated, fresh-exec memory checks did raise process high-water marks during the
  large calls. Candidate/owned median peak RSS ratios were **0.791** for the multi
  probe and **0.546** for the wide probe, within the 1.20 limit; see the paired
  [owned (restricted)](evidence-access.md#historical-source-reports) and
  [candidate (restricted)](evidence-access.md#historical-source-reports)
  reports. This does not offset the timing regression gate.
- Focused rebuilt-native formatting checks passed **111 tests, 2 xfailed**. The active
  `right_margin` failure, native error propagation, custom lexer/filter routing,
  configurable grouping limits and token-limit error are covered. The ordinary local
  development gate passed: Ruff, rustfmt, Clippy, 17 Rust tests, **877 Python tests**,
  and strict native split acceptance **12/12**. This does not establish the installed
  CPython matrix or ship acceptance.
- **Effort used:** approximately one engineer-day equivalent (session estimate), within
  the two-day cap. No budget extension was needed. The candidate is parked because the
  frozen complete-call regression gate was not decisive; local code-gate success does
  not change that outcome.
- **Bounded follow-through estimate if reopened:** 3–5 engineer-days to stabilize the
  release timing gate, harden the narrow flat-SELECT production boundary and verify
  installed Linux CPython 3.10–3.14 artifacts (including no-upstream and coexistence
  isolation). This estimate is for that partial grammar only; complete built-in
  formatting and serialization remain Milestone 3 work.

### C investigation outcome — 2026-11-17

- The bounded candidate was the profile-selected `group_identifier_list` pass.
  The complete owned parse profile measured it at **6.5%** of inclusive grouping
  pass time on `wide_synthetic_900` and **6.1%** on `multi_synthetic_100`. The
  profile, candidate implementation, and frozen workload definition are retained
  in [`m3-c-owned-profile-20261117-v2.json` (restricted)](evidence-access.md#historical-source-reports),
  [`m3-c-grouping-workloads-20261117.json`](../benchmarks/m3-c-grouping-workloads-20261117.json),
  and the [M3-C harness](../benchmarks/m3_c_grouping.py). The frozen inputs reuse
  the provenance-backed M3-B workload manifest.
- The prototype scans eligible Python-owned `TokenList` objects in Rust and uses
  their existing `group_tokens` method to create groups. This keeps public group
  classes, leaf-token identity, parent links and mutable child lists Python-owned.
  It implements only `group_identifier_list`; scanning, statement segmentation,
  and the other 24 grouping passes remain Python. The private candidate switch is
  **disabled by default**. Changed grouping limits and unsupported/custom tree
  types use the owned pass; unexpected native errors propagate.
- The [candidate preflight (restricted)](evidence-access.md#historical-source-reports)
  matched the pinned reference's recursive classes, token types/values and parent
  links for all 13 frozen timing cases. Each parsed statement selected the native
  candidate pass; no candidate call fell back. Focused rebuilt-native checks
  passed **87 tests** across the candidate, grouping and engine suites. The
  direct-pass witnesses retain input leaves, then compare navigation and an
  `insert_after` mutation sequence. They also exercise lazy parsing, a custom
  filter, unsupported subclass fallback and mutable grouping limits.
- The final `.venv/bin/python scripts/dev.py check` gate passed: Ruff, rustfmt,
  Clippy, **17 Rust tests**, **892 Python tests**, and strict native split
  acceptance (**12/12**). This is local Linux/CPython 3.13 evidence, not installed
  artifact or interpreter-matrix acceptance.
- Two separate release timing pairs used seven complete-call samples per case,
  with the second pair run in reversed backend order. The candidate/owned family
  median ratios were **1.065 / 1.055** for multi-statement SQL and **1.004 / 0.979**
  for wide SQL. They miss the required **0.80** limit in both families across both
  runs; the procedural regression family also exceeded **1.10** in run 5. The raw
  [run 5 owned (restricted)](evidence-access.md#historical-source-reports),
  [run 5 candidate (restricted)](evidence-access.md#historical-source-reports),
  [run 6 candidate (restricted)](evidence-access.md#historical-source-reports), and
  [run 6 owned (restricted)](evidence-access.md#historical-source-reports) retain
  per-case samples, exact-tree preflight, actual routes, source/build fingerprints
  and environment data; the [decision report (restricted)](evidence-access.md#historical-source-reports)
  records the family calculations.
- The corrected isolated-process memory probes raised each parse call's process
  high-water mark. Candidate/owned median peak RSS ratios were **1.001** for the
  1,200-statement, 19.7 MB input and **1.003** for the 600-column, 9.8 MB input,
  within the 1.20 limit. See the [memory evidence (restricted)](evidence-access.md#historical-source-reports).
- **Outcome: no-go; park this single-pass candidate.** Compatibility and memory
  gates passed; complete-call performance did not. The production estimate for
  this pass alone is **not recommended**: its measured share and near-parity result
  do not justify a production slice. Revisit grouping only with a broader cohesive
  candidate selected by a new complete-call profile. No native parsing speedup or
  production coverage claim is established. Effort used was approximately **0.5
  engineer-day equivalent** (session estimate), within the two-day cap.
- Reproduction commands and output-path rules are documented in the
  [M3-C benchmark guide](../benchmarks/README.md#milestone-3-c-native-grouping-candidate).
  Captured-run arguments and provenance remain in the linked JSON evidence.

### A investigation outcome — 2026-11-17

- **Decision: GO for one bounded hybrid token-delivery slice.** The accepted
  candidate is a Rust cursor retaining the input string and delimiter index and
  emitting one token on demand. The Python boundary maps each `Kind` to the owned
  token type. The public dispatcher uses it for exact `str` inputs, no encoding,
  a pristine default lexer and unchanged parsing pipeline. Bytes, streams,
  explicit encodings, lone surrogates, customized lexer states and modified
  pipeline components retain the owned route. The experiment does not batch
  statements or materialize token pairs eagerly.
- The cursor's byte resume offset stays at a UTF-8 character boundary. After the
  splitter yields a statement, it checks lexer configuration when iteration
  resumes, before asking for another token. This preserves the reference's
  already-consumed first-token lookahead while allowing `add_keywords`, `clear`,
  `set_SQL_REGEX`, in-place keyword changes and `default_initialization` to affect
  later tokens. Native scanning is the only native stage: token mapping,
  `StatementSplitter`, grouping, error/resource behavior and Python-owned trees
  remain Python. The per-call route is therefore **hybrid**, not fully native
  parsing.
- Correctness: the cursor exactly matches canonical token types/values in its
  direct incremental witness; all eight selected public parse samples match
  recursive reference trees, parent links, retained identity and leaf mutation.
  The #77 lazy keyword witness now matches both before and after lookahead, and
  customization, input, encoding, lone-surrogate and grouping-limit routes are
  checked. The focused suite passed **92 tests**; the selected parse/grouping and
  adapted upstream differential passed **262 tests** with native delivery active.
- The local development gate passed Ruff, rustfmt, Clippy, **17 Rust tests**,
  **909 Python tests** and strict native split acceptance **12/12**. This does not
  establish installed-artifact acceptance.
- Complete-call candidate/owned ratios from release runs 7 and 8
  are below; each run includes all five fixed #77 families, a per-case control,
  three fresh workers per backend and seven measured calls per worker:

  | Family | Run 7 | Run 8 |
  | --- | ---: | ---: |
  | Short | 0.955 | 0.866 |
  | Unicode | 0.943 | 0.902 |
  | Multi-statement | 0.871 | 0.944 |
  | Wide | 0.741 | 0.759 |
  | Nested | 0.754 | 0.787 |

  Wide and nested both pass the 0.80 gain threshold in these separate runs. Run 7
  wide/nested control ratios are 1.017/1.000; run 8 controls are 1.075/1.101, so
  the latter has modest drift. All selected candidate/owned ratios remain below
  1.0 and under the 1.10 regression limit. Earlier runs 1–6 are retained as
  candidate-development evidence; their variability informed this final repeat.
- Three isolated-process memory workers per backend parsed a fresh 4,917,600-byte
  input with 600 statements and 400 string-valued columns per statement. Candidate
  / owned median peak RSS ratios were **1.021–1.022**, within the 1.20 limit. Exact
  samples, routes and provenance are in final release runs
  [7 (restricted)](evidence-access.md#historical-source-reports) and
  [8 (restricted)](evidence-access.md#historical-source-reports). The workloads,
  harness and fresh-path commands are documented in [BENCHMARKS](../BENCHMARKS.md#milestone-3-a-resumable-native-token-delivery--2026-11-17)
  and [benchmarks/README.md](../benchmarks/README.md#milestone-3-a-token-delivery-investigation).
- **Effort used:** within the initial two-engineer-day cap; no extension was
  required. **Production acceptance estimate:** 2–3 engineer-days to verify this
  bounded route in installed Linux CPython 3.10–3.14 artifacts, including
  no-upstream operation, coexistence/customization isolation and the final
  integrated release build. Wider native segmentation and grouping remain
  separate Milestone 3 slices.
- This GO establishes a useful local hybrid parse slice only. It is not complete
  native parsing, an installed-artifact acceptance claim or overall Milestone 3
  completion.

### D shared acceptance outcome — 2026-11-17

- The reusable [complete-operation report (restricted)](evidence-access.md#historical-source-reports)
  checks 19 parse inputs through both `parse()` and `parsestream()`, and 43 format
  case/bundle comparisons. All owned baseline results match sqlparse 0.6.1.
  Recursive tree fingerprints include class, token-type path, exact value, group
  shape and every parent relation; separate checks exercise retained statement and
  leaf identity, value mutation and mutable child lists. Inputs include the frozen
  short/Unicode/multi/wide/nested/procedural workloads, malformed SQL, custom
  lexer configuration and grouping-depth/token resource errors.
- Candidate checks reuse existing tooling rather than define a second workload set.
  The enabled formatting candidate matches all 43 reference comparisons and records
  actual per-stage routes. The #77 eager-token parse candidate matches its 11
  static/input/customization checks; its ordinary-string route uses native scanning
  followed by Python-owned segmentation/grouping/tree construction, while
  unsupported cases use the owned path. The report detects the preserved
  lazy-configuration mismatch (`Keyword` baseline versus `Name` candidate) after
  one native tokenization call. This eager candidate remains test-only and does not
  replace the M3-A resumable cursor selected by the default parser.
- With A active, the shared checker compares both a forced owned parse baseline and
  the selected public parse route per input. The selected ordinary-string route is
  hybrid; unsupported input/configuration stays owned. `tests/test_m3_acceptance.py`
  verifies the shared checker observes both paths. The checked-in D JSON remains its
  original pre-A owned-baseline report and is preserved as historical evidence.
- The report was captured with the development extension on Linux x86-64 / CPython
  3.13.15 and records source, extension, build-input and workload fingerprints.
  Focused rebuilt-native verification passed **3 M3-D tests**. The separate [parse
  memory report (restricted)](evidence-access.md#historical-source-reports) runs five fresh
  processes for each backend/control and both large frozen inputs; all calls match
  the reference tree and raised high-water marks. Candidate/owned peak-RSS ratios
  were **1.016** (multi-statement) and **1.003** (wide statement). This is a
  development-build diagnostic only: the eager candidate remains incompatible with
  lazy configuration, so the performance gate was not evaluated. Reuse the
  complete-call timing and large isolated-RSS workflows in
  [`benchmarks/README.md`](../benchmarks/README.md); the existing #100 timing gate
  remains inconclusive.
- With M3-A enabled, the shared checker now compares both forced-owned parse
  baselines and selected public parse calls, reporting owned versus hybrid routes
  per input. `tests/test_m3_acceptance.py` exercises that integration; the checked-in
  D report above remains the original pre-A owned-baseline capture.
- The full `.venv/bin/python scripts/dev.py check` gate passed: Ruff, rustfmt,
  Clippy, 17 Rust tests, keyword-table verification, **883 Python tests**, and strict
  frozen native acceptance **12/12**.

### Integrated follow-through — 2026-11-17

The user selected the full milestone follow-through and explicitly requested
implementation. This authorizes the passing A slice's installed acceptance and
renewed bounded B/C investigations, preserving the completion scope and numerical
gates. Each renewed major-interface investigation has a two-engineer-day cap.

- **A installed acceptance:** fresh release wheels passed on Linux x86-64 /
  CPython 3.10–3.14. Each final interpreter run executed 706 selected tests: 703 passed,
  2 xfailed and 1 xpassed. These include all 540 adapted upstream cases, with
  537 passed / 2 xfailed / 1 xpassed, plus 166 direct, cursor and private-candidate
  checks. Separate
  no-upstream and coexistence probes observe actual public token sources,
  native-to-owned lazy continuation, configuration isolation and mutable trees.
  Installed package/extension bytes match the audited wheels. Strict split
  acceptance passed 12/12 on every interpreter. The repeatable driver is
  `benchmarks.m3_installed_acceptance`; evidence capture uses existing per-node
  pytest/provenance tools. The [final matrix (restricted)](evidence-access.md#pr-107)
  links commands, logs, wheel/source hashes and per-node captures. The earlier
  [attempt archive (restricted)](evidence-access.md#pr-107) retains the
  test-fixture failure and strict harness's repository-working-directory requirement.
  The [first retained final-build attempt (restricted)](evidence-access.md#pr-107)
  also failed the distribution audit until
  the two changed **owned** source hashes/descriptions were updated in the active
  adoption manifest; upstream hashes, sources and test adaptations are unchanged.
- **B predeclared repeat protocol:** reuse the unchanged candidate and all frozen
  cases/bundles/summary rules. On this host, pin timing to CPU 2; run one complete
  owned → candidate → owned-control sequence, then a separate owned-control →
  candidate → owned sequence, with the existing seven samples per case. Compare
  each candidate with its designated owned run and publish the independent owned
  control ratios. Control drift over 10% makes the result inconclusive. Stop after
  these two sequences; do not select favorable repeats or discard owned-routed
  cases. No candidate/default-dispatch change precedes the renewed decision.
- **C renewed selection:** profile complete forced-owned parsing and the active
  A hybrid route using the same frozen cases before choosing a cohesive grouping
  interface. Do not re-propose the rejected single-pass candidate as production.
  Fresh profiles show repeated traversal/matching across passes dominates both
  multi/wide calls (`_group`, `imt`, `_token_matching` and `_group_matching`).
  Select one **native no-op pass planner** for flat, delimiter-free statements:
  one native scan identifies absent grouping triggers, while remaining mutations
  stay on existing Python passes. This is a cohesive traversal-elimination
  experiment, not native implementation of 25 grouping passes. Apply it only to
  statements delivered entirely by A, without preprocess filters, under pristine
  defaults and unchanged limits; retain all owned direct-pass APIs. Fall back for
  structural delimiters and large token counts. Keep the candidate disabled by
  default. B retains its formatting-private representation; C owns this private
  parse planner and public-tree mutations stay Python-owned. Use all frozen C
  timing cases and family calculations, two reversed-order release pairs pinned
  to CPU 2, and the existing large isolated-RSS protocol; include planner scanning
  and conversion costs. A is active in both controls. Stop after the two pairs.
- **A integrated regression protocol:** after the final local gate and installed
  matrix, explicitly rebuild release and repeat the unchanged five-family M3-A
  harness twice on CPU 2, including its fresh workers, owned controls and meaningful
  memory probe. Preserve both results regardless of outcome; use the existing
  numerical gate and retain control variation. This checks the active hybrid path
  after adding the disabled grouping experiment, without enabling that experiment.

#### Follow-through outcomes and stopping decision

- **A integrated performance: inconclusive.** Candidate/owned ratios in the two
  fresh release runs were short **0.802 / 0.887**, Unicode **0.814 / 0.883**,
  multi **0.831 / 0.841**, wide **0.829 / 0.732**, and nested **0.777 / 0.764**.
  Wide misses the 0.80 threshold in the first run, so two families do not repeat
  the required gain. Every selected family remains below the 1.10 regression
  limit. Short/Unicode controls drift in the first run; all worker/control samples
  are retained. Meaningful large-call peak-RSS ratios are **1.0195 / 1.0195**,
  within 1.20. This does not replace the original A GO's recorded provenance or
  establish renewed integrated performance acceptance.
- **B: inconclusive, still parked.** Primary-family ratios are multi **0.167 /
  0.181**, wide **0.045 / 0.044**. All numerical candidate regression-family
  gates pass in this repeat, but second-sequence owned controls drift to
  **1.165** (short), **0.613** (nested) and **0.546** (procedural). The predeclared
  control rule therefore blocks GO. The new decision mode validates complete
  workloads, source/build provenance, sampling and actual route evidence; it
  cannot accept a numeric gain with no native processing in a primary family.
  No new memory or installed formatting acceptance is inferred from these timings.
- **C pass planner: no-go, parked.** The native planner identifies absent triggers
  across multiple grouping passes, while Python performs all tree mutations.
  Recursive reference comparisons pass all 13 frozen timing inputs. With the
  candidate enabled, **550 tests passed, 2 xfailed, 1 xpassed**, including all 540
  adapted cases and 13 focused witnesses. Multi-statement ratios **0.864 / 0.874**
  miss 0.80; wide ratios **0.683 / 0.646** pass. Nested/procedural regression gates
  also fail in the repeat. Large isolated-RSS ratios **0.999 / 1.000** pass with
  raised high-water marks. The disabled prototype and resource/Unicode/FOREACH/
  TIMESTAMP regression witnesses are retained; it establishes no production native
  grouping coverage or direct-pass migration.
- **Effort:** approximately 0.25 engineer-day for renewed B and 0.5 engineer-day
  for renewed C (session estimates), within their respective two-day caps. Both
  stop at the predeclared repeat boundary. Production follow-through is not
  recommended for the C planner alone; a new cohesive candidate needs a new
  decision. Further B timing investigation needs an explicit extension to the
  stopping protocol, not favorable-run selection.
- **Checks and review:** the final local gate passes Ruff, rustfmt, Clippy,
  17 Rust tests, keyword generation, **944 Python tests**, and strict split
  acceptance **12/12**. Standards review found no violations; spec review's
  missing route validation was fixed with a negative-control test. New Rust
  planner entries have maximum CC **4**, cognitive complexity **4**. Raw timing,
  profiles, memory, candidate preflight, failed attempts and a post-decision source
  snapshot are indexed [here (restricted)](evidence-access.md#pr-107).

**Escalation required:** #97 remains partial/blocked. Required native processing
cannot be declared complete while B/C are parked, and A's integrated gain gate is
not reconfirmed. Request a scope decision or authorization for a newly bounded
candidate/investigation extension. Native segmentation, all 25 grouping passes,
all functioning formatting combinations/serializers and final integrated release
acceptance remain obligations unless the maintainer explicitly changes scope.

### Stable-timing and grouping-kernel extension — 2026-11-18

The user explicitly authorized a newly bounded investigation of stable timing and
a broader grouping engine, retaining the existing gates. Budget: two engineer-days
including timing diagnosis/tooling, one cohesive prototype and its verification.
The earlier stopping decisions and raw reports remain historical evidence.

- **Timing hypothesis:** seven isolated short calls can observe different cyclic-GC
  phases and host scheduling/thermal state. Diagnose this rather than assume CPU
  affinity alone stabilizes complete calls. Keep GC enabled for acceptance; record
  generation collection counts, process CPU time, wall time and natural thresholds.
- **Measurement extension, frozen before evaluation:** reuse every frozen B/C case,
  options and geometric family summary. Each case/backend gets a fresh worker,
  a sustained warmup, and seven batches of complete public calls, calibrated to at
  least 0.25 seconds per batch. Report all iteration counts and per-call-normalized
  values; comparison is the median of seven values. Collect old cycles before each
  batch, keep automatic GC enabled during calls, and retain all observed collections.
  This explicitly replaces single-call sampling for the new protocol only. It
  changes no workload family, input size, compatibility or numerical threshold.
  Use CPU 2. Each independent run interleaves owned/candidate/owned-control workers
  **per case**, reversing owned/control order in the second run. Require per-case
  control ratios within reciprocal 1.10 bounds and median process-CPU/wall ratio
  at least 0.95 in every worker. Preserve warnings and failed/incomplete attempts.
  Stop after one diagnostic pilot and two complete acceptance runs per operation;
  do not add favorable repeats. Memory remains the isolated large-call protocol.
- **One profile-selected candidate:** replace the cohesive expression/identifier
  grouping cluster (passes 10–23, zero-based in reference order) with a native
  kernel: period, arrays, identifiers, ordering, casts, typed literals, operators,
  comparisons, aliases, assignment, comment alignment and identifier lists. The
  existing profiles attribute substantial multi/wide cost to this cluster's
  repeated `_group`, `imt` and token-navigation work. Snapshot built-in Python
  objects once into a private native arena, run the selected rules natively, and
  apply groups using existing Python `group_tokens`. Retain leaf/group identities,
  exact parent/list mutations, cached-normalization quirks, order and limit errors.
  Unsupported subclasses/types or nondefault limits use the owned cluster before
  any native mutation; unexpected native errors propagate. Initial implementation
  stays disabled. This is a Rust-internal computation representation, not a new
  public object model. Earlier passes and final VALUES grouping remain Python.
- **B/C interface:** C owns this parsing kernel and Python-object mutations; B
  retains its private formatting tree. Reuse rule fixtures and the scanner/type
  vocabulary where useful without a universal tree abstraction. Both grouping
  timing controls retain A's native cursor, so any gain must come from grouping.
- **Decision:** exact applicable compatibility, two-family complete-call gain,
  regressions, meaningful RSS and installed artifacts remain required. A passing
  candidate proceeds under standing authorization; otherwise park it at the
  stopping boundary and record no-go/inconclusive without changing the gates.

The first controlled format pair kept every owned control within 10%, but one
case under-ran the declared 0.25-second minimum (0.2398 seconds in one worker).
Both reports are rejected as invalid protocol implementations, despite their
numeric gains. The sampler extrapolated from one short calibration chunk, which
did not cover later faster warm states. A single bounded **tooling repair** uses
two-second warmup, calibration batches of at least 0.5 seconds and two independent
validation batches, choosing the fastest calibration to size all measured values.
Protocol v2 retains GC enabled, all cases, seven values, the 0.25-second acceptance
minimum, controls and every numerical gate. Preserve v1 evidence; make one final
two-run v2 pair, with no further calibration repairs or favorable repeats in this
investigation. This repairs the measurement implementation, not a failed candidate
or an acceptance threshold.

The v2 formatting pair satisfies the minimum duration and CPU-time checks, but
owned controls still drift (for example nested-40 **1.300** and a procedural
case **0.778**). Formatting therefore remains inconclusive at the stopping boundary;
no additional formatting timing runs are authorized by this extension. Grouping
continues independently with the same v2 sampling rules. Its workers additionally
retain read-only CPU counters, SMT sibling topology, instantaneous frequency and
governor before/after work, to expose host context without changing system settings
or imposing a monitoring process on the measured CPU. These observations do not
override a failed control or establish a causal explanation by themselves.

#### Extension outcome — 2026-11-18

- **Kernel computation delivered:** passes 10–23 execute natively in one arena
  snapshot, while existing Python classes/lists and `group_tokens` retain public
  construction and mutation. Unsupported subclasses, aliased objects/list storage,
  nonplain values, nonboolean cached flags and nondefault limits stay owned before
  native mutation. All public direct-pass functions remain owned; private selected-
  pass witnesses verify the 14 rules without claiming public native migration.
- **Kernel timing: inconclusive, disabled.** Complete parse ratios against the
  active A cursor plus owned grouping are multi **0.644 / 0.641** and wide
  **0.560 / 0.558**. Every case remains below 1.10; all unchanged controls are
  within reciprocal 1.10 bounds. One second-run short-query candidate worker has
  median process-CPU/wall **0.944767**, below the declared **0.95** minimum.
  Do not waive that condition or select a favorable repeat. The measured prototype's
  five-process large-input RSS ratios **1.0008 / 1.0049** pass, with all calls
  raising high-water marks. See [timing (restricted)](evidence-access.md#pr-107)
  and [memory (restricted)](evidence-access.md#pr-107).
- **Formatting timing: inconclusive, disabled.** Numeric multi **0.163 / 0.153**
  and wide **0.046 / 0.046** ratios pass, as do numerical regression checks, but
  control drift persists in the valid-duration v2 pair. The [decision (restricted)](evidence-access.md#pr-107)
  preserves every case, including the nested/procedural/multi control failures.
  The invalid-duration v1 pair and pilot remain retained; no further timings were
  taken after the documented v2 stopping boundary.
- **Compatibility repairs after timing:** preserve lone-surrogate Python values
  while classifying ASCII markers, compare token-type tuple components exactly
  (dotted component names are not canonical paths), and preserve signed snapshot
  offsets plus Python's empty/reversed assignment slices. The malformed witness
  `SELECT p0, p1, p2, p3, p4, x := := a b c d;` exposed a candidate panic and now
  matches the reference. Native index errors propagate as Python errors rather
  than indexing panics. Preflight also rejects shared child-list storage and value
  callbacks before mutation. Four direct placeholder/name-descendant witnesses
  confirm the reference's exact tuple-membership quirk; do not broaden it into
  hierarchical matching. Tests reuse the existing 64 generated verification cases.
- **Final correctness/build evidence:** the local gate passes **1,061 Python
  tests**, 17 Rust tests, Ruff/rustfmt/Clippy, keyword verification and strict split
  acceptance **12/12**. Latest [installed wheels (restricted)](evidence-access.md#pr-107)
  pass **820 tests, 2 xfailed, 1 xpassed** per CPython 3.10–3.14. Separately, with
  the kernel explicitly enabled on each installed interpreter, all 540 adapted
  cases plus 108 kernel cases pass: **645 passed, 2 xfailed, 1 xpassed** per
  interpreter. Activation receipts record actual native calls; no-upstream and
  coexistence probes also observe the experimental kernel and restore its disabled
  default. The [outcome/index (restricted)](evidence-access.md#pr-107)
  verifies captures, activation receipts, diagnostics and source hashes.
- **Evidence boundary and next action:** per-run snapshots identify the timed
  prototype. The final source includes subsequent compatibility repairs and has
  installed correctness evidence, **not fresh performance acceptance**. Earlier
  builds, a stale-extension failure, invalid-duration captures and all numeric/
  control results are preserved. This investigation stops without a GO or default
  dispatch change. Effort remains within the authorized two-engineer-day cap
  (session estimate including tooling repairs and verification). Next work is a
  newly authorized, quiet-host acceptance window for the existing corrected kernel
  and formatter, retaining all gates; a new engine redesign is not justified by
  these results alone. Native segmentation, remaining grouping rules/direct APIs,
  formatter expansion and final integrated release acceptance remain incomplete.

#### Review follow-up — 2026-11-18

The experimental kernel now preserves hierarchical `Keyword.Order` membership,
including dynamic canonical descendants, in both private ordering-pass calls and
public parsing with custom keyword mappings. Other predicates retain their exact
tuple-membership quirks. Controlled timing protocol v3 additionally fingerprints
and snapshots the structural comparator, verifies its recorded bytes, and requires
identical per-case reference-output signatures across the independent runs. It
retains v2 calibration, workloads and numerical/host-quality gates, while rejecting
older reports that lack this evidence. Historical reports and installed captures
remain unchanged and describe their original sources; these review fixes do not
establish fresh installed-matrix or performance acceptance. The kernel remains
disabled and the recorded stopping boundary still applies.

Focused rebuilt-native verification passes **125 tests**. The full local gate
passes **1,071 Python tests**, 17 Rust tests, Ruff/rustfmt/Clippy, keyword-table
verification and strict native split acceptance **12/12**. Gitleaks also passes
against the review-fix diff using a temporary index.

#### Controlled-timing dependency inventory — 2026-11-21

Issue #109 introduces protocol v4 around the single
[`controlled-timing dependency manifest`](../benchmarks/m3-controlled-timing-dependencies.json).
The manifest drives local source fingerprints, exact retained snapshots and the
decision reader's required-record checks. It includes native and owned Python
sources, build/dependency inputs, the M3-B/M3-C workload definitions and selected
SQL sources, `tree_comparison.py`, and shared timing/capture helpers. The manifest
bytes are themselves snapshotted and verified. Reference and tool provenance is
recorded with stable logical identities and source/version hashes, without using
machine-specific absolute paths as portable evidence IDs.

The v4 decision validates that each declared local dependency has exactly one
matching fingerprint and byte-verified snapshot, that external identities are
complete and pinned, and that each worker used the recorded workload manifest and
native extension. It retains v3's paired reference-output signature check and all
existing timing, route, GC, duration, control-drift and CPU/wall gates. Protocol
v1–v3 captures and outcomes remain byte-for-byte historical; the v4 reader rejects
them rather than upgrading them. This provenance change introduces no new timing
acceptance run and does not change the recorded performance outcome. Focused
verification passes **21 controlled-timing tests**; the full local gate passes
**1,151 Python tests**, **17 Rust tests**, and strict native split acceptance
**12/12**.

The Python 3.10 CI follow-up converts validated repository glob patterns to strings
before calling `Path.glob()`; passing a `Path` pattern raises `TypeError` on that
interpreter. After rebuilding the extension in a separate locked CPython 3.10.21
environment, `python -m pytest tests/test_m3_controlled_timing.py -q` passes all
**21 tests**. The CPython 3.13.15 development gate was repeated and passes the
counts above. These are local checks, not a new installed acceptance matrix.

| Required area | Current status | Evidence / next action |
| --- | --- | --- |
| Default scanning and public split | Existing native split coverage; not parsing/formatting migration completion | [S15](successor-s15-acceptance.md); preserve strict split gate |
| Public lexer tokenization | Owned Python; A's native cursor currently serves parsing only | Preserve the public iteration/configuration contract in future native integration |
| Compatible token delivery and token-preserving segmentation | Active hybrid route passes installed correctness; integrated gain gate not reconfirmed; native segmentation incomplete | [Follow-through](#integrated-follow-through--2026-11-17); resolve performance evidence and native segmentation |
| 25 grouping passes and direct-pass behavior | Guarded 14-pass cluster automatically enabled, verified and unreleased under #114 with control variance accepted; 11 passes and public direct-pass native dispatch incomplete | [#114 marker-guard final outcome](#mutable-marker-final-outcome--2026-12-05); [ADR 0005](adr/0005-issue-114-control-variance-waiver.md); #112 stays historically inconclusive |
| Built-in formatting options/combinations and serialization | Guarded flat-SELECT default dispatch, five-version installed slice and final-source timing/RSS pass; unreleased; general formatting incomplete | [Frozen boundary](#frozen-115-production-boundary), [final-source outcome](#final-source-formatter-outcome--2026-11-25); #112 remains historical/inconclusive |
| Shared verification and final installed matrix | Narrow formatter matrix and final runtime gates pass; active hybrid parsing has installed correctness; full native integrated acceptance remains | [Final formatter matrix/activation and performance](#final-source-formatter-outcome--2026-11-25), [earlier kernel matrix (restricted)](evidence-access.md#pr-107); broader performance/coverage obligations remain |

The active hybrid path has installed compatibility evidence, not complete native
parsing or final milestone acceptance. The required processing and performance
gaps above remain explicit blockers.

### Evidence storage boundary — 2026-11-21

The maintainer approved moving all raw evidence added by PR #107 to a private
archive, retaining every attempt and exact file byte.
The [compact evidence index (restricted)](evidence-access.md#historical-source-reports) pins the archive
commit, manifest hash, four bundle paths and exported-source identity. Detailed
inventories and applicable notices live with the archive; frozen inputs, reusable
tools and required fixtures stay here. Evidence already on `master` is outside
this first migration. Historical outcomes and measured-source boundaries above
are unchanged.

New M3 and generic evidence captures default to fresh ignored
`reports/evidence/` paths. [Explicit fetch/verify](../benchmarks/README.md#raw-evidence-storage)
restores archived bundles for audit and decision replay; routine tests and CI do
not download them. A hash-valid failed attempt remains failed, and the v4 reader
rejects historical v1–v3 reports. Publish and verify the archive
before committing source-side removal or citing new archived evidence. The
agreed source-branch cleanup uses a later squash merge, not a history rewrite.

Local relocation verification passes **1,084 Python tests**, 17 Rust tests,
Ruff/rustfmt/Clippy, keyword verification and strict native split acceptance
**12/12**. Offline audit compares all **1,308 migrated files / 28,391,573 bytes**
against the original source tree; historical formatting/kernel replay remains
inconclusive and the current v4 reader rejects both old report pairs. Existing
installed-event captures retain their original five-interpreter counts. These
are archival integrity and local development checks, not new installed builds
or performance measurements. Remote publication/retrieval must be verified
after the evidence commit is pushed.

### Differential token-predicate matrix — 2026-11-21

The [focused matrix](../tests/test_m3_grouping_predicate_matrix.py) adds 59
selected-pass witnesses whose expected recursive trees are produced directly by
the pinned sqlparse 0.6.1 grouping operations. Each supported case asserts the
private candidate accepted the native route, retains leaf identity, compares
exact token types/values and group shape, and checks parent links. The fixtures
cover the cluster's trigger, previous-value and following-value token predicates:
exact `Token.match`/type equality, exact tuple membership, the hierarchical
`Keyword.Order` and `Number` boundaries, `is_keyword`-based NULL/AS behavior,
and operator/list value sets. Canonical immediate and nested descendants are
paired with negative dotted-component paths such as `Keyword["Order.Custom"]`
and `Literal["Number.Integer"]`; existing cached-normalization and
navigation/mutation witnesses remain in the kernel suite.

The public custom-keyword `parse()` witness asserts an actual native cluster
call while matching the reference tree. A noncanonical tuple token-type witness
asserts explicit candidate rejection, unchanged object/list state at rejection,
then successful owned grouping equivalent to the reference. Existing selected-
pass and unexpected-error tests retain the public direct-pass and
error-propagation boundaries.

Two temporary classifier mutations were detected: reducing `Keyword.Order`
membership to exact type matching failed both immediate and nested descendant
witnesses; broadening exact `Operator.Comparison` matching to descendants failed
the negative comparison-marker witness. Both edits were restored before the
final build. Rebuilt-native focused verification passed **171 tests** with
`.venv/bin/python scripts/dev.py native-test tests/test_m3_grouping_predicate_matrix.py tests/test_m3_grouping_kernel.py -q`.
The full `.venv/bin/python scripts/dev.py check` gate passed Ruff, rustfmt,
Clippy, keyword-table verification, **17 Rust tests**, **1,144 Python tests**,
and strict frozen native split acceptance **12/12**. These are local
Linux/CPython 3.13 correctness checks; the grouping kernel remains disabled, and
no new installed-artifact or performance acceptance is established.

### Issue #112 bounded protocol-v4 window — 2026-11-22

The maintainer assigned [#112](evidence-access.md#historical-development-records),
then paused after preparation until a quiet host window was available. The
maintainer said **continue** on 2026-11-23. **The bounded evaluation has now stopped:
kernel inconclusive; formatter inconclusive.** Both defaults remain disabled.

#### Source, preparation and frozen procedure

- Corrected source: `a1f6e16bfd0941842418c15da0ea0094f45ea35f`; release extension
  SHA-256 `b154e79cdc1cbeb2068c376a5e615a611870e45605d6066b98ab9758786ec343`.
  Protocol-v4 inventory SHA-256:
  `9951a9a2882762e3fb23220c42b9ecccde33ea462cb71704463ccb1f5086c540`.
  All 51 declared local dependencies, external identities and byte snapshots were
  verified. Linux x86-64, CPython 3.13.15, sqlparse 0.6.1, rustc 1.99.1 and maturin
  1.16.0 match preparation. Neither candidate nor the measurement harness changed.
- Preparation ran `uv sync --locked --no-install-project`, then
  `FAST_SQLPARSE_BUILD_PROFILE=release .venv/bin/maturin develop --locked --release`.
  Checkout-local package/extension origins and disabled defaults were checked.
  Focused release checks passed **210 tests**. Kernel preflight matched **13/13**
  recursive reference trees with 156 native calls and no fallback; formatting
  matched **39/39** frozen comparisons, with five primary cases native. Strict
  frozen split acceptance passed **12/12**, with no token/split/route gaps.
- With the kernel enabled, the 540 adapted cases produced **537 passed, 2 xfailed,
  1 xpassed**, observing 561 native calls. The formatter-enabled adapted run had the
  same pytest counts but zero native formatter calls: its outer activation
  assertion failed and is retained, rather than counted as native coverage.
  Focused tests and the frozen formatting preflight separately establish the
  applicable native route and exact results. No unresolved reference mismatch was
  observed; these are checkout-local checks, not installed-artifact acceptance.
- Read-only continuation checks found no competing compute job and low load.
  Timing was serialized on CPU 2 (SMT sibling 10, `powersave` governor); no system
  settings changed. Each candidate received one three-case diagnostic pilot.
  Before the pilots, the plan required an early stop on inadequate readiness.
  After pilot review, the formatter procedure was frozen before its first
  acceptance capture: every frozen case, unchanged calibration, seven batched
  complete-call values per worker, enabled GC, forward then reverse controls,
  all v4 provenance/route/reference checks, and every numerical/quality gate.
  No replacement captures or calibration extensions were taken.

#### Independent outcomes — 2026-11-23

**Kernel: inconclusive; stopped before acceptance.** The pilot's `nested_40`
owned-control/owned ratio was **1.879080**, outside reciprocal 1.10 bounds.
Multi/wide pilot controls were **0.910811 / 0.956449**. All nine workers passed
duration and CPU/wall checks (minimum batch **0.513379 s**; minimum worker median
CPU/wall **0.999453**), which does not offset the failed control. Diagnostic
multi/wide candidate ratios **0.547249 / 0.520335** are not complete-family or
independent-run acceptance. The readiness stop consumed **0/2** acceptance
attempts and did not refresh kernel RSS; historical prototype memory does not
qualify this corrected build. No further kernel captures belong to this window.

**Formatter: inconclusive; two acceptance attempts exhausted.** Its pilot passed
all controls (ratios **0.983189–1.010284**) and worker-quality checks. Both complete
v4 captures passed reference-output, source/build, route, snapshot, GC, duration
and CPU/wall validation. Five of 13 primary cases used the native flat-SELECT
formatter in each run; owned-routed cases remain in every family calculation.

| Complete-call family, candidate / owned | Forward run | Reverse run |
| --- | ---: | ---: |
| Short | 0.047534 | 0.066486 |
| Nested | 0.997261 | 0.993400 |
| Procedural | 0.983383 | 1.019311 |
| Unicode/comments | 1.014666 | 1.004144 |
| Multi-statement | 0.164554 | 0.162442 |
| Wide statement | 0.048253 | 0.048142 |

The forward run fails five controls: short **0.707379**, nested-12 **1.837266**,
MySQL-handler-1 **1.715965**, casewhen-procedure-4 **0.581170**, and huge SELECT
**0.594132**. Its handler candidate/owned ratio **1.721874** also exceeds the
per-case regression gate, so `numerical_pass` is false despite passing success
families. All reverse-run controls pass (**0.936744–1.024481**). Minimum batch
durations are **0.398521 / 0.468214 s**; minimum worker median CPU/wall ratios are
**0.998426 / 0.998166**. The existing v4 reader replays the pair as
`outcome=inconclusive`, `quality_pass=false`; the passing reverse run cannot
replace the first run.

Fresh formatter RSS evidence matches the evaluated source/release extension and
exact reference output. Five fresh workers per backend/probe measured complete
public calls, including dispatch, conversion, allocation and native memory. All
20 large calls raised process high-water marks beyond the input-built baseline:

| Frozen probe | Owned median peak KiB | Candidate median peak KiB | Ratio |
| --- | ---: | ---: | ---: |
| 1,200 long-name statements (19,704,089 bytes) | 106,028 | 85,900 | 0.810163 |
| 600 long-name columns (9,845,703 bytes) | 123,960 | 66,920 | 0.539852 |

Both RSS ratios pass 1.20, but cannot offset the timing-quality failure. The first
owned-memory invocation failed because its file-executed child could not import
`benchmarks`; the direct diagnostic and failure log are retained. One corrected
owned/candidate pair used `PYTHONPATH="$PWD"`, with no source change or timing
replacement. The [memory command examples](../benchmarks/README.md#milestone-3-b-formatting-candidate)
now include that required import path.

#### Retention, effort and stopping boundary

Exact commands, worker stdout/stderr, snapshots, reference signatures, pilots,
both formatter attempts, memory results, failed setup attempts and preparation
receipts are [published in the private evidence archive (restricted)](evidence-access.md#issue-112).
The byte-identical [outcome/index (restricted)](evidence-access.md#issue-112),
[frozen procedure (restricted)](evidence-access.md#issue-112)
and [formatter decision (restricted)](evidence-access.md#issue-112)
retain the original source/build and stopping boundaries. Their capture-time
publication-pending notes remain historical; publication followed the maintainer's
completion instruction on 2026-11-24.

`retain.py` revalidates all four captures, replays the timing decision, checks raw
memory samples and source/build identity, and seals provenance/license notices
and a byte-for-byte preparation copy. Its **440-file** inventory plus the original
manifest is retained unchanged (441 files, 7,347,596 bytes); bundle-manifest
SHA-256 is `71a57ba898db29a818dbd5c0ffa9b4d3de99232a6ecf77c9039f72dd3bdcf234`.
The [maintainer source index (restricted)](evidence-access.md#historical-source-reports) retains the
original private archive commit and repository-manifest SHA-256
`e2de3fbbfec49a7d2b407d6af11d1e8ce345a361782a3ef837d5547f4770f152`.
Fresh remote retrieval and offline verification passed **1,756 inventoried files**
on 2026-11-24, including the earlier archive. The extracted bundle independently
passed its original sealed manifest. No historical/frozen capture was changed.

```bash
.venv/bin/python -m benchmarks.evidence_archive fetch issue-112
.venv/bin/python -m benchmarks.evidence_archive verify issue-112
```

These commands require a fresh fetch destination; the [archive guide](../benchmarks/README.md#raw-evidence-storage)
describes explicit destinations and authenticated retrieval. Archive integrity
does not change either inconclusive decision or establish installed acceptance.

**Effort:** approximately **0.5 engineer-day total** (session estimate including
preparation, verification, captures, memory evaluation and retention; waiting time
excluded), within the two-day cap. **No rollout is recommended without a new
candidate-specific GO.** Conditional bounded rollout estimates after that gate
are **2–3 engineer-days for the 14-pass kernel** (verified parse boundary,
identity/error/limit checks and five-interpreter installed artifacts) and
**3–5 engineer-days for the narrow flat-SELECT formatter** (verified grammar/option
dispatch, errors/customization and the same installed matrix). Direct grouping
APIs, the other 11 passes and wider formatting remain outside those estimates.

**Separate infrastructure follow-up scope:** cap diagnosis at one engineer-day;
identify the residual within-case owned-control drift using retained scheduling,
frequency, SMT and GC context, without assuming a cause from these observations.
Any system tuning, privileged settings, machine change or new acceptance window
requires a separate infrastructure decision. This window starts none of them.
Independent #113 token-pipeline work may continue. Neither #114 nor #115 is
unblocked by an inconclusive decision; installed Linux CPython 3.10–3.14 rollout
acceptance and all remaining #97 integrated-processing/performance obligations
remain outstanding.

### Issue #115 control-drift diagnosis — 2026-11-25

The maintainer authorized the separate infrastructure diagnosis after #115's
formatter-GO prerequisite was found unmet. The one-engineer-day-capped diagnosis
stopped after offline analysis: no host settings, candidate/default dispatch or
measurement protocol changed, and no timing workers or new acceptance captures
ran. **SMT sibling activity is the leading explanation for the control drift;
causality and the interfering process are not established.** #112's decisions and
#114/#115's candidate-specific GO requirements remain unchanged.

**Source and replay.** Fresh authenticated retrieval and offline verification of
the [commit-pinned #112 archive (restricted)](evidence-access.md#issue-112)
passed all **1,756** inventoried files. Recomputing medians, CPU/wall and minimum
batch duration from raw samples, then using the archived `summarize()` function,
reproduced both formatter summaries exactly: five failed forward controls, zero
failed reverse controls. This replays the control-quality symptom, not the full
native-build-dependent acceptance decision. The diagnostic replay exits **1**
while the historical drift remains present; that is an expected result.

**Observation.** All **32 control pairs / 96 workers** across `kernel-pilot`,
`format-pilot`, `format-run1` and `format-run2` were examined. Each embedded worker
matched its raw stdout JSON; paired controls agreed on input/output signatures,
extension hash, actual route, enabled GC/thresholds and CPU-2 affinity. Every host
snapshot reported SMT siblings `2,10` and the `powersave` governor. From each
worker's before/after `/proc/stat` snapshots, sibling activity is the delta of
CPU-10 user + nice + system + irq + softirq + steal ticks divided by the delta of
its first eight counters (excluding duplicate guest counters). Steal deltas in
these workers are zero. Activity covers the **whole worker observation interval**,
including warmup, calibration and between-batch work, not just timed batches.

| Capture / case | Control / owned time | CPU-10 activity: owned / control |
| --- | ---: | ---: |
| Kernel pilot / `nested_40` | 1.879080 | 2.55% / 99.92% |
| Formatter forward / `short_query` | 0.707379 | 69.59% / 2.70% |
| Formatter forward / `nested_12` | 1.837266 | 3.16% / 56.66% |
| Formatter forward / `real_mysql_handler_1` | 1.715965 | 28.79% / 99.89% |
| Formatter forward / `real_casewhen_procedure_4` | 0.581170 | 98.09% / 2.78% |
| Formatter forward / `real_huge_select` | 0.594132 | 89.64% / 5.93% |

The slower worker has the busier sibling in all six failing pairs. Their sibling
activity differences are at least **53.50 percentage points**; the other 26 pairs
differ by at most **18.57 points**. These are retrospective observations, not a
new readiness threshold. Stable ratios do not prove isolation: forward
`real_mysql_handler_8` has **97.34% / 99.79%** sibling activity and passes its
control at **0.998245**, while owned time is **20.227 ms**, versus **11.520 ms**
in the low-sibling-activity reverse run.

**Competing explanations.** CPU-time ratios track the six failing wall-time
ratios; their paired controls' individual batches have CPU/wall at least
**0.99875**, so off-CPU scheduling loss is not the dominant measured difference.
SMT resource contention can slow a running process without lowering CPU/wall.
Collection counts/batch selection do not explain the entire pattern: the kernel
`nested_40` controls both use 256 calls and `[23, 2, 0]` collections per batch;
formatter `nested_12` controls both use 512 and `[19, 1, 0]`. The latter also
switches from about **1.35 ms** during final calibration to **2.49 ms** in the
timed median with unchanged loop/collection counts. Collection duration was not
recorded, so a GC contribution is not excluded. Two endpoint frequency readings
cannot establish effective frequency during samples or exclude thermal/power
effects. The archive lacks per-batch sibling counters, task attribution and
cycle/frequency traces needed to distinguish these mechanisms causally.

**Reproduce the sibling comparison** after [fetching/verifying #112](../benchmarks/README.md#raw-evidence-storage)
into its default directory. This command only reads existing reports:

```bash
.venv/bin/python - reports/evidence/issue-112 <<'PY'
import json
import statistics
import sys
from pathlib import Path

root = Path(sys.argv[1]) / "benchmarks/issue-112-acceptance-20261123"

def sibling_activity(worker):
    counters = []
    for moment in ("host_before", "host_after"):
        line = next(line for line in worker[moment]["cpu_counters"].splitlines()
                    if line.startswith("cpu10 "))
        counters.append([int(value) for value in line.split()[1:9]])
    delta = [end - start for start, end in zip(*counters)]
    return 100 * (sum(delta) - delta[3] - delta[4]) / sum(delta)

for capture in ("kernel-pilot", "format-pilot", "format-run1", "format-run2"):
    report = json.loads((root / capture / "report.json").read_text())
    for case, workers in report["workers"].items():
        owned, control = workers["owned"], workers["owned-control"]
        medians = [statistics.median(s["wall_seconds"] / s["loops"]
                                    for s in worker["samples"])
                   for worker in (owned, control)]
        ratio = medians[1] / medians[0]
        if not 1 / 1.10 <= ratio <= 1.10:
            print(capture, case, f"{ratio:.6f}",
                  f"{sibling_activity(owned):.2f}%/{sibling_activity(control):.2f}%")
PY
```

**Recommended infrastructure decision.** Reserve the complete physical core
(CPU 2 **and** sibling 10), with competing work excluded from both logical CPUs
throughout a future measurement session. Affinity on CPU 2 alone does not provide
that reservation. In a separately authorized diagnostic session, record sibling
activity at batch boundaries, relevant task/context-switch observations and
available effective-frequency/thermal context, outside the measured call region.
Use a fixed, predeclared owned-only diagnostic budget and stop on interference;
demonstrate stable repeated controls without relying on CPU/wall alone before
proposing a fresh bounded acceptance window. Scheduling/isolation changes and any
measurement-instrumentation changes need explicit scope and fresh provenance;
neither this recommendation nor low sibling activity grants a GO or waives any
existing compatibility, numerical, host-quality, RSS or installed-artifact gate.

**Isolation follow-through — 2026-11-25:** the maintainer approved temporary
runtime CPU-set isolation with restoration and a 30-minute owned-only diagnostic
window (one before/after round over `nested_12`, `real_mysql_handler_1` and
`real_huge_select`, without replacement rounds). Read-only preflight reconfirmed
CPU 2/10's shared core and cgroup-v2 CPU-set support; `user.slice`, `system.slice`
and `init.scope` each retained unrestricted `AllowedCPUs` and effective CPUs
`0-15`. Execution stopped because the harness explicitly denied `sudo -n true`
before it reached the OS. Neither diagnostic round started, no CPU sets changed,
and no restoration was needed. Privileged access or a maintainer-run setup is
required before the diagnostic procedure can be completed and frozen; no new
acceptance window was started.

The maintainer subsequently offered to run the privileged command manually. A
one-shot local runner and frozen protocol were prepared under ignored
`reports/evidence/issue115-isolation-20261125/`: three cases, two fresh owned
controls per case in each phase, batch-boundary telemetry, a housekeeping-core
observer, a 1,800-second systemd service limit, and independent finally/ExecStopPost
restoration checks. **12 offline runner checks**, including partial-setup failure,
worker timeout and restoration failure, pass; shell syntax, static systemd-unit
validation and runner lint pass. The current release rebuild's formatter checks
pass **14 tests**, and all three preflight outputs match sqlparse 0.6.1 exactly.
Preparation retained its initial inventory failure and a pre-timing amendment for
sub-clock-tick CPU-counter observations; neither consumed a diagnostic round.
At handoff, manual execution was pending. These preparation checks establish neither
successful privileged isolation/restoration nor a new performance outcome.

#### Maintainer-run isolation outcome — 2026-11-25

The maintainer executed the one-shot runner. Both rounds completed in
**133.722 seconds** through the first restoration receipt, within the 30-minute
service limit. All **12 normal-user workers / 84 timed batches** completed on
CPU 2 in the dedicated slice, using only the owned formatter. The three ordinary
workload groups' effective masks were `0-1,3-9,11-15` during isolation. Both the
finally cleanup and independent ExecStopPost receipts exactly match the original
empty `AllowedCPUs` and effective `0-15` settings for all three groups; fresh
read-only systemctl checks agree. The service exited successfully and is inactive.

The source/build fingerprints and frozen runner bytes still verify against the
prepared protocol (`5442cae` source revision). Raw-sample reanalysis matches worker
stdout medians and confirms seven values per worker, the normal UID, CPU affinity,
owned routes and unchanged GC thresholds. All **244 observer records** are free
of observer errors or unexpected populated top-level groups. The local evidence,
derived analysis and checksummed raw inventory remain under ignored
`reports/evidence/issue115-isolation-20261125/`; publication is separate.

| Owned-only case | Before control / owned | Isolated control / owned | Isolated medians: owned / control |
| --- | ---: | ---: | ---: |
| `nested_12` | 1.006310 | 0.989054 | 1.291549 / 1.277412 ms |
| `real_mysql_handler_1` | 1.000041 | 1.002283 | 1.319293 / 1.322306 ms |
| `real_huge_select` | 1.000142 | 1.002945 | 103.956120 / 104.262307 ms |

All six pairs are within the unchanged reciprocal-1.10 control bounds. Across all
84 timed observations, minimum CPU/wall is **0.999620**, minimum batch duration is
**0.629867 s**, and CPU-10 activity in every batch-bracketing interval is **0%**
in **both** phases. Isolated worker medians are **0.50–2.25% slower** than their
matching before workers. The before round therefore did not reproduce the
historical interference: this session demonstrates functioning reservation,
restoration and stable sampled controls, **not an isolation speedup or causal
confirmation** of the historical SMT explanation.

Residual observations remain explicit. One isolated huge-SELECT owned value is
**118.254 ms** versus its **103.956 ms** median, producing **5.09%** sample CV;
the corresponding final frequency endpoint is about **2.30 GHz**. Core throttle
counters increased by **2,402 / 2,210** across before/isolated batch-bracketing
intervals. Endpoint/bracketing observations do not measure effective frequency
or prove a thermal cause, and the control-quality floors still passed. Preserve
these signals in a future evaluation rather than treating isolation as a host-
quality guarantee or inventing a replacement acceptance criterion.

Recompute and verify the local derived analysis without timing or modifying the
capture:

```bash
.venv/bin/python reports/evidence/issue115-isolation-20261125/analyze.py --verify
```

**Decision:** the approved infrastructure diagnostic is complete; no further
diagnostic or acceptance captures are authorized by this session. A separate,
bounded **formatter-only acceptance window** under the same core reservation is
the next rollout prerequisite: retain the declared workloads/families, two
opposite-order captures and all existing compatibility, provenance, numerical,
host-quality and meaningful-RSS gates. Record the observed frequency/throttling
context and keep the candidate disabled until a valid formatter GO. #112 remains
historical/inconclusive; #115's final dispatch/build evidence and installed Linux
CPython 3.10–3.14 acceptance remain outstanding.

#### New formatter-only window authorization — 2026-11-25

After reviewing the completed infrastructure diagnostic, the maintainer approved
a separate formatter-only acceptance window: **two engineer-days maximum**,
**one pilot**, then **two opposite-order acceptance attempts**, counting invalid
or aborted attempts and allowing no replacements. All existing gates and frozen
workloads remain unchanged; fresh applicable RSS must match the evaluated build.
Use the verified core reservation and automatic restoration, retain the observed
frequency/throttling context, and stop early on inadequate readiness or decisive
evidence. This authorization starts no kernel evaluation and changes neither the
candidate/default dispatcher nor #112's historical inconclusive outcome. New
evidence belongs under ignored `reports/evidence/issue115-formatter-window-20261125/`.

Preparation completed all development-gate components: lint/fmt/clippy, **17 Rust
tests**, current keyword generation, **1,384 Python tests** and strict native split
**12/12**. The initial full-helper invocation hit the tool's 300-second timeout
after pytest while strict acceptance was starting; the strict component then
passed separately. A fresh release rebuild retains native SHA-256
`3e6fe9fb485ab62fac245172ee633287c3b25afdfa3c58b59540f23566b7a6a3`.
On release, **61 focused tests**, **39/39 frozen formatting comparisons** (five
native primary cases) and strict split **12/12** pass. Candidate-enabled adapted
tests report **537 passed, 2 xfailed, 1 xpassed**, but zero native binding calls;
their compatibility counts are not native formatter coverage. Eight offline
window safety checks cover attempt budgeting, aborted-attempt retention, process-
group cleanup and partial RSS-worker logs. No pilot or acceptance attempt has
started; the frozen maintainer-run wrapper is the next execution step.

#### Formatter window outcome and bounded rollout — 2026-11-25

**Verified formatter investment GO.** The maintainer ran the newly authorized
window under physical-core reservation. One passing pilot was followed by exactly
two complete opposite-order attempts; no replacement capture was taken. The full
v4 reader independently replays as `timing-go`, with numerical and quality gates
passing. Every selected primary/regression case remains in its original family.

| Complete-call family, candidate / owned | Forward | Reverse |
| --- | ---: | ---: |
| Short | 0.067441 | 0.068513 |
| Nested | 0.997846 | 1.002162 |
| Procedural | 0.997465 | 1.003287 |
| Unicode/comments | 0.989382 | 1.001260 |
| Multi-statement | 0.163930 | 0.163497 |
| Wide statement | 0.046442 | 0.046314 |

The two declared primary families exceed the 20% improvement requirement in both
runs. Worst individual candidate/owned ratio is **1.008372**, below 1.10; all
26 owned-control ratios are **0.988843–1.006740**. Across **78 acceptance workers /
546 values**, minimum batch duration is **0.511895 s** and minimum worker-median
CPU/wall is **0.999753**. Five of 13 primary cases execute natively in each run;
the eight owned-routed cases are included, not discarded. All reference-output,
actual-route, GC, dependency inventory, snapshot and source/build checks pass.

Fresh native-inclusive RSS uses five execs per backend/probe (**20 workers**).
Every large call raises its high-water mark beyond input construction; the raw
child stdout matches the aggregate report and exact reference output:

| Frozen probe | Owned median peak KiB | Candidate median peak KiB | Ratio |
| --- | ---: | ---: | ---: |
| 1,200 long-name statements | 106,236 | 85,996 | 0.809481 |
| 600 long-name columns | 124,140 | 67,080 | 0.540358 |

Both pass the unchanged 1.20 RSS bound. The window took **965.376 seconds** through
first restoration, within its service and two-engineer-day effort caps. All
**1,752 observer records** are free of observer errors or unexpected populated
groups. Both cleanup receipts and fresh systemctl checks confirm original CPU
sets; the service exited successfully and is inactive. This establishes valid
measurements under reservation, not a causal proof about the earlier noisy host.

**Identity and retention:** source `5442caea2bc5b040a9190a8f1167b837c87b0205`,
release extension SHA-256
`3e6fe9fb485ab62fac245172ee633287c3b25afdfa3c58b59540f23566b7a6a3`.
Exact raw captures, attempt markers, protocol/driver/source/native snapshots,
license notices, RSS children and both restoration receipts remain under ignored
`reports/evidence/issue115-formatter-window-20261125/`. Independent reanalysis
sealed their inventory in `analysis.json`; publication is separate. The retained
analysis can be verified without requiring a future checkout to keep these old
source bytes:

```bash
.venv/bin/python reports/evidence/issue115-formatter-window-20261125/analyze.py --verify
```

The pre-edit live-source audit also passed. This is the fresh candidate-specific
GO authorized after the infrastructure diagnosis; it does not rewrite #112's
inconclusive historical reports or establish installed-artifact/ship acceptance.

**Bounded #115 rollout:** retain the previously estimated **3–5 engineer-days**
for the existing restricted grammar, explicit default-lexer/pipeline/limit guards,
automatic public dispatch, CLI/pre-commit behavior and the Linux CPython 3.10–3.14
installed artifact matrix. Do not broaden Rust grammar, option bundles, grouping
or serialization. Freeze the exact grammar/options and regression witnesses before
production edits. Final source/dispatch changes require their own predeclared
release verification protocol (one readiness pilot, at most two opposite-order
captures, no replacements, fresh matching RSS and all original gates); they are
not extra attempts in this now-closed investigation window. No additional
investment captures are authorized here. General native formatting and #97
completion remain outstanding.

##### Frozen #115 production boundary

The accepted Rust parser/renderer is unchanged. Native formatting requires an
exact built-in `str`, ASCII text, `encoding=None`, the pristine default lexer,
supported unmodified pipeline components and default grouping depth/token limits
(100 / 10,000). Built-in normalized option values must match this bundle; extra
keys or non-builtin normalized value types select owned formatting:

```python
keyword_case="upper", reindent=True,
identifier_case=None, output_format=None,
strip_comments=False, use_space_around_operators=False, strip_whitespace=True,
indent_columns=False, reindent_aligned=False, indent_after_first=False,
indent_char=" ", indent_width=2, wrap_after=0,
comma_first=False, compact=False, right_margin=None
```

Omitted values use the existing validator's normalization/defaults. Explicit
`output_format="sql"` or extra options still use owned execution. Supported bytes,
streams, explicit encodings, string subclasses and surrogate inputs retain owned
input handling. Normalization/validation and their errors run before dispatch.

The recognized statement shape is `SELECT columns FROM table [bare_alias] WHERE
identifier=integer [;]`. `columns` is a comma-separated list of unquoted default-
lexer `Name` identifiers, optionally dot-qualified with no space around dots;
each may have a directly attached `+NumberInteger` and a whitespace-separated
`AS Name` alias. Table and WHERE identifiers use the same unquoted/dotted rule.
The WHERE equality has no spaces around `=`. Names/numbers must have those exact
default-lexer token categories; this is not a dialect-semantic SQL grammar.

Input starts at `SELECT`, with no leading/trailing whitespace. Multiple statements
require a semicolon and exactly one LF between statements; the final semicolon is
optional. The existing byte prefilter rejects quotes/backticks, parentheses,
comments and ASCII-word occurrences of `case`, `union`, `begin`, `create`, `join`,
`group`, `order`, `having` or `limit`; the Python first-column guard also rejects
`case`, `distinct`, `all` and `top`. Wildcards, literals, nested expressions,
functions, other clauses/statements and Unicode select owned formatting. A native
grammar rejection explicitly resumes owned formatting (the route diagnostic may
report a hybrid native probe followed by owned stages). Unexpected native failures
propagate. The existing 10,000-scanned-token statement cap rejects to owned
processing so reference resource errors are preserved.

CLI integration may strip its file/output/encoding controls only after reading
and decoding text and validating options; this presents the same normalized
formatting bundle to public dispatch. Existing error/file behavior and default
pre-commit arguments remain intact. Only calls requesting the accepted
reindent/uppercase-keyword combination can gain native formatting.

Final rollout verification is limited to this boundary. The final-release
measurement protocol will retain one pilot, at most two complete opposite-order
captures with no replacements, all original families/quality/gain/regression
rules and fresh five-exec RSS probes. Installed activation receipts and audited
wheel/native/Python bytes must cover CPython 3.10–3.14. All heavy builds/tests run
before isolated timing. A failed final gate prevents a ship claim; it does not
authorize retries or scope expansion.

##### Installed rollout checkpoint — 2026-11-25

Automatic narrow-slice dispatch is implemented in the working tree. Admission now
checks the actual default lexer type, builtin normalized option types, relevant
pipeline constructors/callbacks and grouping functions/limits. Regression witnesses
demonstrate owned execution for custom lexer subclasses, callbacks/factories and
an equality-overriding string option; unsupported inputs/errors remain compatible.
The CLI separates already-applied file/encoding controls from formatting options,
allowing eligible stdin/files/in-place calls to reach native formatting while
preserving file/error behavior and default hook arguments. Rust grammar is
unchanged. Only the two changed runtime-owned hashes/modification notes in the
live source-adoption manifest were refreshed; upstream provenance, adapted tests,
frozen corpora and historical captures were preserved.

The final development gate `.venv/bin/python scripts/dev.py check` exits **0**:
Ruff, rustfmt, Clippy, current keywords, **17 Rust tests**, **1,444 Python tests**,
and strict frozen native split **12/12** pass. A stale shared-acceptance test was
updated to verify restoration of its caller's formatter flag rather than require
the old disabled default.

The audited release-wheel matrix completes on **Linux x86-64 / CPython
3.10–3.14**. Each interpreter executes **646 selected cases: 643 passed,
2 xfailed, 1 xpassed**, including all 540 adapted nodes with their original
537/2/1 accounting. Every version also passes strict native split **12/12**,
no-upstream operation, two-way lexer/coexistence isolation, filter lifecycle and
right-margin checks. Ten standalone installed activation receipts verify exact
Python/native/typing bytes against the audited wheels and actual public/console/
module native calls. All five independent installed pre-commit environments
record an eligible native hook result, in addition to their ordinary file effects.

The first matrix attempt stopped because the hook probe assumed a flat
`py_env-*` path; an absolute interpreter selector creates nested cache directories.
Discovery now accepts nested named/absolute environments and rejects directories
and unrelated cache executables, with three regression checks. The failed report
is retained at `reports/evidence/issue115-rollout-installed-20261125/`. The fresh,
complete matrix is `reports/evidence/issue115-rollout-installed-v2-20261125/`.
Raw report/source hashes and child receipts were independently audited, and all
five audited wheels (plus first-attempt wheels) are retained outside temporary
work under `reports/evidence/issue115-rollout-verified-20261125/`; `audit.json`
records identities and outcomes. This was a probe repair, not a package or gate
exception.

Runtime source hashes are `59595123098fbf31ff1fe31112a54f9d9fc29c1a617613a53d8d88a39add99ba`
for `__init__.py` and `da4883e894a84a30224719b901323a85744426f4bfe4302bd59c08a33611cfd6`
for `cli.py`, distinct from the earlier measured prototype. **Final-source isolated
timing/RSS has not started** and remains required before a ship/completion claim.
The maintainer requested handoff after this installed-artifact step. Next work is
the predeclared final-release performance protocol, final review and accurate
release/public coverage claims; do not reuse or extend the closed investment
window. No commit, push, PR or issue-state change was requested or performed.

##### Final-source readiness after review — 2026-11-25

The maintainer resumed work after the installed checkpoint. Two-axis review found
no documented-standard violations and one runtime compatibility defect: an
instance-level default-lexer callback could be bypassed by native formatting.
Admission now rejects instance shadows of `get_tokens`, `_get_tokens_owned` and
`is_keyword`, and verifies the class identities of all three. Six regression
witnesses cover class/instance changes, customized output, explicit owned routing
and absence of native calls. Follow-up review confirms the finding is resolved.
The `__init__.py` source hash is now
`3904b160c39d5d98889767d1d94cfcc785ba8ace12db8620f6810d3ea0a629b6`;
the CLI and Rust sources are unchanged from the installed checkpoint.

Fresh `.venv/bin/python scripts/dev.py check` exits **0**, including **1,450 Python
tests**, **17 Rust tests**, all lint/fmt/clippy/keyword checks and strict frozen
native split **12/12**. The corrected-source Linux x86-64 / CPython 3.10–3.14
matrix at `reports/evidence/issue115-rollout-installed-v3-20261125/` passes
**652 selected cases: 649 passed, 2 xfailed, 1 xpassed per version**. Its adapted
subset retains 537/2/1. All five versions pass strict split 12/12, no-upstream and
coexistence checks, ten installed public/CLI activation receipts, and five actual
native hook receipts. Source/raw hashes and wheel contents were independently
audited; all five wheels are retained under
`reports/evidence/issue115-final-release-20261125/artifacts/`, with
`installed-audit.json` recording their identities. Earlier matrices remain intact.

**Final-source performance protocol prepared; no timing started.** The separate
`reports/evidence/issue115-final-release-20261125/` protocol retains one readiness
pilot, at most two opposite-order launches including invalid/aborted attempts,
zero replacements, every frozen family and all original numerical/host/provenance
gates, plus fresh five-exec/backend/probe native-inclusive RSS. It reuses the
unchanged timing/RSS workers and frozen orchestration with new in-memory evidence,
service, state and slice destinations. The original investment window remains
closed. Offline review required an independent protocol hash pin; the initial
pre-capture preparation and three revised helper snapshots are retained, and all
**12 offline safety checks** pass. Follow-up review found no remaining actionable
runner issue. The wizard also passes `bash -n` and an unprivileged frozen-source /
original-CPU-set check. No privileged capture was launched by the agent.

An explicit `maturin develop --locked --release` rebuild produced the earlier
`3e6fe9fb...` native hash, differing from the audited CPython 3.13 wheel. Preparation
rejected it before any pilot/preflight or capture; no binary equivalence is assumed.
The exact audited wheel member was then activated in the editable checkout, with
the independent rebuild and both identities retained. Active native SHA-256 is
`172ed396d56d63c0847ea2d77bed3b86597c9919e7d5513cf97c66a339b96cf8`.
Fresh checks on these bytes pass **39/39** frozen formatting comparisons (five
native primary cases), **95 focused release tests**, and strict split **12/12**.
The direct scratch-script import-path setup errors and artifact mismatch are
recorded in `artifact-activation.json`; none started a timing attempt.

The sealed protocol SHA-256 is
`176670f0061812ddc05543d6853a06431cba102367821c99bff762404870c743`.
The maintainer-run next step, from the repository root, is:

```bash
bash reports/evidence/issue115-final-release-20261125/run.sh
```

The wizard checks frozen identities, requests confirmation, runs workers as the
normal UID on CPU 2 with its SMT sibling reserved, and restores original CPU sets
through both `finally` and `ExecStopPost`. Retain partial failures without rerunning.
Independent raw timing/RSS/cleanup analysis and accurate final release claims remain
required before shipment. No commit, push, PR, publication or issue-state update
was requested or performed.

##### Final-source formatter outcome — 2026-11-25

**Verified final-source formatter GO for the frozen #115 boundary.** The maintainer
executed the sealed release-verification protocol once: one passing pilot, exactly
two complete opposite-order acceptance captures, no replacements, and fresh
five-exec/backend/probe RSS. Independent replay of the unchanged protocol-v4 reader
matches the saved decision exactly. Separate raw-sample recomputation confirms all
case medians/ratios, routes, source/dependency snapshots, release artifact identity,
GC observations and worker-quality requirements. Both declared primary families
pass the unchanged 20% gain gate in both runs; every selected individual regression
is below 10%.

| Complete public-call family, final dispatch / forced-owned | Forward | Reverse |
| --- | ---: | ---: |
| Short | 0.082809 | 0.081202 |
| Nested | 1.003905 | 0.997785 |
| Procedural | 0.989807 | 0.990580 |
| Unicode/comments | 0.987112 | 1.001825 |
| Multi-statement (primary, all five members) | 0.165045 | 0.165624 |
| Wide statement (primary, all three members) | 0.046953 | 0.047530 |

All **13 cases** remain included, with **five native / eight owned-routed** in
each capture. The worst individual final-dispatch/owned ratio is **1.007991**;
all **26 owned-control ratios** fall within **0.986772–1.019530**. Across
**78 acceptance workers / 546 values**, minimum batch duration is **0.498163 s**
and minimum worker-median CPU/wall is **0.998691**. These are complete public-call
comparisons against the same source with native formatting forced off, not
speedups over upstream sqlparse or general-formatting claims.

| Frozen native-inclusive RSS probe | Owned median peak KiB | Final dispatch median peak KiB | Ratio |
| --- | ---: | ---: | ---: |
| 1,200 long-name statements | 106,268 | 85,900 | 0.808334 |
| 600 long-name columns | 124,100 | 67,176 | 0.541305 |

All **20 fresh RSS workers** raise their high-water marks beyond input construction
and match exact reference output hashes; raw launch/stdout/stderr records match
the aggregated reports. Both meaningful-RSS comparisons pass the unchanged 1.20
bound. Installed/source audit identities match the already verified Linux x86-64 /
CPython 3.10–3.14 matrix (649 passed, 2 xfailed, 1 xpassed per version), including
the lexer-callback review fix and actual public/CLI/hook native activation.

The capture took **963.398 seconds** through first restoration, below the frozen
two-hour cap. All **1,458 observer records** are free of observer errors or
unexpected populated groups. Both independent cleanup receipts and fresh
`systemctl show` checks confirm the original empty `AllowedCPUs` / `0-15`
`EffectiveCPUs` for `user.slice`, `system.slice` and `init.scope`. The service is
inactive/dead with `Result=success`, `ExecMainStatus=0`.

Retain the observed host context without inventing new gates or causal claims:
CPU-10 busy fractions across whole-worker bracketing intervals range **0–0.4233%**;
worker frequency endpoints range **2,299,993–4,161,080 kHz**. The observer's core
throttle counter increases by **64,437**. These endpoint/counter observations do
not measure effective frequency or prove a thermal/isolation cause; all original
stability and CPU/wall gates pass.

**Measured identity:** dirty working source over
`5442caea2bc5b040a9190a8f1167b837c87b0205`, runtime `__init__.py` SHA-256
`3904b160c39d5d98889767d1d94cfcc785ba8ace12db8620f6810d3ea0a629b6`, and audited
release-wheel native SHA-256
`172ed396d56d63c0847ea2d77bed3b86597c9919e7d5513cf97c66a339b96cf8`. The
protocol retains its previously declared hash. Raw captures, original/pre-seal
preparation, source/native snapshots, notices, all five wheels, cleanup receipts,
independent replay and sealed analysis remain under ignored
`reports/evidence/issue115-final-release-20261125/`. Offline verification performs
no timing and does not reopen either closed window:

```bash
PYTHONPATH=. .venv/bin/python reports/evidence/issue115-final-release-20261125/analyze.py --verify
```

The first offline analyzer pass needed space-separated systemd CPU-mask parsing;
the next needed a 1e-12-relative floating-point comparison for CPU/wall values
recomputed from seconds rather than the original integer-nanosecond ratio. Both
were analysis-only repairs; raw captures, protocol, gates and replay are unchanged.
The analyzer and retained inventory are sealed by `analysis.json`.

**Disposition:** the narrow implementation, local development, installed-artifact
and final performance/RSS gates now pass. Public documentation describes only the
frozen flat-SELECT/reindent-uppercase bundle and owned compatibility routes.
Full formatting combinations, SQL/Python/PHP serialization, native segmentation /
all grouping and #97 completion remain outstanding. #112 remains historical and
inconclusive; #115's literal dependency wording still needs a maintainer tracker
annotation linking the separately authorized GO and this final result. Evidence
publication, commit, push, PR, release and issue-state changes require separate
requests; none was performed. These changes are verified and unreleased.

##### Issue #115 evidence publication — 2026-11-25

At the maintainer's explicit PR/publication request, all **1,582 original files /
367,621,372 uncompressed bytes** from the eight `issue115-*` evidence directories
were retained in a private, commit-pinned archive. The original locator and pin
remain in the maintainer index. The
[published bundle (restricted)](evidence-access.md#issue-115)
includes every diagnostic/acceptance attempt, failed installed matrix, revised
preflight, raw timing/RSS children, source/native snapshot, retained wheel, notice
and restoration receipt. Python bytecode caches alone are excluded. Original
pending-publication wording stays unchanged as historical evidence.

Observer logs larger than 50 MiB use deterministic gzip encoding to satisfy
GitHub's per-file limit; original and stored checksums/paths are inventoried, and
the restoration helper verifies or reconstructs the exact original bytes. No
captured content is filtered or rewritten. The final stored bundle adds reviewed
pre-publication source, attribution and publication/scan records: **1,613 files /
92,617,613 bytes**. Its manifest SHA-256 is
`1ff5e26d8f4bbb944eea69f1068f360e653d5d04ea02e0f7bbc07bd09b4be9ca`.

The repository-wide manifest SHA-256 is
`b98c85cbbce2aa6ab0daf68c3b32aa4d89093e99dc326a2405508738087a2a12`.
Fresh remote retrieval and offline verification check all **3,673 inventoried
files**, including earlier bundles; decoded original-byte verification also
passes. The complete compressed repository inventory totals **137,697,535 bytes**
excluding its own manifest. Directory/embedded-archive and staged Gitleaks 8.30.1
scans pass with narrow exceptions for six independently verified source/test
digests; five positive/negative controls preserve the remaining scanner rules.
Original upstream SQL trailing whitespace is retained with file-specific
attributes. No frozen corpus or historical capture was changed.

The source-side `issue-115` entry in
[`benchmarks/evidence-index.json` (restricted)](evidence-access.md#historical-source-reports) pins that
archive commit and manifest. Source implementation commit
`bffb1ecbc47838f06be87de669e4cdb66e17cc60` records the reviewed rollout; it is a
later commit identity, not a replacement for the capture's dirty-source snapshots
and runtime/native hashes. Runtime code is unchanged after measurement. See the
[retrieval workflow](../benchmarks/README.md#raw-evidence-storage).

This publication changes retention and source references, not acceptance outcomes.
The narrow final-source GO stands; #112 remains historically inconclusive, and
the maintainer tracker annotation reconciling #115's literal prerequisite is still
separate. Source PR preparation does not release the package or finish #97.

### Issue #130 kernel control-drift diagnosis tooling — 2026-12-01

Implemented the bounded diagnostic harness in
[`benchmarks/m3_control_drift.py`](../benchmarks/m3_control_drift.py). It freezes
the two issue-approved workloads and 16-worker allocation, requires the owned
route with kernel dispatch disabled, checks the release build/reference/source
identities, retains fresh worker output, and replays control-pair analysis
offline. Instrumented workers record GC pause durations and batch-bracketed perf
counters, including enabled/running time for multiplex scaling, alongside per-batch
sibling/frequency/throttle observations. The
diagnostic is capped at 30 minutes and individual workers at 120 seconds.

The first direct-shell attempt stopped before timing because the shell was not
pinned to CPU 2; a separate CPU-2 preflight found `perf_event_open` denied to the
normal shell. The `supervise` mode then added a sudo-prompting systemd lifecycle:
it reserves CPUs 2 and 10, applies `CAP_PERFMON` only to the normal-user worker
service, and restores CPU masks through both `finally` and `ExecStopPost` paths.
The first supervised run stopped before workers because the system service omitted
the user's tool `PATH`; restoration was verified. The next capture exposed an
allocation defect (protocol v1 launched 8 rather than 16 workers) and is preserved
but excluded from the outcome at
`reports/evidence/issue-130-control-drift-supervised-20261202-retry2/`.

#### Issue #130 supervised outcome — 2026-12-02

Protocol v2 completed the approved 16 workers in **145.743 seconds** under the
restored CPU-2/10 reservation. Both `finally` and `ExecStopPost` receipts verify
the original CPU masks. The release extension SHA-256 is
`3e6fe9fb485ab62fac245172ee633287c3b25afdfa3c58b59540f23566b7a6a3`, with
`sqlparse==0.6.1`; all workers used the owned grouping route, native resumable
scanner, enabled GC, and seven timed batches. Offline replay exactly matches the
retained analysis.

**Outcome: cause-narrowed.** The uninstrumented `nested_12` control pair exceeded
the unchanged reciprocal-1.10 bounds in both rounds (**1.115930**, **1.143904**);
`real_casewhen_procedure_4` controls passed (**1.024295**, **1.056732**). All four
instrumented pairs passed (maximum **1.040927**). Baseline CPU/wall stayed above
**0.9970**, and sibling activity remained below **1.79%**. Across 28 baseline
`nested_12` batches, bracketing frequency readings and per-call time were strongly
inversely associated (**Pearson r = −0.952**), making frequency variation the
leading narrowed contributor. This is not causal proof: frequency observations
are batch endpoints, not effective-frequency traces. GC pauses were measured only
in the instrumented phase, so a GC contribution to baseline drift is not ruled
out. The conditional mixed-stack sample was Python-interpreter dominated and did
not isolate a cause.

Raw captures, stack sample, source snapshots, and both cleanup receipts are under
`reports/evidence/issue-130-control-drift-supervised-20261202-retry3/`; compact
observations are in [`BENCHMARKS.md`](../BENCHMARKS.md#issue-130-control-drift-diagnostic--2026-12-02).
The maintainer subsequently accepted the residual control variance and authorized
a **kernel investment GO with variance accepted**. This deliberately waives the
kernel control-stability requirement under #114; the measured control gate remains
failed in the two `nested_12` baseline rounds, and #112 remains historically
inconclusive. The waiver is recorded in [ADR 0005](adr/0005-issue-114-control-variance-waiver.md).
It does not authorize production dispatch or release: #114's remaining
compatibility, route, performance, memory, installed-artifact and full-gate
requirements still apply, and the kernel remains disabled until those checks pass.
No host tuning was done, and the evidence does not establish CPU-frequency
variation as a causally proven source of the drift.

### Issue #114 final grouping outcome — 2026-12-03

The first-build checkpoint below was superseded as the final rollout candidate by
the [approved corrected-guard window](#approved-corrected-guard-final-source-window--2026-12-03).
Its results and source identities remain historical. The
[corrected final outcome](#corrected-guard-final-outcome--2026-12-03) is authoritative
for the enabled implementation.

**Disposition: guarded automatic 14-pass grouping accepted with control variance
accepted under ADR 0005; verified and unreleased.** The existing corrected Rust
kernel is unchanged. The production change adds a pre-mutation pristine-interface
guard and enables its cluster in the complete grouping pipeline. The three-day
implementation cap was respected (session estimate); no investigation extension
or extra timing capture was used.

**Verified boundary.** In reference order, the cluster executes `group_period`,
`group_arrays`, `group_identifier`, `group_order`, `group_typecasts`, `group_tzcasts`,
`group_typed_literal`, `group_operator`, `group_comparison`, `group_as`,
`group_aliased`, `group_assignment`, `align_comments` and `group_identifier_list`.
One native arena snapshot drives computation; existing Python `group_tokens`
constructs/mutates public objects. The first ten passes and final `group_values`
remain Python. Public per-pass functions remain owned. The same grouping pipeline
can be used by owned grouped-formatting paths; this does not expand the separate
native formatter's accepted grammar/options.

Retain exact Python-owned recursive classes/shape, token types/values, leaf and
extended-group identities, mutable child-list behavior, parent links, navigation,
cached normalization, malformed assignment slices and subsequent mutations.
Unsupported exact classes/subclasses, aliases/shared child storage, nonplain
values/flags/types and nondefault limits return to owned execution before native
mutation. Limits must be the default exact integers, not equal-valued floats.
Changed pass/helper functions, class behavior/markers or token-type behavior keep
the cluster owned. Python's `copyreg.__slotnames__` cache is nonbehavioral metadata
and does not disable it. Canonical custom keywords, including hierarchical ordering
types, can use the verified kernel; lazy scanning/customization and its one-token
lookahead are unchanged. Unexpected native errors propagate.

**Correctness/artifacts.** Final `.venv/bin/python scripts/dev.py check` exits 0:
**1,508 Python tests**, **17 Rust tests**, Ruff/rustfmt/Clippy, current generated
keywords and strict frozen split **12/12 native**, with zero token/split/routing
gaps. The final installed driver, without candidate-enabling plugins, builds/audits
Linux x86-64 CPython 3.10–3.14 wheels and passes **916 tests, 2 xfailed, 1 xpassed**
per version (919 selected). All 540 adapted cases retain **537/2/1** accounting;
independent regression assertions remain in the selected successor tests.
No-upstream and coexistence probes verify installed bytes and actual automatic
cluster calls separately for public `parse`, `parsestream` and canonical custom
keywords. Route diagnostics describe token delivery; the binding receipts supply
observed grouping counts, rather than infer native grouping from correct output.

Candidate matrix/source checkpoints, including failed guard preparations, remain
under ignored `reports/evidence/issue114-candidate-matrix*-20261203/`. Final default
artifacts and ten explicit activation receipts are in
`reports/evidence/issue114-activated-matrix-20261203/`; wheels/environments are in
`/path/to/work/issue114-activated-artifacts-20261203/`. Byte comparison against all
five measured-candidate wheels proves identical native bytes and exactly one
package-content change: `_NATIVE_GROUP_CLUSTER_ENABLED = False` to `True`.
No computation, guard or eligibility change followed measurement.

**Final-source performance/RSS.** The frozen allocation consumed one pilot (nine
workers), two opposite-order captures (78 workers), and 20 fresh RSS processes in
**963.499 seconds**, under the two-hour cap. Every frozen case remains included.
Complete-call candidate/owned family ratios are **0.767086 / 0.733932** for
multi-statement and **0.529256 / 0.564326** for wide-statement. Every selected case
is below 1.10; minimum worker-median CPU/wall is **0.995985**, minimum measured batch
**0.503385 s**. Enabled GC, seven batches, raw normalization, exact recursive
reference signatures, native calls and audited-wheel/source provenance verify.
Meaningful native-inclusive peak-RSS ratios are **1.000275 / 1.004801**; every
child raises its warmed high-water mark and both large probes match reference trees.

The unchanged strict decision remains **inconclusive**, not passed: forward owned
controls drift to **1.128450** (`real_unicode_and_comments`) and **0.884662**
(`real_huge_select`); the pilot wide-900 control is **0.874364**. Reverse controls
are stable. ADR 0005 accepts this control-stability variance only; all other gates
pass. No CPU reservation, host tuning or new causal inference is claimed.
An exclusive-create ledger mistake stopped the first launcher preparation before
any child started; its original script/allocation are retained. The append-only
executor consumed that same untouched allocation once, with no replaced worker or
acceptance capture.

Measured source is the dirty checkout over `4cbb4ecb23c35c3fd4fb6d7f8058729be2ad43d7`,
grouping SHA-256 `04d17c4af9fcb1119db0d96307fb97c4448f195b0dc3bf98b93398f34d3073a2`;
activated grouping is `c01eeb91a014bbc99b64de29da26e5f75eaeb9710e3a84a675a0639c0bec1e4b`.
The audited CPython 3.13 native SHA-256 is
`172ed396d56d63c0847ea2d77bed3b86597c9919e7d5513cf97c66a339b96cf8` in both wheels.
Timing/RSS raw children, snapshots, immutable allocation and offline analysis are
in `reports/evidence/issue114-final-evaluation-20261203/`. Offline replay launches
no measurements:

```bash
PYTHONPATH="$PWD" FAST_SQLPARSE_BUILD_PROFILE=release /path/to/work/issue114-candidate-artifacts-final-20261203/coexistence-313/bin/python reports/evidence/issue114-final-evaluation-20261203/analyze.py --verify
PYTHONPATH="$PWD" .venv/bin/python reports/evidence/issue114-activated-matrix-20261203/verify_activation.py --verify
```

An older candidate test leaked its forced-disabled cluster setting into later
rollout tests; the final full gate passes after restoring that test's original
switches. This test-only repair changes no measured or installed runtime bytes.
Historical/frozen evidence and #112 remain unchanged. Native token-preserving
segmentation, the other **11 grouping passes**, supported **public direct-pass
native dispatch**, broader formatting and complete #97 acceptance remain incomplete.
Evidence publication and package release are separate; no tracker edit, commit,
push or PR publication was performed.

#### Approved corrected-guard final-source window — 2026-12-03

Final review found two dynamically consulted token-type members missing from the
pristine guard: `T.Operator.Comparison` and `T.String.Single`. The user explicitly
approved a new corrected-build final-source evaluation in this session. This
supersedes the first #114 build as the final rollout candidate, not its observed
outcome: retain all first-build timings/RSS, matrices, failures and activation-byte
verification as source-bound evidence. #112 remains historically inconclusive,
and no tracker amendment or state edit is needed or authorized.

Add only those two guards and their reassignment witnesses; keep default cluster
dispatch disabled while verifying. Stay within the original three-engineer-day
cap. Use the same audited Linux x86-64 / CPython 3.10–3.14 matrix, frozen workloads,
protocol-v4 provenance/route/reference checks, numerical/GC/duration/CPU-wall/RSS
gates and ADR 0005 control-stability exception. The new allocation is **one pilot,
two opposite-order timing captures and one five-process/backend/case RSS
collection**, capped at **two hours**, with aborted/invalid attempts counted and
**no replacements**. Fresh evidence belongs under
`reports/evidence/issue114-guard2-*`; no #112 allocation is reopened or extended.
Activate only after the corrected build passes the remaining gates, then verify
bit-only activation and final default-enabled artifacts. A further material change
requires another separately approved bounded protocol rather than favorable repeats.

#### Corrected-guard final outcome — 2026-12-03

**Final disposition: automatically enabled, verified and unreleased, with control
variance accepted under ADR 0005.** The two additional member guards and regression
witnesses close the review finding without changing native computation or public
objects. All dynamically consulted token-type members in passes 10–23 were checked
before timing; no further guard omissions were found. Corrected candidate and final
default-enabled installed matrices both pass on Linux x86-64 CPython 3.10–3.14:
**918 passed, 2 xfailed, 1 xpassed** per version (921 selected), with unchanged
540-case reference accounting, independent behavioral assertions, strict native
split 12/12, no-upstream/coexistence isolation and actual native-call receipts.

The final unmodified development command `.venv/bin/python scripts/dev.py check`
exits 0: **1,510 Python tests**, **17 Rust tests**, Ruff/rustfmt/Clippy, keyword check
and strict native split **12/12**. Candidate preparation used the explicit pytest
plugin; final artifact and development checks did not. The candidate-only probe
launcher initially omitted the scripts import directory; its failed matrix remains
retained, and the corrected launcher passed before any new timing started.
Final focused rebuilt-native verification also passes **192 tests**:

```bash
.venv/bin/python scripts/dev.py native-test tests/test_m3_grouping_kernel.py tests/test_m3_grouping_predicate_matrix.py tests/test_native_group_rollout.py tests/test_installed_parsing_probe.py -q
```

The approved allocation consumed exactly one pilot, two complete opposite-order
captures and 20 fresh RSS children in **969.188 seconds**. All 13 frozen cases and
all unchanged gates were retained. Multi-statement ratios are
**0.753525 / 0.665856** and wide-statement **0.530896 / 0.565061**. The worst
selected case is **1.081466**, within 1.10. Minimum worker-median CPU/wall is
**0.994929**, minimum batch **0.492613 seconds**; GC, exact signatures, native
calls and provenance verify. Meaningful native-inclusive RSS ratios are
**1.001423 / 1.004518**, with all 20 children raising their warmed peaks; separate
complete-call checks match both memory probes' reference trees/routes.

The strict decision stays **inconclusive**: reverse controls drift to **0.780333**
(nested-12), **0.660688** (nested-40), **1.126202** (procedural function), **0.612015**
(multi-20) and **0.900324** (multi-100). Pilot/forward controls are stable. These
observed ratios are accepted under ADR 0005, not described as a passed control
gate. No aborted/invalid timing or RSS attempt was replaced, and #112 is unchanged.

Fresh source snapshots identify measured grouping SHA-256
`47e70e95d0828758b1f93b06efc6c98e1ad78c9ebe30a806bc6044a60db7b1bd` and activated
grouping `038f735653c82f97b30106b27bbadaf19c19c853048cb83219f2c3f0595402c5`, over
the same dirty source revision as the first build. The measured CPython-3.13 wheel
SHA-256 is `cabc7e61328636d4aec0eec9366a0c2a01901763b5b6c36d889e04343cb8d87e`;
the native SHA-256 remains
`172ed396d56d63c0847ea2d77bed3b86597c9919e7d5513cf97c66a339b96cf8`.
All five final wheels have identical native bytes to their measured-candidate
wheels and exactly the enable-bit-only package-content change. Ten explicit final
receipts verify default-enabled `parse`, `parsestream` and custom-keyword grouping
against audited installed bytes, with no candidate override.

Final artifacts are under `/path/to/work/issue114-guard2-activated-artifacts-20261203/`;
raw evidence stays under ignored `reports/evidence/issue114-guard2-*`. Offline replay:

```bash
PYTHONPATH="$PWD" FAST_SQLPARSE_BUILD_PROFILE=release /path/to/work/issue114-guard2-candidate-artifacts-v2-20261203/coexistence-313/bin/python reports/evidence/issue114-guard2-evaluation-20261203/analyze.py --verify
PYTHONPATH="$PWD" .venv/bin/python reports/evidence/issue114-guard2-activated-matrix-20261203/verify_activation.py --verify
```

The verified processing boundary and remaining gaps are unchanged: native
token-preserving segmentation, **11 remaining grouping passes**, **supported public
direct-pass native dispatch**, broader formatting and complete #97 acceptance are
incomplete. Earlier #114 captures are retained, not reused for this corrected
build. Evidence publication, release and tracker changes remain separate.

#### Mutable-marker guard repair — 2026-12-04

Subsequent review confirmed one P2 defect: the pristine-class snapshot retained
`TypedLiteral.M_OPEN` by reference, so clearing that list left the guard true.
Automatic native parsing still created a `TypedLiteral` for
`SELECT TIMESTAMP '2020-01-01';`, whereas the equally customized reference and
forced-owned path left those tokens ungrouped. The two review axes identified
the same defect; the separate probe-cleanup concern was withdrawn.

The user requested the repair. List-valued class markers now retain an independent
tuple of their original entries, checked by length and element identity in
addition to the existing class-attribute identity check. Default entries are
immutable tuples; no custom equality callback or deepcopy is needed. In-place
clear, deletion, append, replacement and reordering all select owned execution
before native mutation. Restoring the original entries in the original list
restores eligibility. Nonbehavioral `__slotnames__` metadata remains excluded.

`tests/test_native_group_rollout.py` adds ten public-operation cases across
`parse` and `parsestream`, asserting no native cluster calls while customized,
exact reference tree shape, parent links and restored actual native calls.
Focused rebuilt-native verification passes **202 tests** on Linux x86-64 / CPython
3.13 with the dev-profile extension loaded from this checkout:

```bash
.venv/bin/python scripts/dev.py native-test tests/test_m3_grouping_kernel.py tests/test_m3_grouping_predicate_matrix.py tests/test_native_group_rollout.py tests/test_installed_parsing_probe.py -q
```

Repaired grouping SHA-256:
`192e8405933972ae0690b52d18fadad41233fabb9b04619990a64c1379bf4f6d`.
The live owned-source adoption manifest records this hash; all historical source
snapshots, reports, wheels and failed preparations retain their original bytes.

The full `.venv/bin/python scripts/dev.py check` exits **0**: **1,520 Python tests**,
**17 Rust tests**, Ruff, rustfmt, Clippy, current generated keywords and strict frozen
split acceptance **12/12 native**, with zero token/split/routing gaps. An initial
check stopped on one new test decorator's line length, repaired by wrapping it.
The next check hit the caller's 120-second timeout during pytest; the unchanged
command completed with a 600-second caller timeout (pytest: **358.77 seconds**).
These are local correctness checks, not fresh performance acceptance. The original
fresh-process reproduction now reports `guard_still_pristine: False`,
`equal: True` and `forced_owned_equal: True`. `git diff --check HEAD` passes.

**Acceptance boundary:** this is a material eligibility repair after measurement.
The prior corrected-build allocation is consumed. Its numerical/RSS results and
five-interpreter installed receipts do not qualify this source. Fresh final-source
installed-artifact and timing/RSS acceptance remains pending a separately approved,
predeclared bounded protocol. No fresh timing/RSS window is authorized by the
repair request. #112 remains historically inconclusive, and ADR 0005 still waives
only control stability, not the other gates. The slice remains uncommitted and
unreleased; complete #114/#97 acceptance is not claimed.

#### Approved mutable-marker final-source window — 2026-12-05

The user approved a fresh bounded final-source window after the mutable-marker
repair, then directed continuation. Baseline `85fa6df` already contains the repair.
This supersedes the prior corrected build only as the final acceptance candidate;
its observed results, snapshots, failed preparations and artifacts remain historical
and unchanged. The prior allocation is consumed. #112 remains inconclusive and
the existing #114 tracker prerequisite/ADR 0005 waiver needs no new amendment.
No tracker edits, commits, pushes or publication are authorized by this window.

Freeze the repaired candidate with default cluster dispatch disabled. Make no
computation or eligibility changes during collection. Build/audit Linux x86-64
CPython 3.10–3.14 wheels and run the existing installed parsing driver with explicit
candidate activation, including all ten mutable-marker regressions, unchanged
540-case reference accounting, direct/extension checks, strict native split,
no-upstream and coexistence/installed-byte checks.

The measurement allocation is exactly **one pilot, at most two opposite-order
timing captures and one five-process/backend/case RSS collection** (20 fresh RSS
children for the two frozen probes), capped at **7,200 seconds** from first launch.
Aborted/invalid attempts count, with **no replacements**. Use the existing audited
CPython-3.13 release wheel/environment, CPU-2 affinity, protocol v4, all 13 frozen
cases, seven enabled-GC batches, raw normalization, exact recursive reference
signatures, actual routes, dependency/source snapshots and byte provenance. No
concurrent acceptance run or build/test work during measurements; no host tuning.
Retain the >=20% two-family gain, <=10% per-case regression, >=0.95 median CPU/wall,
>=0.25-second batches and <=20% meaningful native-inclusive isolated peak-RSS
growth. ADR 0005 waives control stability only; retain the strict decision and all
observed control ratios. Stop rather than replace a failed/invalid capture.

Fresh evidence uses `reports/evidence/issue114-marker-guard-*-20261205/`;
new wheels/environments use `/path/to/work/issue114-marker-guard-*-20261205/`.
Record immutable allocation/script/matrix/wheel/source identities before launch.
After acceptance only, activate with the enable-bit-only runtime change, build and
verify the final five-version matrix plus explicit default-activation receipts and
native-byte equality, rerun the full development gate, and update public claims.
A further material source change requires fresh approval; this is not permission
for favorable repeats or complete #97 acceptance.

#### Mutable-marker final outcome — 2026-12-05

**Disposition: the repaired 14-pass cluster is automatically enabled, verified and
unreleased, with control variance accepted under ADR 0005.** The separately approved
allocation supersedes the previous build as the final acceptance source without
altering its historical results. No kernel computation, eligibility predicate,
reference workload or gate changed during collection. The only post-measurement
runtime edit was the default enable bit; the owned-source attribution manifest was
updated to describe the accepted repair and final grouping hash.

**Installed compatibility and activation.** Candidate and final matrices both pass
Linux x86-64 CPython **3.10–3.14**, **928 passed, 2 xfailed, 1 xpassed per version**
(931 selected). All 540 adapted cases retain **537/2/1** accounting and independent
marked-behavior assertions; the ten in-place marker regressions, direct/extension,
predicate/generated and mutation/navigation checks pass against the audited wheels.
Strict split acceptance is **12/12 native** on every version. No-upstream and
coexistence probes pass. Final tests use no candidate-enabling plugin. Ten explicit
installed receipts verify default-native `parse`, `parsestream` and canonical custom
keyword calls with matching Python/native bytes. All five final wheels have native
bytes identical to the measured candidate wheels; their sole runtime-content change
is `_NATIVE_GROUP_CLUSTER_ENABLED = False` to `True`.

**Final local gate.** `.venv/bin/python scripts/dev.py check` exits **0**:
**1,520 Python tests** (304.02 seconds), **17 Rust tests**, Ruff, rustfmt, Clippy,
current generated keyword tables and strict frozen split **12/12 native**, zero
token/split/routing gaps. The checkout's dev-profile extension origin is verified
by the helper. Final artifact verification follows this gate without runtime edits.

**Complete-call timing and meaningful RSS.** One nine-worker pilot, two opposite-order
39-worker captures and 20 fresh RSS children completed in **943.758 seconds**, within
the 7,200-second allocation. No invalid or aborted measurement was replaced. All
13 frozen cases, seven GC-enabled batches, raw normalization, exact recursive
reference signatures, actual routes and protocol-v4 dependency/wheel provenance
verify. Candidate/owned multi-statement ratios are **0.733196 / 0.754182** and
wide-statement **0.558015 / 0.554412**. Worst selected case is **0.879806**, below
1.10. Minimum worker-median CPU/wall is **0.998640**; minimum batch is **0.382686 s**.
Meaningful native-inclusive peak-RSS ratios are **1.000138 / 1.005704**. All
20 children raise their warmed peaks; both probes match reference trees and routes.

The unchanged strict verdict remains **inconclusive**, not passed: forward
`real_casewhen_procedure_4` control ratio **0.902209** and reverse `real_huge_select`
**1.133197** exceed the reciprocal-1.10 bounds. Pilot controls are stable. ADR 0005
accepts these control-stability failures only; every other applicable gate passes.
No host tuning or stronger causal claim is made. #112 stays historically inconclusive.

**Source identities and retention.** Source baseline is
`85fa6df0703c152302a257f0902eebc0afccba5d` plus the disabled-candidate bit during
measurement. Measured grouping SHA-256:
`b8094a83b8d6f59aa1316c0b596c85f718ac1723d5a134c47f99c13249b62705`;
final grouping:
`192e8405933972ae0690b52d18fadad41233fabb9b04619990a64c1379bf4f6d`.
Measured CPython-3.13 wheel SHA-256:
`84199f230ec170c1871f154b033f03709480c4bc363e5e1d367fe6cf52e9346a`;
final wheel:
`ba3296cf72603ba8afa85402cf0e3015b877655b355bd7442de27b9760b65dfd`.
Its native SHA-256 is unchanged:
`172ed396d56d63c0847ea2d77bed3b86597c9919e7d5513cf97c66a339b96cf8`.

Fresh local evidence:

- Candidate: `reports/evidence/issue114-marker-guard-candidate-matrix-20261205/`.
- Immutable allocation, runner, all raw timing children, source/dependency snapshots,
  RSS and offline analysis:
  `reports/evidence/issue114-marker-guard-evaluation-20261205/`.
- Final matrix, byte verification and activation receipts:
  `reports/evidence/issue114-marker-guard-activated-matrix-v2-20261205/`.
- Wheels/environments:
  `/path/to/work/issue114-marker-guard-candidate-artifacts-20261205/` and
  `/path/to/work/issue114-marker-guard-activated-artifacts-v2-20261205/`.

The first final-artifact preparation failed during CPython-3.11 packaging because
concurrent Maturin `develop` and matrix builds shared `target/maturin/lib_native.so`.
Its incomplete matrix/logs and first wheel remain under
`reports/evidence/issue114-marker-guard-activated-matrix-20261205/` and the matching
`/path/to/work/issue114-marker-guard-activated-artifacts-20261205/` directory.
After the full gate completed, the unchanged source passed the sequential fresh
v2 matrix. This is a retained build preparation failure, not a replacement timing
or RSS attempt. Future matrix and development builds must run sequentially.

Exact collection commands (already consumed, not instructions to repeat timing):

```bash
.venv/bin/python -m benchmarks.m3_installed_acceptance --output-dir reports/evidence/issue114-marker-guard-candidate-matrix-20261205 --work-dir /path/to/work/issue114-marker-guard-candidate-artifacts-20261205 --kernel-candidate
PYTHONPATH="$PWD" FAST_SQLPARSE_BUILD_PROFILE=release taskset -c 2 /path/to/work/issue114-marker-guard-candidate-artifacts-20261205/coexistence-313/bin/python reports/evidence/issue114-marker-guard-evaluation-20261205/run.py
.venv/bin/python scripts/dev.py check
.venv/bin/python -m benchmarks.m3_installed_acceptance --output-dir reports/evidence/issue114-marker-guard-activated-matrix-v2-20261205 --work-dir /path/to/work/issue114-marker-guard-activated-artifacts-v2-20261205
```

Offline replay, launching no timing/RSS workers:

```bash
PYTHONPATH="$PWD" FAST_SQLPARSE_BUILD_PROFILE=release /path/to/work/issue114-marker-guard-candidate-artifacts-20261205/coexistence-313/bin/python reports/evidence/issue114-marker-guard-evaluation-20261205/analyze.py --verify
PYTHONPATH="$PWD" .venv/bin/python reports/evidence/issue114-marker-guard-activated-matrix-v2-20261205/verify_activation.py --verify
```

The bounded #114 implementation/evidence requirements are verified locally, within
the existing implementation scope. Evidence publication, commit/push/PR, tracker
updates/closure and package release remain separate actions requiring permission.
Native token-preserving segmentation, **11 remaining grouping passes**, supported
**public direct-pass native dispatch**, broader formatting and full #97 acceptance
remain incomplete. This is not complete native parsing.
