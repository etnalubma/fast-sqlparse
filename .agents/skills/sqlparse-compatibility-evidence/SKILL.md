---
name: sqlparse-compatibility-evidence
description: Use for fast-sqlparse tokenization, splitting, Unicode/delimiters, native routing, or compatibility and performance acceptance.
---

# sqlparse compatibility evidence

## Choose the claim

Follow the assigned contract from [the documentation index](../../../docs/README.md#contracts-and-milestone-plans).
Read only sections for the selected claim. `pyproject.toml` pins expected behavior;
historical reports retain their original reference/source identity.

| Claim | Procedure or contract |
| --- | --- |
| Token/split correctness and actual native routing | [Frozen checks and diagnostic/strict exit semantics](../../../benchmarks/README.md#frozen-acceptance-collection-v1) |
| Generated, regression or concurrency coverage | [Bounded and extended verification](../../../benchmarks/README.md#issue-16-verification-tiers) |
| Parsing/grouping or formatting compatibility | [Shared complete-operation checks](../../../benchmarks/README.md#milestone-3-d-shared-complete-operation-acceptance), [M3 correctness contract](../../../docs/milestone-3-rust-migration.md#correctness-and-routing) |
| Installed artifacts | [Capture and provenance](../../../benchmarks/README.md#capture-acceptance-evidence); for M3 use [the installed driver](../../../benchmarks/README.md#milestone-3-installed-parsing-acceptance) |
| Installed formatter compatibility and activation | [Formatter matrix and probes](../../../benchmarks/README.md#installed-linux-formatter-compatibility); compatibility/route evidence is distinct from performance acceptance |
| Performance or memory | [Workflow selector](../../../benchmarks/README.md#choose-a-workflow), then the operation-specific procedure and assigned investment gate |

For an existing observation, select its source-specific record through
[compatibility reading paths](../../../COMPATIBILITY.md#reading-paths) or
[benchmark reading paths](../../../BENCHMARKS.md#reading-paths).

## Prove the changed behavior

1. Rebuild the current checkout before native tests using the
   [development workflow](../../../README.md#development).
2. Compare native tokens with the reference lexer's canonical token types and
   exact text, including whitespace and comments. Compare public split results
   in order and across the relevant supported options.
3. Inspect `_split_with_backend` for relevant split inputs. Correct fallback
   establishes public compatibility, not native equivalence. `_debug_backend`
   is deprecated and does not report routing. Parsing/formatting require their
   operation-specific route and tree/output checks.
4. Reuse the existing frozen collection, verification generators, and targeted
   tests. Retain a reproducible mismatch witness with its exact input, options,
   reference result, native result, and route. Use `benchmarks.minimize` for the
   token mismatches its CLI supports; preserve the original evidence alongside
   the minimized witness.
5. Run the applicable local gates. When broader acceptance is requested, use the
   existing acceptance CLI and report its actual exit status and gap counts.

Interpret results by the selected procedure's exit semantics. Archive integrity
is separate from compatibility/performance acceptance. Use fresh
[evidence paths](../../../benchmarks/README.md#raw-evidence-storage);
artifact changes require explicit scope.

## Performance evidence

Build release explicitly, record matching provenance, and require exact results
and actual routes before timing. Retain
metadata, variation, warnings, controls and every required ratio. Report complete
acceptance separately from subset timings and native microbenchmarks.

Finish with exact commands/outcomes and established claims: local correctness,
corpus integrity, public compatibility, native acceptance, installed artifacts and
performance. Name failures and unmeasured layers explicitly.
