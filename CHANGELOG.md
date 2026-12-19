# Changelog

## Unreleased

- Update the README for stable installation and prepare improved PyPI metadata
  for the next release.

## 0.2.0 — 2026-12-13

First stable release. See [PyPI](https://pypi.org/project/fast-sqlparse/0.2.0/)
and the [full comparison with 0.2.0rc1](https://github.com/etnalubma/fast-sqlparse/compare/v0.2.0rc1...v0.2.0).

- Reduce peak memory for large native `split()` calls by consuming scanner
  tokens incrementally. The public return type and semicolon handling are
  unchanged. See the [benchmark results](BENCHMARKS.md#issue-7-incremental-native-split--2026-12-08).
- Add end-to-end compatibility tests for SQL inspector HTML rendering and
  grouping-error recovery, and for partial identifiers used by SQL shell
  completion.
- Resume owned lexer continuation for `parsestream()` on the original SQL at the
  saved character offset after a yielded statement. This preserves left context
  when callers change lexer regexes between iterations; exact flattened token
  types and values are checked against `sqlparse==0.6.1`.
- Add a pinned Django 5.2.17 `prepare_sql_script()` compatibility job that compares
  upstream and candidate output and records actual split/format candidate routes.
  Add a sanitized installed-wheel release benchmark with raw samples and wheel
  hash, covering short/batch split, first yield, full stream and complete parse.

## 0.2.0rc1 — 2026-12-07

First public release candidate. The following changes are also included in 0.2.0.
See the [historical release notes](https://github.com/etnalubma/fast-sqlparse/releases/tag/v0.2.0rc1).

- Repair the automatic grouping guard for in-place changes to list-valued markers
  such as `TypedLiteral.M_OPEN`, preserving owned execution for customized markers
  and native execution after restoration. The repaired final source passes the
  full local gate, Linux CPython 3.10–3.14 installed artifacts and numerical/RSS
  gates with ADR 0005 control variance accepted; the strict verdict remains
  inconclusive. See the [current outcome](docs/milestone-3-rust-migration.md#mutable-marker-final-outcome--2026-12-05).
  The prior #114 acceptance below applies to its recorded source, before this repair.
- Enable the guarded automatic 14-pass expression/identifier grouping cluster in
  the complete parsing/grouping pipeline, retaining Python-owned public objects,
  identity, mutation and explicit owned execution for unsupported/customized trees
  or nondefault limits. Final numerical/RSS gates pass with ADR 0005 control
  variance accepted; the strict control decision stays inconclusive. Final Linux
  x86-64 / CPython 3.10–3.14 wheels and the full local gate pass. The remaining 11
  passes, native statement segmentation and public direct-pass native dispatch
  remain incomplete; this is not complete native parsing or Milestone 3 acceptance.
  See the [#114 outcome](docs/milestone-3-rust-migration.md#issue-114-final-grouping-outcome--2026-12-03).
- Enable guarded automatic Rust formatting for the restricted ASCII flat-SELECT
  grammar with the accepted reindent/uppercase-keyword bundle. Preserve owned
  formatting for other supported syntax, inputs, options, lexer/pipeline
  customization and nondefault limits; unexpected native failures propagate.
  Eligible public, CLI and pre-commit calls activate the slice. Final-source
  timing/RSS and audited Linux x86-64 / CPython 3.10–3.14 installed wheels pass;
  general formatting/serialization and Milestone 3 completion remain outstanding.
  See the [exact boundary](docs/milestone-3-rust-migration.md#frozen-115-production-boundary)
  and [final outcome](docs/milestone-3-rust-migration.md#final-source-formatter-outcome--2026-11-25).
- Move PR #107's raw M3 captures to a private, commit-pinned evidence repository,
  preserving every attempt and source snapshot. Keep one compact index here;
  add explicit fetch/offline verification and ignored defaults under
  `reports/evidence/`. Historical outcomes and acceptance boundaries are unchanged.
- Add a disabled 14-pass native expression/identifier grouping kernel retaining
  Python-owned classes, identity, mutable lists and reference quirks. Its corrected
  build passes default and candidate-enabled installed checks on Linux CPython
  3.10–3.14. Measured prototype gains pass the numeric targets, but host-quality
  acceptance remains inconclusive; public dispatch remains unchanged. See the
  [bounded extension](docs/milestone-3-rust-migration.md#extension-outcome--2026-11-18).
- Add GC-enabled interleaved complete-call timing with raw batch normalization,
  independent controls, CPU/wall checks and measured-source snapshots. Preserve
  rejected calibration attempts and control failures without relaxing gates.
- Add resumable native scanning to `parse()` and `parsestream()` for ordinary
  strings under the default lexer. Python token mapping, statement segmentation,
  grouping and mutable result trees remain unchanged; unsupported inputs and
  customized lexer configurations continue through the owned path. This is a
  bounded hybrid slice, not complete native parsing. Installed release-wheel
  compatibility is verified on Linux CPython 3.10–3.14; the integrated performance
  repeat does not reconfirm the two-family gain gate. See the
  [follow-through evidence](docs/milestone-3-rust-migration.md#integrated-follow-through--2026-11-17).
- Add repeatable installed parsing acceptance and fail-closed formatting timing
  decisions. Retain a broader native no-op grouping planner as a disabled
  experiment after its complete-call no-go. Milestone 3 remains partial/blocked.
- Pin sqlparse 0.6.1 as the behavioral and development-test reference. The package
  provides its supported Python compatibility routes and does not require upstream
  sqlparse at runtime. The migration sample observed no old/new differences; see
  [the migration report](docs/sqlparse-0.6.1-migration.md) for its dated evidence.
- Retain frozen 0.6.0 inputs, outputs, upstream sources and historical measurements.
  Acquire separately pinned 0.6.1 sources and update native keyword provenance.
- Add reproducible old/new/token/routing migration checks and reject historical
  timings as current-reference performance evidence. Explicit historical
  aggregation remains available with `--reference 0.6.0`.
- Publish best-effort maintenance scope for the advertised accepted successor API
  and CLI across native and Python-owned routes, reporting instructions, and the
  Linux x86-64 / CPython 3.10–3.14 initial release platform boundary.
- Make nextest's empty Rust suite behavior explicit in local development commands;
  the rebuilt extension remains exercised through pytest.
- Document GitHub private vulnerability reporting for external reports; repository
  setting activation is handled separately from this documentation change.

Broader platforms require fresh evidence. Historical migration observations remain
bound to their recorded source/version; see the current compatibility and benchmark
ledgers for accepted results and measured limitations.
