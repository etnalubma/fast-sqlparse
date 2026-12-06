# Milestone 1 acceptance collection v1

Frozen for [issue #7](https://github.com/etnalubma/fast-sqlparse/issues/7), 2026-11-01,
before further native implementation or optimization. Reference: **sqlparse 0.6.0**.

## Frozen batch inputs and outputs

`manifest.json` records the complete templates, generation rules, options, input
SHA-256 hashes, UTF-8 bytes, repetition counts, semicolon-character counts, returned
statement counts, and hashes of exact ordered reference output JSON. Each
`<family>_<repetitions>.json.gz` contains the **complete** UTF-8 JSON statement list,
not a summary or reconstruction recipe. Gzip timestamps are zero; hashes cover the
uncompressed JSON so compression-library changes do not change the expected data.
`.gitattributes` prevents checkout line-ending conversion of frozen artifacts.

`benchmarks/corpus.py` generates indices from zero, joins repetitions with exactly
one LF, and applies `index % 17` only to simple SELECTs. The options for all 12
batch cases are `encoding=None, strip_semicolon=False`. Simple, join, and Unicode
inputs are byte-identical to the historical harness at the same sizes. The old
comment template and historical timing evidence remain in `benchmarks/split.py`
and `BENCHMARKS.md`; the new comments family additionally exercises attachment.

| Family | Repetitions | UTF-8 bytes | Returned statements | Semicolon characters |
| --- | ---: | ---: | ---: | ---: |
| Simple | 1,000 | 52,229 | 1,000 | 2,000 |
| Simple | 10,000 | 522,347 | 10,000 | 20,000 |
| Join | 1,000 | 89,779 | 1,000 | 1,000 |
| Join | 10,000 | 917,779 | 10,000 | 10,000 |
| Subquery | 1,000 | 121,669 | 1,000 | 1,000 |
| Subquery | 10,000 | 1,246,669 | 10,000 | 10,000 |
| Comments | 1,000 | 147,779 | 2,001 | 6,000 |
| Comments | 10,000 | 1,497,779 | 20,001 | 60,000 |
| Unicode | 1,000 | 55,669 | 1,000 | 2,000 |
| Unicode | 10,000 | 586,669 | 10,000 | 20,000 |
| Procedural | 1,000 | 418,669 | 2,000 | 21,000 |
| Procedural | 10,000 | 4,216,669 | 20,000 | 210,000 |

The procedural template has a routine declaration, variable declaration, nested
blocks, IF/ELSE, expression and procedural CASE, a FOR/LOOP, quoted semicolons,
line/block comments, and a following ordinary SELECT. A reference-only test first
validated its one-repetition output as two statements, including the following
SELECT separately. The frozen full-batch reference outputs were generated before
the baseline; no lexer/splitter implementation was changed. The comments family's
last standalone line comment becomes an additional statement in the reference.
Do not normalize these quirks or substitute repetition/semicolon counts for
returned statement counts.

**Do not change frozen cases to improve scores.** The manifest itself is also
SHA-256-pinned in `corpus.py`. An intentional future corpus version must preserve
v1 and its evidence, with a separately named collection and results.

## Pinned upstream sources and applicability

`upstream/` contains unmodified source files and fixtures from
`andialbrecht/sqlparse` tag `0.6.0`, annotated tag object
`5172fd0b3c5fec4a4587c2c14a29c53225c9915d`, resolved commit
`2f40da99b50d81135aecf96f6b08fcfa338a96de`.
`upstream/provenance.json` records the archive URL/hash and every acquired file's
hash and size. The provenance inventory is independently SHA-256-pinned in
`upstream.py`, so silently removing source/license entries also fails checks.
Retain the upstream **BSD-3-Clause** copyright and redistribution
notices in [`upstream/LICENSE`](upstream/LICENSE). The surrounding project's MIT
declaration does not replace that license.

Acquired implementation sources: `lexer.py`, `keywords.py`, and
`engine/statement_splitter.py`. Acquired tests: `test_tokenize.py`,
`test_keywords.py`, `test_split.py`, `test_regressions.py`,
`test_dos_prevention.py`, `conftest.py`, and all upstream `tests/files/` fixtures,
including non-UTF-8 files retained byte-for-byte.

`benchmarks/verification.py::UPSTREAM` is the explicit function-level applicability
inventory. Its safe static extractor produces **131 input examples** from selected
tests, records the originating file/function on every result, and fails if a
selected function disappears or yields no inputs. It evaluates literal data,
string concatenation/interpolation/join, and referenced UTF-8 fixtures (with
`.strip()` as in upstream `load_file`); it never executes vendored Python code.

| Source | Applied at the accepted seams | Excluded assertions/boundaries |
| --- | --- | --- |
| `test_tokenize.py` | Lexical inputs, compound keywords, ordering, numeric signs, delimiter overlap, quoted/commented delimiters | Token/TokenList methods, grouping structure, repr, iterator laziness, stream contracts |
| `test_keywords.py` | All six signed/unsigned float examples | Direct Python regex matcher internals |
| `test_split.py` | 33 named test functions: attachment/EOL, routines/fixtures, GO, transactions, blocks, loops, CASE, following statements, both stripping modes | Four parsestream/generator/stream-encoding tests; their non-string boundary is outside this ordinary-string corpus |
| `test_regressions.py` | Eight named regression functions: escaped quotes, standalone comments, routines, parenthesized rules, backticks, leading-dot floats | Formatting/grouping/alias/AST assertions and their unrelated regressions |
| `test_dos_prevention.py` | Source acquired for applicability audit; focused cases independently exercise bounded deep parentheses, large identifier lists, and failed delimiters through tokenize/split | All seven original tests exercise `parse`/`format` grouping limits or formatting. Their grouping-depth/token-limit errors and subsecond grouping thresholds are **not split requirements** |

This is an initial selected upstream adaptation, not a claim that the entire
upstream suite passes on the accelerator. Unselected tests and unused fixtures
remain inspectable with provenance. No vendored `xfail` or skip markers are
inherited into the required local suite.

## Initial diagnostics and retained witnesses

`baseline.json` is explicitly **non-gating** evidence from the release extension,
CPython 3.12.14 / Linux x86-64, Rust 1.99.1. It records the base source revision,
dirty-tree status, native source/extension hashes, declared build profile,
reference version, and corpus hash. It was collected before committing this
corpus work; the native implementation is unchanged from that recorded revision.

| Collection | Calls | Exact public splits | Exact native tokens | Token mismatches | Native routes | Fallback routes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Frozen batches | 12 | 12 | 8 | 4 | 8 | 4 |
| Bounded verification | 448 | 448 | 182 | 266 | 226 | 222 |

The verification denominator is **224 distinct case IDs × two stripping modes**:
six one-repetition families, 131 upstream inputs, 23 focused cases, and 64
generated cases. Duplicate SQL across IDs is intentional provenance coverage;
token comparisons repeated for the two strip modes are not distinct lexical
inputs. There were zero split mismatches, token-unavailable cases, or routing
errors in this run. Fallback correctness is not native equivalence.

Initial gaps:

- **Subqueries:** both batches split natively and exactly, but classify `IN` as
  `Token.Name` rather than `Token.Keyword`.
- **Comments:** both batches tokenize exactly but public splitting uses fallback.
- **Procedural:** both batches use fallback and have lexical differences, first
  visible at `PROCEDURE`; compound closing phrases and keyword coverage also
  appear in the small corpus.
- **Broader lexical coverage:** numeric signs, compound keywords, ordering token
  types, Unicode boundaries, hints, and malformed delimiters expose differences.
  Inspect each result's complete input, first differing token/statement and total
  different positions. Positional differences after a boundary shift are not a
  count of independent root causes.
- **Performance:** no complete acceptance timings or aggregate exist yet. Strict
  acceptance reports six failed batches (two lexical-only gaps, four fallback
  batches). Timing preflight refuses the same gaps before writing a timing suite.

`token-witnesses.json` maps each distinct mismatching small input to a retained
deletion-minimal witness, with original case IDs and hashes. Deterministic chunk
deletion followed by single-character deletion reaches a fixed point. These
witnesses preserve *a* mismatch, not necessarily the original root cause; the
complete original input and first difference remain in `baseline.json`. Frozen
batch mismatches are also represented by their one-repetition family cases.
Witnesses are diagnostic data, not expected-failure tests; fixes must not keep
bugs alive merely to satisfy this historical inventory.

## Verification tiers and budget

Every PR runs the bounded public split differentials in both stripping modes,
routing observations, artifact/upstream integrity, generator replay, strict-check
failure behavior, and timing-report validation. Linux/Python 3.12 additionally
runs the complete baseline command in CI; native gaps are printed as explicit
non-gating diagnostics, while corrupt artifacts/reference drift fail the command.
The strict native check remains a separate, deliberately failing command until
coverage lands. No blanket skips or expected-failure masking were added.

Initial local calibration: the bounded acceptance tests ran in about one second;
full baseline generation took **120 seconds** wall time (119 seconds user CPU).
Use a **five-minute local budget** for the initial full baseline on comparable
hardware, rather than a noisy timing assertion; the CI job retains its existing
25-minute timeout. Generated coverage is fixed at seeds **7 and 600**, **32 cases
per seed**, using `random.Random`/MT19937 and the recorded choices in
`verification.py`. New extended seed sweeps/scaling/RSS runs remain later
checkpoint work and must be calibrated before becoming completion gates.

See [`../README.md`](../README.md) for commands. This freeze completes checkpoint
1 evidence; it does not complete Milestone 1 native or 3× performance acceptance.

## Observed local checks — 2026-11-01

- `uv run --locked --no-sync pytest`: **56 passed**, no skips or expected failures.
- `uv run --locked --no-sync ruff check .`: passed. Unmodified vendored upstream
  code is excluded from this project's lint rules, with its bytes checked instead.
- `cargo fmt --check` and
  `cargo clippy --locked --all-targets --all-features -- -D warnings`: passed.
- `cargo test --locked`: passed (the existing crate currently has zero Rust unit
  tests and zero doctests).
- `python -m benchmarks.acceptance check`: passed; the complete baseline also
  revalidated every reference batch before comparing the implementation.
- `python -m benchmarks.acceptance strict`: **exit 1 as designed**, reporting all
  six affected batches. The timing CLI also refused the incomplete run.
- Release wheel built with `maturin build --locked --release`, installed with its
  pinned reference dependency in an isolated venv outside the source checkout,
  and verified for exact public splitting and actual native routing.
- Standards/spec review corrections pin the upstream inventory, preserve the
  declared build profile in pyperf workers, reject mixed/incomplete provenance,
  and reject byte-unit/memory data as timing acceptance evidence.

Observed platform: CPython 3.12.14, Rust 1.99.1, Linux x86-64. The configured
cross-platform CI matrix was not executed locally; this is not an observed
Windows/macOS result or a full native-performance acceptance claim.
