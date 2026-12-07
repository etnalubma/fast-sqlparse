# Documentation index

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Historical issue/PR numbers and run/source identifiers refer to private
development records, not newly created public tracker items. See
[historical records and report access](evidence-access.md#historical-development-records).

Choose the task row, then read its linked sections and assigned issue. Contracts
define requirements; plans define execution; evidence records observations for a
specific source/build. A historical outcome does not authorize a new experiment.

## Task entry points

| Task | Read first |
| --- | --- |
| Issue scope and dependencies | `gh issue view <number> --repo etnalubma/fast-sqlparse --json number,title,state,body,comments,url`; follow linked contracts and blockers |
| Pre-publication audit | [Issue #135 audit and disposition (restricted)](evidence-access.md#historical-source-reports) |
| Disclosure cleanup and remaining publication decision | [2026-12-06 review, coverage and sanitization plan (restricted)](evidence-access.md#historical-source-reports), [restricted-evidence access](evidence-access.md) |
| Public protections and index identities | [Issue #136 staged configuration, observations and remaining gates (restricted)](evidence-access.md#historical-source-reports) |
| Public API or extension behavior | [Successor contract](sqlparse-successor-spec.md#required-deliverables), [compatibility boundaries](sqlparse-successor-spec.md#compatibility-boundaries) |
| Native tokenization, splitting, Unicode or routing | [Compatibility evidence skill](../.agents/skills/sqlparse-compatibility-evidence/SKILL.md) |
| Parsing, grouping or formatting migration | [M3 reading paths](milestone-3-rust-migration.md#reading-paths), [object ownership](adr/0004-python-owned-successor-objects.md) |
| Accepted 14-pass grouping slice (#114) | [Mutable-marker final outcome](milestone-3-rust-migration.md#mutable-marker-final-outcome--2026-12-05), [consumed protocol](milestone-3-rust-migration.md#approved-mutable-marker-final-source-window--2026-12-05); repaired-source gates verified, control variance accepted, unreleased. Earlier outcomes remain source-bound |
| Local setup, rebuild or verification | [Development commands and helper behavior](../README.md#development) |
| Generated keywords | [Generator](../scripts/generate_keyword_tables.py), [verification rules](../AGENTS.md#verification), [original evidence](keyword-table-evidence.md) |
| CI, dependency audits, hooks or merge policy | [Repository safeguards](repository-safeguards.md), current `.github/workflows/` and `.githooks/` |
| Security reporting | [Private vulnerability reporting policy](../SECURITY.md) |
| Distribution build and audit | [Prerelease artifact procedure](distributions.md) |
| Portable release, TestPyPI and PyPI promotion | [Release procedures, recovery and source-bound results](releasing.md) |
| Supported maintenance commitments | [Successor API and platform maintenance policy](../MAINTENANCE.md) |
| Contributions and bug reports | [Contribution guide](../CONTRIBUTING.md), [bug-report template](../.github/ISSUE_TEMPLATE/bug_report.yml) |
| Correctness, installed-artifact or performance evidence | [Harness workflow selector](../benchmarks/README.md#choose-a-workflow) |
| Artifact-bound M3-B formatter acceptance | [Operator procedure and preserved-prototype map](../benchmarks/README.md#artifact-bound-m3-b-formatter-acceptance) |
| Installed formatter compatibility | [Formatter matrix and activation probes](../benchmarks/README.md#installed-linux-formatter-compatibility) |
| Observed compatibility or timing results | [Compatibility reading paths](../COMPATIBILITY.md#reading-paths), [benchmark reading paths](../BENCHMARKS.md#reading-paths) |
| Architectural decision or terminology | [ADRs](#architecture-decisions), [glossary](../GLOSSARY.md) |

## Code lookup

Include the file path and symbol in CodeGraph queries, then inspect the returned
path before editing. Path words disambiguate queries; they are not hard filters.
For example, query `python/fast_sqlparse/engine/grouping.py group_identifier_list`
for production grouping rather than the unqualified function name.

| Purpose | Scope |
| --- | --- |
| Public dispatch and owned Python implementation | `python/fast_sqlparse/` |
| Native scanning, splitting and processing | `src/` |
| Project regression tests and development helpers | `tests/`, `scripts/` |
| Reusable verification and measurement harnesses | Top-level `benchmarks/*.py` |
| Active 0.6.1 lexical/split reference snapshot | `benchmarks/reference-0.6.1/upstream/` |
| Full successor reference and adapted tests | `benchmarks/successor-reference-0.6.1/` |
| Historical 0.6.0 reference and frozen corpus | `benchmarks/acceptance-data/` |
| Prior research and issue-specific evidence | `benchmarks/research/`, dated or issue-specific benchmark directories |

`codegraph files --filter src --format grouped --no-metadata` lists indexed native
paths; substitute another directory to narrow discovery. The explore CLI's
`--max-files` caps returned source, not the index. Use dedicated file tools for
docs/configs and when no index exists. If CodeGraph flags stale or omitted source,
read those specific files directly. Indexing is an explicit user decision.
Reference sources and evidence remain discoverable for compatibility work; select
their paths deliberately rather than searching all copies by default.

## Contracts and milestone plans

| Area | Authority and related decisions |
| --- | --- |
| Milestone 2 successor | [Specification](sqlparse-successor-spec.md), [execution plan](sqlparse-successor-plan.md), [accepted decisions](sqlparse-successor-decisions.md) |
| Milestone 3 native migration | [Contract, plan and recorded outcomes](milestone-3-rust-migration.md#reading-paths); partial/blocked, with later amendments in that document |
| Milestone 1 split-only acceptance | [Completion specification](milestone-1-completion-spec.md), [completion plan](milestone-1-completion-plan.md), [assessment](milestone-1-assessment.md); its platform gate is separate from M2 |
| Earlier Milestone 1 design | [Original specification](milestone-1-spec.md), [decisions](milestone-1-decisions.md); use the completion documents for remaining work |
| Reference-version migration | [0.6.1 compatibility specification](sqlparse-0.6.1-compatibility-spec.md), [roadmap decisions](sqlparse-0.6.1-roadmap-decisions.md), [migration evidence](sqlparse-0.6.1-migration.md); `pyproject.toml` owns the active pin |

## Architecture decisions

- [0001: reference-compatible dispatch](adr/0001-reference-compatible-dispatch.md).
- [0002: reference-derived native lexer](adr/0002-reference-derived-native-lexer.md).
- [0003: ordinary recognition map](adr/0003-issue-10-ordinary-recognition-map.md).
- [0004: Python-owned successor objects](adr/0004-python-owned-successor-objects.md).
- [0005: issue #114 control-variance waiver for implementation entry](adr/0005-issue-114-control-variance-waiver.md).

Read the relevant ADR with subsequent milestone amendments; a dated implementation
status in an ADR is not a fresh verification result.

## Assessments and retained evidence

These are task-specific records, not prerequisites for every change. Preserve
their source/version boundaries and use the contracts above for current scope.

| Topic | Records |
| --- | --- |
| Native lexical coverage | [Keywords](keyword-table-evidence.md), [delimiters](issue-11-delimiters.md), [context and Unicode](issue-12-context-unicode-evidence.md) |
| Shared token-pipeline investigation | [Issue #113 contracts, outcome and estimates](milestone-3-rust-migration.md#issue-113-outcome--2026-11-25-utc); private prototypes, timing inconclusive |
| Native formatter rollout | [Frozen boundary](milestone-3-rust-migration.md#frozen-115-production-boundary), [final-source outcome](milestone-3-rust-migration.md#final-source-formatter-outcome--2026-11-25); refreshed five-version artifact matrix and final timing/RSS passed, unreleased |
| Early cross-platform packages | [Issue #18](issue-18-platform-packages-evidence.md) |
| Successor feasibility | [Full-surface assessment](sqlparse-full-surface-assessment.md), [surface inventory](issue-50-surface-inventory.md), [formatting feasibility](issue-52-formatting-feasibility.md), [ownership assessment](sqlparse-successor-ownership-assessment.md) |
| Rust reuse investigation | [Audit](sqlparse-rs-reuse-audit.md), [adoption decisions/plan](sqlparse-rs-adoption-plan.md), [retained research](../benchmarks/research/sqlparse-rs/README.md) |
| Parsing acceleration investigations | [Bridge feasibility](parsing-bridge-feasibility.md), [issue #77 outcome](issue-77-parsing-investigation.md); subsequent work is in M3 |
| Rust complexity refactor | [Contract and outcomes](rust-complexity-refactor.md), [retained commands](../benchmarks/rust-complexity-20261116/README.md) |
| Successor S1–S3 foundation | [Source adoption](successor-s1-source-adoption.md), [foundation](successor-s2-foundation.md), [lexer](successor-s3-lexer.md) |
| Successor S4–S6 parsing | [Checkpoint](successor-s4-checkpoint.md), [statement pipeline](successor-s5-statement-pipeline.md), [parsing/grouping](successor-s6-parsing-grouping.md) |
| Successor S7–S8 formatting | [Filters](successor-s7-formatting.md), [grouped formatting](successor-s8-formatting.md) |
| Successor S9–S10 splitting | [Owned fallback](successor-s9-owned-split.md), [migration guide](successor-s10-split-transition.md) |
| Successor S11–S13 integration | [CLI](successor-s11-cli.md), [pre-commit](successor-s12-pre-commit.md), [runtime independence](successor-s13-independence.md) |
| Successor S14–S15 acceptance | [Linux matrix](successor-s14-linux-matrix.md), [final acceptance](successor-s15-acceptance.md) |
| Frozen evidence and archived captures | [Corpus/provenance](../benchmarks/acceptance-data/README.md), [capture retention/retrieval](../benchmarks/README.md#raw-evidence-storage) |

## Maintaining context

Keep [AGENTS.md](../AGENTS.md) as the shared instruction source; the Claude entry
point imports it. Link task-specific procedures instead of importing entire
guides. Keep detailed command recipes in workflow guides and link from summaries.
Add a new document only when its scope needs an independent reading path; extend
this index when that happens. Use descriptive Markdown links and headings, and
label historical scope without replacing measurements or provenance.
