# Issue #29 — reference migration evidence

Fresh sqlparse 0.6.1 evidence belongs here. The original frozen collection and
all 0.6.0 reports remain unchanged. See
[`docs/sqlparse-0.6.1-migration.md`](../../docs/sqlparse-0.6.1-migration.md) for
commands, outcomes, provenance, and remaining release-readiness work.

`reference-0.6.0.jsonl.gz` retains complete old-reference outputs and canonical
token pairs for both split modes, not just hashes. `migration-final.json` compares
those observations with 0.6.1 and the rebuilt accelerator, including actual
per-call routes. A difference produces an exact old/new/native witness and fails
the migration command. These inputs include the frozen batches, bounded
verification corpus, and eight-seed extended generated sample; case IDs may
overlap between the bounded and extended samples.
`migration.json` retains the initial comparison before direct public-call checks
and explicit route denominators were added; `migration-final.json` is the primary
migration result. `strict-release.json` records all 12 batches. Resource results
and reproduction commands are explained in the migration report.

These finite local checks do not establish universal compatibility, broader
platform support, or the final 0.6.1 performance criterion.
