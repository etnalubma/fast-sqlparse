# Milestone 2: full sqlparse surface assessment

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Status: issue #54 feasibility synthesis, 2026-11-06, incorporating the completed
Phase 0 investigations and maintainer-approved decisions Q1–Q94 in the
[decision record](sqlparse-successor-decisions.md#issue-54-feasibility-amendment--2026-11-06).
This is a documentation-only synthesis of retained observations and source
inspection. It records no fresh test, benchmark, installation, or platform pass
at synthesis time. Since then, S1–S15 have been delivered and their reports are
linked from the execution plan. The Linux interpreter matrix and final split
performance acceptance have since completed; see the
[S15 report](successor-s15-acceptance.md). This historical assessment is not
itself a current coverage report.
The initial Milestone 2 target is Linux; macOS and Windows support is deferred to
[issue #49](evidence-access.md#historical-development-records).

## Decision summary

| Decision | Recommendation and maintainer-confirmed boundary |
| --- | --- |
| Current parsing bridge | **No-go for shipping the prototype.** It is reference-backed, input/customization-incomplete and materializes the token stream. |
| Future production bridge | **Conditional go for investigation**, after an owned baseline exists. Require compatible input/configuration routing, structural/behavioral checks and complete-call time/memory evidence before shipping. No selected interface or measured successor speedup yet. |
| Broader successor roadmap | **Conditional go for staged Python-owned compatibility and independence**, retaining native split. Initial parsing/formatting may resemble reference performance. The bridge is outside the first compatibility release's critical path. |
| Authorization | The initial synthesis was followed by explicit authorization of S1–S4 in #60 and continuation through the staged compatibility/runtime-independence roadmap in #65. Optional acceleration remains separate and unapproved. |

A rejected acceleration approach need not reject the maintained-successor goal.
The owned-foundation checkpoint and continuation decisions were subsequently
recorded in #60 and #65.

The four inputs landed through PRs [#55](evidence-access.md#historical-development-records)
(ownership), [#56](evidence-access.md#historical-development-records) (inventory),
[#57](evidence-access.md#historical-development-records) (formatting), and
[#58](evidence-access.md#historical-development-records) (bridge). GitHub inspection
on 2026-11-06 found these merged, while dependency issues #50–#53 remained open;
their labels/status do not establish implementation or release acceptance.

## Evidence and reference

The authoritative dependency pin in [pyproject.toml](../pyproject.toml) is
`sqlparse==0.6.1`. The original 2026-11-04 research inspected its installed source under
`.venv/lib/python3.12/site-packages/sqlparse/`, the current native and Python
implementation, and the selected upstream sources/tests under
`benchmarks/reference-0.6.1/upstream/`. The installed path is an inspection
location, not a portable acquisition instruction.

Primary external sources:

- [Tagged 0.6.1 source](https://github.com/andialbrecht/sqlparse/tree/0.6.1/sqlparse)
- [Tagged upstream tests](https://github.com/andialbrecht/sqlparse/tree/0.6.1/tests)
- [API documentation](https://sqlparse.readthedocs.io/en/latest/api.html)
- [Token-tree documentation](https://sqlparse.readthedocs.io/en/latest/analyzing.html)

The documentation URLs are moving references; the tagged source and project pin
anchor this assessment. Existing local upstream provenance is recorded in
`benchmarks/reference-0.6.1/upstream/provenance.json`. Broader acquisition must
record its own provenance rather than alter historical evidence.

### Phase 0 evidence register

| Input | Reproducible artifacts and actual observations | Applicability, exclusions and uncertainty |
| --- | --- | --- |
| #50 inventory/baseline | [Report and full commands](issue-50-surface-inventory.md#source-acquisition-and-reproduction), [complete archive and notices](../benchmarks/research/issue-50/README.md). 540 collected/executed; 537 passed, 2 xfailed, 1 xpassed, 0 failed/skipped/excluded, exit 0. Archive-source run 2.47 s; fresh-directory replay 1.82 s. | **Reference only**, Linux x86-64/CPython 3.12.14/pytest 9.2.0. No successor-targeted run. Full per-file counts and the three marked witnesses are in the report. The retained archive and narrative outcomes do not include a checked-in baseline JUnit transcript; reproduction writes a fresh XML file. |
| #51 bridge | [Report/commands/witnesses](parsing-bridge-feasibility.md), [driver](../benchmarks/parsing_bridge.py), [latest fingerprinted report (restricted)](evidence-access.md#historical-source-reports), [historical run 5 timings (restricted)](evidence-access.md#historical-source-reports). Seven sampled ordinary inputs match token pairs, trees, statement text and selected observations. The latest large-memory experiment verifies 5,000 statement/tree and 100,000 token hashes across both routes. | Reference objects, splitter and grouping on both paths; native route uses the private diagnostic tokenizer directly, with no fallback. Not owned-tree, complete-suite, full mutation, custom-filter, resource-limit or production-bridge acceptance. Separate mismatch probes are expected evidence, not supported bridge cases. |
| #52 formatting | [Report/commands](issue-52-formatting-feasibility.md), [driver](../benchmarks/formatting_feasibility.py), [original harness snapshot](../benchmarks/formatting_feasibility_original.py), [initial report (restricted)](evidence-access.md#historical-source-reports), [single-statement follow-up (restricted)](evidence-access.md#historical-source-reports). Exact reference public-vs-assembled-stack checks, small literal goldens, validation/failure witnesses, five-process timing/RSS and cProfile observations. | **Reference-only self-consistency**, no successor/native formatter. Two option bundles on synthetic repeated statements plus one growing wide-tree shape; not full option/deep-tree coverage. Grouped and lexical bundles differ, so their ratio is not an isolated grouping cost. |
| #53 ownership | [Source/dependency/transition assessment](sqlparse-successor-ownership-assessment.md), [current wrapper](../python/fast_sqlparse/__init__.py), [runtime pin](../pyproject.toml), [accepted ADR](adr/0004-python-owned-successor-objects.md). Identifies owned fallback chain, separate families/state, staged switch and installed no-upstream gate. | Source inspection and test design only: no ownership prototype, new tests, dependency-free install, timing/memory or platform result. Proposed paths and notice placement are not delivered artifacts. |

The #50 archive is commit `09dbe1eec31ed1b3cd05366748865f11ba427d32`,
SHA-256 `79939c629412a69f7328d09486b5cf7c7180fb91a22367dc9f7ba09c0c25b02d`.
It contains complete source/tests, 17 SQL fixtures, BSD-3-Clause `LICENSE`,
`AUTHORS`, and source attributions including Pygments origins. Preserve it and the
earlier selected inventories independently; adopted runtime files need their own
source-to-owned manifest and notices in wheel and sdist.

Bridge and formatting observations identify base revision
`b5707bde3b55fdea679f656288dd19c2d5ea0d9c` plus uncommitted experiment sources.
Reports retain hashes, reference/import paths, workload hashes and samples rather
than treating that base revision as the complete experiment source. Both measured
on Linux x86-64/CPython 3.12.14; hardware was an Intel i7-10875H. Bridge run 5
records Rust 1.99.1, a release extension hash and nine sequential warm samples per
route/case. The latest bridge report fingerprints harness, wrapper, Rust files,
lockfiles and its release extension; do not mix its measurements with run 5.
Formatting fingerprints installed reference sources and both harness revisions;
it uses no native extension. Other Python/platform combinations are unmeasured.

### Reproduction entry points

These are reproduction instructions, not commands executed afresh for #54.
Use new nonexistent output destinations and retain resulting provenance/failures.

```bash
uv sync --locked --no-install-project
uv run --locked --no-sync maturin develop --locked --release
FAST_SQLPARSE_BUILD_PROFILE=release uv run --locked --no-sync python -m benchmarks.parsing_bridge --repeats 9 --memory-repeats 3 --output /tmp/issue-54-bridge-replay.json
uv run --locked --no-sync python -m benchmarks.formatting_feasibility --repeat 5 --output /tmp/issue-54-formatting-replay.json
```

The formatting experiment needs Linux `/proc`; it does not require the bridge
build. For #50, follow the complete fresh-directory archive verification,
extraction, import-origin assertion, collection and execution block in its linked
report; running the repository's own pytest suite is not that baseline. For #53,
the installed no-upstream matrix and coexistence checks are future gates, not
Phase 0 reproduction results. Harness/provenance details and final split timing
commands remain in [benchmarks/README.md](../benchmarks/README.md).

### Observed timing and memory, without a successor performance claim

| Experiment/workload | Retained observations | Interpretation |
| --- | --- | --- |
| Bridge run 5: 1,705-byte/905-token single statement | Python/bridge full-call median 18.173/13.251 ms; Python range 17.905–23.341 ms, bridge 13.116–13.456 ms. Lexical materialization medians 5.281/0.601 ms. Peak traced Python bytes 192,474/304,030. | Promising sample, higher traced memory; scanning and conversion not independently isolated. Standalone phase timings are separate runs, not additive attribution. |
| Bridge run 5: 4,320-byte/120-statement script | Python/bridge median 65.436/42.529 ms; peak traced Python bytes 531,824/800,728. | Full token materialization changes the allocation profile. Tracing excludes native allocation. Another run's small multistatement case favored Python, so no universal speedup. |
| Latest bridge v3: 180,000 bytes, 5,000 statements, 100,000 tokens | Three fresh processes/route; peak RSS 43,937,792–44,105,728 bytes Python versus 59,109,376–59,260,928 bridge; recorded baseline 38,354,944 bytes. All route hashes/counts agree. | Higher process peak for this workload, including imports/native memory. High-water RSS is not a per-call allocation count, may inherit parent history, and does not establish a universal memory ratio. These numbers are v3, not the v2 peaks quoted in the earlier report narrative. |
| Initial formatting: 800 short statements/43,599 bytes | Lexical median 155.376 ms (148.872–183.302); grouped 649.378 ms (620.017–727.401). Peak RSS ranges 20.21–20.24/20.50–20.54 MiB respectively. | Reference-only different option bundles, not an acceleration comparison; repeated small trees do not model large-tree peak memory. |
| Formatting follow-up: one 512-column statement/14,039 bytes | Median 161.253 ms (148.412–171.444); peak RSS 21.78–21.85 MiB. At 1,024 columns both reference paths raise `SQLParseError: Maximum number of tokens exceeded (10000).`; not timed. | One wide-tree shape; no deep-tree/general scaling conclusion. Full input and failure witness retained in JSON. |

Timing samples were not CPU-pinned or machine-isolated; sample ranges are not
confidence intervals. Bridge processes were not interleaved; formatting uses five
fresh workers per case. Profiling perturbs execution and exclusive module times
are not complete pipeline-stage costs. Substantial grouping/object work in the
sampled formatter makes scanner-only speedup extrapolation particularly weak.

### Compatibility witnesses that constrain the design

- `SELECT 1;  SELECT 2;` parses to statement strings retaining the two spaces
  after the first semicolon. Split-then-reparse strips those spaces; five of
  seven bridge inputs show statement-text differences under that alternative.
- The prototype raises diagnostic `RuntimeError` for a lone surrogate, bytes,
  text stream, unsupported integer and customized default lexer, where the
  reference accepts supported inputs or gives its own error. Direct PyO3 `&str`
  extraction of a lone surrogate raises `UnicodeEncodeError`. A bytes call with
  `encoding='utf-8'` exposes the prototype's missing encoding parameter rather
  than the reference decoding error. Exact probes/outcomes are retained in #51.
- Reference `right_margin=20` on the recorded nonempty formatting input raises
  `NotImplementedError` with an empty message. Invalid options and grouping-limit
  witnesses must also retain their validation/error order and messages.
- #50's two xfails and one xpass are not successor success evidence. Approved
  Q73 requires explicit observed-output/error assertions in addition to retaining
  upstream marks and reporting adapted-suite outcomes separately.

## Functionality and gaps

| Surface | Reference functionality | Current foundation and missing work |
| --- | --- | --- |
| Splitting | `split(sql, encoding=None, strip_semicolon=False)` | Sole supported public operation; preserve its existing contract and evidence |
| Tokenization | `lexer.tokenize()`, configurable `Lexer`, hierarchical token types | Private native token comparison exists; supported public iteration and owned customization lifecycle are missing |
| Parsing | `parse()` returns a tuple of grouped statements; `parsestream()` yields statements | Scanner and splitter exist; grouped-object construction and public parsing are missing |
| Inspection | Statement type, identifiers, names/aliases, functions, traversal, offsets | Flat native kinds and byte spans do not implement this object API |
| Mutation | Child-list changes, insertion, grouping, parent links and identity | No corresponding supported mutable object model |
| Formatting | Case, comments, whitespace, operator spacing, reindentation, wrapping, source-code output | No formatter; depends on object/grouping and filter behavior |
| Extensions | Token preprocessors, statement mutation filters, output processors | No compatible owned processing pipeline |
| CLI | stdin/files, encoding, stdout/output file, in-place formatting, errors | No successor CLI; implement after formatting foundations |
| Maintenance | Failures, configurable grouping limits, resource regressions | Existing maintenance promise is split-only; expanded ownership is future work |

Parsing here means heuristic grouping, not SQL validation, semantic analysis,
query optimization, or a dialect-aware semantic AST.

### Inspection counts

The original AST/file inspection found 21 installed Python modules totaling 4,398 physical
lines, including comments and blanks. `sql.py` contains 23 classes (the mixin,
two base classes, and 20 specialized classes); the grouping pipeline applies
25 individual grouping passes plus the `group` entry point; `filters` explicitly
exports 13 filter classes. The initial assessment's "26 ordered passes" count
included the entry point; the pinned `group()` source lists 25 passes. These are
size indicators, not executable-SLOC measures or effort formulas.

The historical selected vendored upstream subset contains 120 `test_*` definitions and
22 parametrization decorators across five test modules. Definitions are not
collected-case counts, and no execution result follows from counting them.
The complete upstream suite also has dedicated parse, grouping, formatting,
CLI, and utility modules absent from that subset. The #50 complete-suite baseline
now supplies actual collected/executed counts, not successor coverage.

## Architectural drivers

1. **Mutable Python identity:** clients can retain a token object, mutate a child
   list, inspect its class, and navigate parent links. Equivalent reconstructed
   SQL does not establish these behaviors. Some reference attributes are cached
   and do not automatically refresh after mutation.
2. **Ordered heuristics:** group shape depends on token classification and the
   order of grouping passes, including malformed/incomplete SQL behavior.
3. **Filter contracts:** preprocessors transform token streams, statement filters
   mutate objects, and output filters transform results. Exact whitespace,
   option coercion, filter order, and per-stack state affect formatting.
4. **Customization:** lexer dictionaries, regex configuration, and filters are
   observable extension points. Supported customization may remain Python-only.
5. **Failures and resource behavior:** the reference's `right_margin` option
   reaches an unimplemented filter. Grouping has configurable depth/token
   limits. Preserve the adopted behavior unless an explicit divergence is agreed.
6. **Iterator semantics:** `parsestream()` yields statements, but reference text
   streams are read in full by the lexer. True bounded-memory input streaming
   is an additional feature, not implied by API parity.

### Reusable components

[src/lib.rs](../src/lib.rs), [characters.rs](../src/characters.rs), and
[delimiters.rs](../src/delimiters.rs) provide ordered scanning, source spans,
Unicode handling, delimiters, and token-driven splitting. The Python boundary
in [__init__.py](../python/fast_sqlparse/__init__.py) provides compatible input
handling, routing, and private diagnostics. The existing evidence harness has
exact lexical comparisons, provenance, routing checks, and reproducible regressions.

The parsing bridge must preserve tokens and statement boundaries rather than
split into strings and retokenize. A production interface remains unselected.
Native splitting currently avoids creating Python token objects; its speedups
cannot predict grouping or formatting performance.

The [Rust-port audit](sqlparse-rs-reuse-audit.md) and
[adoption plan](sqlparse-rs-adoption-plan.md) support curated evidence reuse, not
a wholesale engine transplant. Grouping/formatting code in that port has not
been established as a compatible replacement.

### Ownership and alternatives

Rust currently borrows UTF-8 source for scanning, keeps byte spans internally,
and returns owned kind/text strings through the diagnostic tokenizer. Python maps
kinds to reference canonical types, creates tokens, and retains Python strings.
This is not a zero-copy tree. A span-based interface would need source-lifetime,
UTF-8 slicing/character-offset and Python allocation design; the experiment does
not select or prove one. Preserve Python-owned mutable identity rather than
introduce a Rust-owned tree merely to avoid these intermediates.

| Alternative | Assessment |
| --- | --- |
| Owned Python baseline, selective Rust later | Recommended: strongest route to testable ownership and compatible mutation/extensions. New parse/format speedups are optional. |
| Ship the prototype bridge first | Rejected for production: shared upstream machinery, incomplete inputs/configuration, unproven owned behavior and higher sampled memory. |
| Continue upstream delegation indefinitely | Useful transition, fails the accepted whole-package independence/maintenance goal. |
| Split strings then reparse | Rejected as equivalent parsing: demonstrated loss of boundary whitespace and duplicated lexical work. |
| Rust-owned tree/grouping/filter replacement | Not selected: identity, direct lists, subclassing and custom filters add major unmeasured compatibility work. Requires a new architecture decision. |

## Approved scope and revised effort

The [amended inventory](issue-50-surface-inventory.md) and per-symbol
[decision tables](sqlparse-successor-decisions.md#issue-54-feasibility-amendment--2026-11-06)
resolve the inventoried callable helpers, grouping passes, module paths, data
reads, typing, export/version identity, CLI/hook naming and explicit internal
exclusions. Supported target scope is not currently delivered coverage. New
ambiguous discoveries still need individual maintainer decisions.

For one experienced engineer substantially full-time, the approved planning
envelope is **12–24 engineer-weeks for compatibility and independence**, with
optional acceleration separate. The [workstream breakdown and checkpoint](sqlparse-successor-plan.md#revised-effort-and-first-checkpoint)
total 11–21 weeks plus an explicit integration/investigation allowance. The
expanded direct-call surface, auditably adapted tests, coexistence/transition,
installed CLI/hook, no-upstream matrix and final performance revalidation drive
the revision. Adoption of a small source tree does not eliminate that work.

Historical alternative estimates were 1–3 weeks for delegation, 6–12 weeks for
owned Python, 3–6 months for a hybrid, and 6–12+ months for a native replacement.
They were discussed assumptions, not measurements, and are not additive. The
12–24-week envelope supersedes the owned-Python delivery estimate and separates
the hybrid's optional acceleration uncertainty. The Phase 0 1–2-week budget is
historical planning context, not measured effort or a deadline. Re-estimate at
the owned-foundation checkpoint; no prototype-to-production delivery rate is
established by these experiments.

The [implementation-sized slice graph](sqlparse-successor-plan.md#proposed-implementation-slices)
was published as implementation issues. It includes successor-targeted upstream
adaptation, owned state and split transition, whole-package independence,
formatting/CLI/hook, and final Linux and frozen split gates; S1–S15 are now
completed and #75/#76 are closed.

## Remaining gaps and maintainer confirmation

The maintainer confirmed Q1–Q94 and authorized this synthesis. The bounded
foundation checkpoint was authorized in #60; continuation through the staged
compatibility/runtime-independence roadmap was authorized in #65. These decisions
do not authorize optional acceleration. Later release/version choices, notice
placement and hook example revision remain execution decisions. Seek individual
scope approval for newly discovered ambiguous symbols or proposed behavior
corrections; none of the known quirks were approved for correction here.

At synthesis time, owned successor-targeted case counts/results, independent
installed artifacts, coexistence, no-upstream runtime, installed CLI/hook effects
and Linux interpreter outcomes were unestablished. S1–S15 reports now record
delivered evidence for those implementation stages. The final observed Linux
CPython 3.10–3.14 matrix is recorded in the S14 report; final-release split
performance and consolidated acceptance are in the S15 report. A production
parsing bridge and new parsing or formatting acceleration remain optional and
are not required for compatibility acceptance.

The S15 report records fresh final-release correctness and timing over all 12
frozen split batches: exact outputs and canonical tokens with actual native
routes, and a 27.265× equally weighted geometric mean. The maintainer accepted
the complete reduced-sampling run with its instability warnings retained.
[COMPATIBILITY.md](../COMPATIBILITY.md) and [BENCHMARKS.md](../BENCHMARKS.md)
record observed split coverage and measurements; the accepted full-successor
claim remains qualified as Linux-only.

Milestone 2 is Linux-only; deferred macOS/Windows successor work is #49 and does
not block that qualified claim. Milestone 1 retains its independent unchanged
cross-platform contract and its outstanding platform-evidence gap, as recorded
in the [Milestone 1 assessment](milestone-1-assessment.md). The conditional
successor recommendation does not close that gap.
