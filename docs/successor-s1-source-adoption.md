# Milestone 2 S1 source adoption and test ledger

S1 records provenance and prepares a separate future successor test suite. It
does not claim that any adapted test has run against successor runtime code.

## Reproduction and verification

From the repository root, after `uv sync --locked --no-install-project`:

```bash
uv run --locked --no-sync python -m benchmarks.successor_tests generate --destination /tmp/successor-s1-replay
uv run --locked --no-sync python -m benchmarks.successor_tests check
```

`generate` checks the retained archive digest, extracts upstream source, tests
and fixtures into `upstream/` under the requested destination, and creates a
separate `adapted/` suite there. The checked-in artifacts are under
`benchmarks/successor-reference-0.6.1/`. Python test identifiers named
`sqlparse` and exact module-path string literals such as CLI subprocess targets
are migrated with Python's tokenizer; SQL and other fixture files are copied
byte-for-byte. The retained upstream tree and historical selected
inventories are not changed. Generation builds in a temporary sibling directory
and requires a nonexistent destination; it never replaces an existing tree.
Use a fresh output path when repeating the command. `check` revalidates pinned provenance,
archive/source/file hashes, complete source/test path mappings, owned-path rules,
the transform, stage assignments and node collection without importing a
successor API or executing the adapted suite.

## Provenance and source mapping

The immutable source-of-record is the complete upstream 0.6.1 archive at commit
`09dbe1eec31ed1b3cd05366748865f11ba427d32` (tag object
`b47c49f8f776f890f74648c8e4602adb4f1326f1`), SHA-256
`79939c629412a69f7328d09486b5cf7c7180fb91a22367dc9f7ba09c0c25b02d`.
The archive contains the complete source and test tree, fixtures, BSD-3-Clause
`LICENSE`, and `AUTHORS`. `source-adoption.json` maps each upstream Python source
file to its proposed `python/fast_sqlparse/` path and records the reference file
hash and notice obligation. No runtime-owned source has been adopted by S1;
therefore the manifest's `runtime_owned_files` list is empty. Future adopted
files must retain the upstream copyright/license notices and record local
changes beside their reference hashes.

## Case ledger

`adaptation-ledger.json` reconciles all 540 unique collected baseline node IDs,
including their mapped adapted node IDs, assigned future stage, S1 applicability,
and reason for non-applicability. No approved behavior differences or exclusions
are introduced at S1. Existing upstream assertions and xfail marks are preserved
by the tokenizer-based namespace transformation. The two xfails and one xpass remain
baseline outcomes, not successor evidence. No `sys.modules['sqlparse']` alias is
created.

| Future stage applicability | Node count | S1 disposition |
| --- | ---: | --- |
| S2 | 61 | Owned token/tree/utility behavior |
| S3 | 26 | Lexer and tokenization behavior |
| S5–S6 | 227 | Parsing, stream and tree behavior |
| S6 | 107 | Grouping and grouping-resource behavior |
| S7–S8 | 104 | Formatting and formatting-resource behavior |
| S11 | 25 | CLI behavior |
| split-preservation | 34 | Existing split routing/behavior checks |

Counts are per-stage applicability counts and are intentionally non-additive:
some cases exercise more than one stage. The ledger records a stage list per node;
the generator analyzes regression operations and mixed tokenization/splitting
cases, assigning their applicable planned stage groups. Unclassified nodes fail
generation rather than receiving a broad
catch-all label. These are not successor execution counts.

## Scope and remaining evidence

S1 proves that the archive and generated reconciliation artifacts are internally
consistent and reproducible on the current checkout. The adapted tests still
require reviewed API-specific edits (for example dynamic imports, monkeypatch
targets, CLI entry-point behavior and explicit helper contracts) as their stages
arrive. No applicable adapted runtime
test, installed-origin assertion, negative import control, successor result, or
compatibility claim is established here. Continue with #62 only after this S1
artifact is reviewed; S1 itself does not implement or change split routing.
