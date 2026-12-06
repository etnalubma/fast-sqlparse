# sqlparse-rs audit: decisions and implementation plan

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Status: accepted on 2026-11-02 following rounds 1 and 2 and final
shared-understanding confirmation. Scoped GitHub follow-up comments published;
production implementation requires a separate instruction.

Evidence: [reuse audit](sqlparse-rs-reuse-audit.md). Historical experiments target
sqlparse 0.6.0. The separately accepted
[0.6.1 migration specification](sqlparse-0.6.1-compatibility-spec.md) continues to
govern reference migration before final acceptance.

## Accepted decisions — round 1

1. **Reuse boundary:** do not add the Rust port as a dependency, fork the whole
   engine, or transplant its lexer/splitter unchanged. Default to curated
   regression evidence and engineering ideas. Any proposed copied production
   fragment needs a specific demonstrated benefit, compatibility evidence, and
   attribution review before adoption.
2. **Regression selection:** retain cases only for distinct behavior, option,
   actual native-route coverage, or lifecycle invariants. Exact-string novelty
   alone is insufficient. Prefer original Python fixtures where applicable;
   preserve relevant BSD provenance. Assert exact canonical tokens and complete
   split outputs in both semicolon modes, with useful original and minimized
   witnesses.
3. **Roadmap integration:** strengthen existing native-completion work rather
   than start a parallel engine rewrite. Integrate comment/tail,
   procedural/GO, routing, and acceptance findings. Keep separately versioned
   reference evidence and the accepted 0.6.1 checkpoint.
4. **Review invariants:** mutable splitter state is per call; reusable lexical
   data is immutable. Verify repeated-call independence, complete token-value
   round trips, and preservation of malformed or unrecognized text within the
   supported boundary. Preserve the existing internal interfaces.
5. **Durable evidence:** retain a compact reproducible audit bundle containing
   harness/adapter sources, pinned revisions and provenance, commands, summary
   results, and representative failure witnesses. Clones, build products, and
   large generated result files stay outside the tracked tree.

The project remains MIT. Copied/adapted BSD code and tests retain applicable
notices and conditions; distributions identify BSD components accurately.

## Accepted decisions — round 2

6. Establish curated regression expectations first; comment/tail parity precedes
   procedural/GO completion. Independent procedural work may overlap after its
   expectations are established. Broader routing follows proven parity.
7. Store the compact bundle under `benchmarks/research/sqlparse-rs/`, with explicit
   commands, caller-supplied checkout paths and revision validation. Keep audit
   reproduction outside routine CI; promote lasting regressions into existing
   tests.
8. Each native slice requires direct-native parity and correct public routing,
   both modes, relevant tokens, lifecycle checks and affected frozen workloads.
   Final acceptance retains all 12 native workloads and existing performance
   gates under the validated 0.6.1 reference. Historical results stay versioned.
9. Map work to existing GitHub issues. Publish proposed changes only after plan
   approval; create new issues only for demonstrated uncovered scope.
10. This phase ends with evidence, decisions and an implementation-ready plan.
    Production changes require a separate instruction.

## Current-state correction after the historical audit

On 2026-11-02, [issue #13](evidence-access.md#historical-development-records)
closed through [PR #28](evidence-access.md#historical-development-records), merged
at `dd76005956fd0fe1849038730f32a8dc17aacd9e`. This is later than the audit's
`05415dd...` baseline. Do not reopen or reimplement comment handling based only
on the historical failures.

PR #28 reports 516 Python tests and frozen routing of 10 native / 2 fallback;
these are PR-reported results, not a rerun by this audit. At issue-mapping time,
the PR's check rollup included one cancelled macOS job and failed aggregate
`CI passed`, so do not describe its complete platform matrix as verified green.
Platform/build acceptance remains under #18 and final assessment under #21.

The first implementation checkpoint therefore becomes verification of retained
comment/tail witnesses against the merged implementation, with a focused fix
only if a mismatch remains. The next known unfinished splitter work is #14.

## Implementation sequence and issue mapping

1. Preserve and validate the compact evidence bundle; curate failure-driven
   regressions without duplicating existing behavioral coverage.
2. Recheck comment emission and tail/semicolon witnesses against merged PR #28;
   add only missing behavioral or routing assertions. If a defect survives,
   document a minimized reproduction before proposing a follow-up fix.
3. Complete procedural and GO transitions, retaining reference case/spacing and
   malformed-input quirks. Comment and procedural development may overlap once
   regression expectations are established.
4. Consolidate routing after relevant parity checks. Prove actual native
   execution separately from public equality.
5. Complete compatibility/performance acceptance after the 0.6.1 migration
   checkpoint. Profile optimization candidates only after correctness and
   native-routing prerequisites are satisfied.

### Work packages

| Package / existing issue | Concrete work and affected areas | Dependencies / exit evidence |
| --- | --- | --- |
| A. Evidence retention and regression selection — #16 | Retained bundle in `benchmarks/research/sqlparse-rs/`; select witnesses for `tests/` and the existing verification generator, with original/minimized inputs and provenance. Inspect coverage before adding cases. | Bundle now retained and smoke-validated. Production-test promotion remains pending. Exit: exact tokens, full ordered outputs in both modes, actual routes, no duplicate behavior-only suite. |
| B. Comment checkpoint — closed #13 / merged #28 | Revalidate historical comment/tail witnesses against the merged native scanner/splitter and wrapper. Inspect `tests/test_split.py`, delimiter tests and acceptance assertions. | A's relevant witnesses; fresh extension provenance. Exit: comment-only/hint/EOF/CRLF/strip witnesses and both frozen comment sizes match directly and route natively. No reopening #13 without a surviving defect. |
| C. Procedural/GO completion — #14 | Existing `src/lib.rs` transition state and Python routing seam; nested blocks, pending FOR/WHILE, transactions, typed closers, case/count/spacing quirks, malformed blocks and following statements. | Relevant A expectations; integrated B coverage before closure. Exit: both modes, exact relevant tokens, direct/public parity, actual native procedural batches, independent repeated-call results. |
| D. Native boundary — #15 | Remove remaining content heuristics only after evidence; retain supported representation/customization fallback. No replacement content heuristic. | B–C parity. Exit: all 12 batches native, supported empty/malformed/Unicode/NUL/quoted-marker cases, input/customization/default-restoration checks and accurate per-call backend evidence. |
| E. Verification and resource evidence — #16, #17 | Integrate lifecycle/round-trip witnesses into bounded and extended tiers; fixed seeds, minimization, stable-configuration concurrency, delimiter scaling, deep nesting and isolated memory. | Can develop alongside C; final evidence uses adopted reference and rebuilt extension. Exit: recorded counts/seeds/budgets, no unexplained mismatches or crashes, explicit native/fallback denominators. |
| F. Reference migration — #29 | Apply accepted 0.6.1 migration specification coherently to dependency, generated data, acquisition inventory, contracts and evidence metadata. | Native-completion work may continue alongside it; checkpoint must finish before final acceptance. Exit: validated 0.6.1 differentials, truthful provenance, retained historical 0.6.0 evidence. |
| G. Platform and performance — #18–#20 | Installed-wheel/platform verification; profile complete calls and native costs before optimizing. Preserve span interfaces and immutable lexical data unless a measured change justifies review. | Correctness/native routing and F before final release measurements. Exit: actual platform results; controlled release measurements on all 12 frozen cases, existing equally weighted geometric-mean target of at least 3x, memory evidence and disclosed shortfalls. |
| H. Final assessment — #21, parent #6 | Consolidate compatibility, actual routing, platform, robustness, performance and licensing/package evidence. | B–G complete under adopted reference. Exit: existing full milestone gates; no fallback counted as native success, no historical result relabeled as current acceptance. |

### Published issue updates

After final confirmation, the following scoped updates were published as issue
comments without replacing existing issue bodies:

- [#14](evidence-access.md#historical-development-records),
  [#15](evidence-access.md#historical-development-records),
  [#16](evidence-access.md#historical-development-records).
- [#17](evidence-access.md#historical-development-records),
  [#18](evidence-access.md#historical-development-records),
  [#19](evidence-access.md#historical-development-records),
  [#20](evidence-access.md#historical-development-records),
  [#21](evidence-access.md#historical-development-records).
- [#29](evidence-access.md#historical-development-records)
  and [parent #6](evidence-access.md#historical-development-records).

Published scope:

- **#14:** link the audit's procedural/GO witnesses; explicitly retain following-
  statement and repeated-call checks. Existing scope already covers the work.
- **#15:** reference the audit's direct/public distinction and complete input
  preservation witnesses. Keep the existing native-boundary gate.
- **#16:** link the compact bundle, selected witness/provenance inventory and
  lifecycle invariants; audit reproduction is an optional research command,
  while selected regressions enter the existing verification tiers.
- **#17–#21:** link relevant resource/performance caveats and distinguish old
  baseline, merged-fix reports, and newly executed acceptance evidence.
- **#29:** preserve its existing checkpoint and version-separation requirements;
  this audit does not change the migration contract.
- **#13:** leave closed; verify historical failures against its merged fix.
  Propose a separate follow-up only if a reproducible uncovered defect survives.

No demonstrated scope gap currently requires a new issue. Issue state and remote
revision must be rechecked immediately before implementation or publication.

## Retained evidence and verification

See the [bundle README](../benchmarks/research/sqlparse-rs/README.md) for exact
commands and limitations. The retention pass reproduced 547 input rows / 1,094
mode comparisons and the 47 isolated-splitter mismatches, validated compact
witnesses and repeated-parser sequences, and rebuilt the adapter offline in a
path containing spaces. Three representative frozen cases were rerun; all 12
historical rows are retained. Timeouts are machine-dependent, not speed evidence.

The baseline extension's original build profile is unknown. Historical artifact
hashes establish identity, not a fresh build. Production work must rebuild the
extension and verify actual imports/source/build provenance using the repository
native-extension workflow, then run the current documented local checks.

For copied tests or any separately approved production fragment, retain source
revision, affected ranges, transformations and applicable Python/Rust-port BSD
notices. Verify wheel/sdist notices when shipping adopted material. Research
bundle licensing is documented within the bundle; it does not relicense the
project or authorize code transplantation.

## Completion boundary

The user confirmed this consolidated plan and scoped issue updates were
published. Research, retained evidence and planning are complete. Regression
promotion and native-completion packages remain planned work requiring a
separate implementation instruction. Local deliverables are not committed or
published as repository files by this task.
