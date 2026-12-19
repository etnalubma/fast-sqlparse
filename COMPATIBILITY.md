# Compatibility

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

## Reading paths

The [successor specification](docs/sqlparse-successor-spec.md#compatibility-boundaries)
defines the public contract; [M3](docs/milestone-3-rust-migration.md#reading-paths)
defines the native migration. The evidence ledger below contains multiple dated
source/build checkpoints. Counts, routes and phrases such as "current" inside a
checkpoint describe that checkpoint, not a fresh test of this checkout.

**Stable 0.2.0:** the guarded formatter and grouping paths shipped. The
[stable production verification](docs/releasing.md#observed-stable-production-launch--2026-12-13-utc)
covers standard CPython 3.10–3.14 on Linux x86-64. Earlier "unreleased" entries
describe their dated checkpoints.

| Question | Read |
| --- | --- |
| `parsestream()` lexer continuation and lazy surrogate fallback | [Continuation and cursor routing](#parsestream-continuation-and-cursor-routing--2026-12-11) |
| Shared public-token and native-segmentation prototype | [Issue #113](#shared-token-pipeline-prototype) |
| Narrow formatter candidate acceptance | [Flat-SELECT candidate](#flat-select-formatter-candidate); fresh investment GO, production rollout separate |
| What behavior is required? | [Successor deliverables](docs/sqlparse-successor-spec.md#required-deliverables), assigned milestone contract |
| Grouping-kernel or predicate coverage | [Kernel and predicate matrix](#grouping-kernel-and-predicate-matrix) |
| Automatic 14-pass grouping rollout | [Repaired final source](#mutable-marker-final-acceptance--2026-12-05); verified Linux CPython 3.10–3.14, control variance accepted. Earlier records remain source-bound |
| Hybrid parsing and earlier candidate coverage | [Integrated hybrid parser](#integrated-hybrid-parser), [token delivery](#resumable-token-delivery), [other investigations](#earlier-parsing-and-grouping-investigations) |
| Successor installed integration and acceptance | [Recorded checkpoints](#successor-installed-integration-and-acceptance), [stage-specific reports](docs/README.md#assessments-and-retained-evidence) |
| Portable prerelease artifact rehearsal | [Issue #134](#portable-release-rehearsal--2026-12-06), [procedure and exact inventory](docs/releasing.md) |
| Split refactor or migration coverage | [Incremental split](#incremental-native-split--2026-12-08), [Rust refactor](#rust-complexity-refactor), [local split assessment](#milestone-1-local-split-assessment), [0.6.1 migration](#sqlparse-061-migration--2026-11-04) |
| What split routes and customization boundaries are described? | [Split routing](#current-routing-limitations), [Milestone 1 boundary](#accepted-completion-boundary) |
| How do I verify a change? | [Compatibility evidence skill](.agents/skills/sqlparse-compatibility-evidence/SKILL.md) |

## Current evidence

### `parsestream()` continuation and cursor routing — 2026-12-11

The public `parsestream()` path now resumes a changed owned lexer on the original
SQL string at the saved character offset. The regression changes `SQL_REGEX`
between yielded statements and classifies `+` with `(?<=foo)\+`; exact flattened
token types and values match `sqlparse==0.6.1`, including an input with multibyte
text before the continuation point. The observed route uses the native cursor for
the first statement and owned Python scanning after the lexer change.

Lone-surrogate inputs continue to select the owned route before cursor
construction, and `_parse_route()` reports that route. A candidate that deferred
this scan to native cursor construction was not retained after a repeated timing
capture exceeded the 5% baseline-control drift limit; see the local
[investment result](BENCHMARKS.md#local-cpython-312-candidate-benchmark-and-scan-experiment--2026-12-11).
The focused rebuilt-native command
`.venv/bin/python scripts/dev.py native-test tests/test_m3a_token_delivery.py -q`
passes **28 tests** on Linux x86-64 / CPython 3.13.15. These checks cover public
continuation and exact lazy fallback; they are local source checks, not a
cross-version acceptance matrix.

The downstream probe `benchmarks.django_sql_script` also passes when run on CPython
3.12.14 with Django 5.2.17 and sqlparse 0.6.1. Its three
fixed SQL scripts produce exact ordered split and `prepare_sql_script()` results;
the consumer's imported candidate receives **3 native split calls** and **8 owned
format calls**. The probe uses no database and is narrower than Django's full
backend suite. The rejected scan experiment and release-wheel benchmark workflow are
recorded separately in [BENCHMARKS](BENCHMARKS.md#local-cpython-312-candidate-benchmark-and-scan-experiment--2026-12-11).

### Incremental native split — 2026-12-08

Issue #7 streams scanner tokens into the native splitter. New differential
cases check whitespace-only tails, semicolon-only statements and line/block
comment attachment in both `strip_semicolon` modes, requiring native routing
and exact output against `sqlparse==0.6.1`. The three large scripts used in the
[RSS comparison](BENCHMARKS.md#issue-7-incremental-native-split--2026-12-08)
also passed exact split and native route checks in both modes.

`.venv/bin/python scripts/dev.py check` passed **17 Rust tests** and **1,583
Python tests**, including the fallback and tokenizer suites. Strict frozen
acceptance passed in both dev and release builds: **12/12 native batches**,
exact tokens and splits, zero fallback or routing errors. These are local
checkout results.

### SQL inspector HTML and grouping recovery — 2026-12-07

Issue #5 adds [`tests/test_sql_inspector_html.py`](tests/test_sql_inspector_html.py),
a consumer-style harness with no Django dependency. It compares complete
`FilterStack` runs against `sqlparse==0.6.1`. The test-only statement filter adds
a fixed display label; the serializer preserves that label and the recognized
aligned indentation markup while escaping ordinary SQL text. A 101-level SQL fixture
exercises the unchanged default depth limit of 100: both grouped runs raise
`SQLParseError`, then rendering the same input with grouping disabled produces
identical HTML. The default 10,000-token limit is also asserted unchanged.

Both checks ran locally in the Issue #5 working tree based on `8ab159e`, on
Linux x86-64 with CPython 3.13.15 and a rebuilt native `dev` extension.
`.venv/bin/python scripts/dev.py native-test tests/test_sql_inspector_html.py -q`
passes **2 tests** after rebuilding the checkout's native extension. Both the
normal HTML-rendering workflow and grouping-error recovery match the pinned
reference exactly; no production mismatch was demonstrated. The full
`.venv/bin/python scripts/dev.py check` also passes: Ruff, Rust formatting and
Clippy, **17 Rust tests**, keyword-table verification, **1,577 Python tests**, and
strict frozen split acceptance (**12/12 native**, zero token/split/routing gaps).

### Partial identifier completion flow — 2026-12-07

Issue #6 adds an independently written completion-style differential harness in
`tests/test_successor_grouping.py`. It drives each package's public `parse()`
through the single-`Identifier` check, name/qualifier lookup, unmatched double-
quote detection and append-one-quote reparse, using each package's own identifier
and token classes. Six fixtures pin exact outcomes and parse inputs against
`sqlparse==0.6.1`: qualified and quoted names, a dangling qualifier (`ledger_data.`),
an unfinished quoted name, an unfinished quoted member and a keyword with no
identifier. The dangling qualifier returns an identifier with no name; both
unfinished quote forms recover after one appended quote; the keyword returns no
identifier.

The rebuilt native-focused command
`.venv/bin/python scripts/dev.py native-test tests/test_successor_grouping.py -q`
passes **55 tests**. `_parse_route("parse", input)` reports the default **hybrid**
route with the **native resumable Rust cursor** for all original and retry inputs.
The full `.venv/bin/python scripts/dev.py check` passes Ruff, Rust formatting and
Clippy, **17 Rust tests**, keyword-table verification, **1,575 Python tests**, and
strict frozen split acceptance (**12/12 native**, zero token/split/routing gaps).
No production mismatch was found, so this issue required test and evidence changes
only. These are local results for this checkout, not installed-artifact or
cross-platform acceptance.

### Portable release rehearsal — 2026-12-06

Issue #134's local upload-free rehearsal on committed source `ac94fd967344cb7fea17f3c670bf68251bfdf11d`
builds five interpreter-specific manylinux_2_28 Linux x86-64 CPython 3.10–3.14
wheels and one `0.2.0rc1` sdist. Each wheel passes **1,008 tests, 2 xfailed,
1 xpassed** (1,011 selected, including the unchanged 540 adapted cases), strict
frozen split **12/12 native**, glibc 2.28 loading/activation, and host no-upstream/
coexistence API, native parsing/grouping/formatting and CLI/file-effect probes.
The sdist independently rebuilds/installs on 3.14 and passes the no-upstream probe.
Content/attribution and strict metadata/rendering audits pass for all six files.
The [runbook](docs/releasing.md#observed-local-rehearsal--2026-12-06-utc) records
exact hashes, commands, failures, retained local evidence and exclusions. This
source-bound local result does not attest hosted workflow execution, a future
merged source, new performance claims or additional platform support.

### Mutable-marker final acceptance — 2026-12-05

The separately approved [final-source window](docs/milestone-3-rust-migration.md#mutable-marker-final-outcome--2026-12-05)
closes the repair checkpoint's installed/timing/RSS gap. Candidate and final
default-enabled Linux x86-64 CPython **3.10–3.14** matrices each pass **928 tests,
2 xfailed, 1 xpassed** per version (931 selected), including all ten marker
regressions and the unchanged 540-case adapted **537/2/1** accounting. The full
local gate passes **1,520 Python tests**, **17 Rust tests**, static/generated checks
and strict frozen split **12/12 native**, with zero token/split/routing gaps.

Final installed tests use no candidate override. Ten no-upstream/coexistence
receipts verify actual default-native `parse`, `parsestream` and canonical custom
keyword calls against audited installed bytes. Every final wheel's runtime differs
from the measured candidate only in the enable bit; all native bytes are identical.
Customized in-place markers use owned execution, with exact reference trees and
parent links; restoring original entries restores actual native activation.

Final numerical, worker-quality and meaningful-RSS gates pass **with control
variance accepted under ADR 0005**, while the strict verdict remains **inconclusive**.
Fresh evidence is local under `reports/evidence/issue114-marker-guard-*`;
[the outcome](docs/milestone-3-rust-migration.md#mutable-marker-final-outcome--2026-12-05)
records exact identities, commands, retained failed build preparation and replay.
This verifies the unreleased #114 partial slice; native segmentation, the other
11 passes, supported public direct-pass native dispatch and full #97 remain incomplete.

### Mutable-marker guard repair — 2026-12-04

Issue #114 review confirmed that clearing `TypedLiteral.M_OPEN` in place left the
pristine guard true and produced a native `TypedLiteral` absent from the equally
customized reference tree. The guard now independently snapshots list-valued class
marker entries and checks their length and identity before native execution.
The existing nonbehavioral `__slotnames__` cache exclusion is preserved.

Ten regression cases cover clear, deletion, append, same-length replacement and
reordering through default-enabled public `parse` and `parsestream`. They assert
no native-cluster invocation while customized, exact reference tree shapes and
parent links, then restored native calls after restoring the original entries in
the original list. Focused rebuilt-native checks pass **202 tests**; the full
development gate passes **1,520 Python tests**, **17 Rust tests** and strict frozen
split **12/12 native**, with zero token/split/routing gaps. See the
[repair record](docs/milestone-3-rust-migration.md#mutable-marker-guard-repair--2026-12-04)
for exact commands and full-gate results.

This eligibility repair changes the accepted source boundary. The 2026-12-03
timing/RSS and five-version installed receipts below remain historical; they do
not establish final-source acceptance for this repair. Fresh installed and
timing/RSS acceptance remains pending a separately approved bounded protocol.

### Automatic 14-pass grouping — 2026-12-03

The [#114 final outcome](docs/milestone-3-rust-migration.md#issue-114-final-grouping-outcome--2026-12-03)
enables the existing corrected expression/identifier cluster (passes 10–23) in the
complete grouping pipeline. Python owns public construction/mutation, the other
11 passes and statement segmentation. Public direct-pass native dispatch remains
incomplete. Unsupported exact trees/subclasses, aliases/shared storage, custom
values/types/flags, customized grouping interfaces and nondefault limits use owned
execution before native mutation. Canonical custom keyword types remain eligible;
lazy configuration, malformed-input quirks and limit/errors are preserved.
Unexpected native failures propagate.

Final corrected-guard checks pass **1,510 Python tests**, **17 Rust tests** and strict
frozen native split **12/12**. Audited installed release wheels pass **918 tests,
2 xfailed, 1 xpassed** on each Linux x86-64 CPython 3.10–3.14 (921 selected, including all 540
adapted cases with unchanged 537/2/1 accounting). Independent behavioral assertions,
predicate/generated cases, recursive classes/shape, retained identities, parent
links, child-list mutation, navigation and subsequent mutation are covered.
Default-enabled public `parse`/`parsestream` and canonical custom-keyword calls have
actual native binding receipts; no-upstream and coexistence runs verify installed
Python/native bytes against the audited wheels.

The final-source timing/RSS gates pass **with control variance accepted under
ADR 0005**, not a passed control-stability gate. Final wheels differ from the
measured wheels only in the default enable bit; native bytes are identical on all
five versions. Final review's two dynamically consulted token-type members have
explicit reassignment guards/witnesses and separately approved fresh timing/RSS.
Evidence remains local under ignored `reports/evidence/issue114-guard2-*`; the
earlier first-build captures remain source-bound and unchanged.
This is an unreleased partial grouping slice, not complete native parsing or #97
acceptance; #112 remains historically inconclusive.

PR #107's raw captures are retained byte-for-byte in a private evidence
repository, pinned by the [compact index (restricted)](docs/evidence-access.md#historical-source-reports).
[Explicit retrieval](benchmarks/README.md#raw-evidence-storage) is optional;
normal correctness checks use local fixtures and frozen inputs. Archival
integrity is separate from command completion or compatibility acceptance.
These archive-backed results are **not independently verifiable by public
readers**; [restricted-evidence links](docs/evidence-access.md) describe scope,
not public access to the historical receipts.

### Flat-SELECT formatter candidate

The [new isolated window](docs/milestone-3-rust-migration.md#formatter-window-outcome-and-bounded-rollout--2026-11-25)
establishes investment GO for the corrected, restricted formatter on its recorded
source/release build. Preparation matches **39/39** frozen output/error/route
comparisons, with five primary cases native, **61 focused release tests**, and
strict native split **12/12**. Candidate-enabled adapted tests retain **537 passed,
2 xfailed, 1 xpassed**, but no eligible native binding calls; those counts are
compatibility evidence, not native coverage. Both complete timing captures verify
reference-output signatures and actual routes; fresh meaningful RSS also passes.

This candidate window alone is not final installed-artifact or general native
formatting acceptance.
Only the bounded flat-SELECT grammar and reindent/uppercase-keyword bundle qualify;
other options, unsupported SQL and supported custom configurations retain owned
execution. The [bounded rollout](docs/milestone-3-rust-migration.md#formatter-window-outcome-and-bounded-rollout--2026-11-25)
must verify final source/dispatch and Linux CPython 3.10–3.14 artifacts before ship
claims. The earlier #112 outcome and captures remain inconclusive and unchanged.

The subsequent [installed rollout checkpoint](docs/milestone-3-rust-migration.md#installed-rollout-checkpoint--2026-11-25)
verifies the guarded default dispatch on Linux CPython 3.10–3.14: **643 passed,
2 xfailed, 1 xpassed** per interpreter across 646 selected tests; strict native
split **12/12** on every version; no-upstream/coexistence and actual native
public/console/module/pre-commit receipts; and installed Python/native bytes
matching each audited wheel. The current development gate passes **1,444 Python
tests**, **17 Rust tests** and strict split **12/12**. Final-source timing/RSS and
final release claims remain pending; the prototype GO cannot substitute for them.

The [post-review final-source checkpoint](docs/milestone-3-rust-migration.md#final-source-readiness-after-review--2026-11-25)
closes a lexer-callback admission gap: six witnesses verify owned execution for
class/instance overrides of all three tokenization callbacks. The fresh gate
passes **1,450 Python tests**, **17 Rust tests** and strict split **12/12**. Refreshed
CPython 3.10–3.14 wheels each pass **649 tests, 2 xfailed, 1 xpassed** across 652
selected cases, with unchanged adapted accounting, strict split and actual native
public/CLI/hook activation receipts. Audited wheel bytes are retained. On the exact
audited CPython 3.13 native artifact, **39/39** frozen comparisons, **95 focused
tests** and strict split **12/12** pass. Final-source timing/RSS is prepared but
unstarted; neither installed correctness nor the earlier prototype GO substitutes
for that gate.

The subsequent [final-source outcome](docs/milestone-3-rust-migration.md#final-source-formatter-outcome--2026-11-25)
now passes that remaining timing/RSS gate on the exact audited artifact and guarded
dispatch. Both opposite-order captures preserve reference-output signatures,
actual routes, all original workload families and all quality/regression rules;
all 20 fresh RSS children have meaningful raised peaks and exact reference output.
The frozen [grammar/options/input boundary](docs/milestone-3-rust-migration.md#frozen-115-production-boundary)
is implemented with automatic public dispatch and applicable CLI/pre-commit
activation. Unsupported configurations or native grammar rejection retain owned
execution; unexpected native failures propagate. The code remains unreleased.
General formatting combinations/serialization and #97 completion remain open.

The [published #115 archive](docs/milestone-3-rust-migration.md#issue-115-evidence-publication--2026-11-25)
retains all original attempts and artifacts. Fresh remote retrieval and offline
verification pass for all 3,673 inventoried repository files; the restoration
helper verifies all 1,582 original files, including losslessly stored large logs.
The source index pins the full archive commit and manifest hash. Publication
adds durable retention, without changing measured identities or acceptance scope.

### Shared token-pipeline prototype

The [issue #113 investigation](docs/milestone-3-rust-migration.md#issue-113-outcome--2026-11-25-utc)
adds disabled, separately selectable public-token and statement-segmentation
prototypes. Tokenization checks exact canonical types/text and every-pull live
configuration. Parsing preserves the consumed lookahead token, full-source owned
continuation after live changes, recursive classes/shape, parents, retained
identity/lists, navigation and mutations. Shared/generated cases cover Unicode,
GO, comments/hints, procedural/malformed inputs, input handling, subclasses,
filters, lazy errors and resource limits. A shared native state correction now
preserves the reference's exact hint-comment membership after `BEGIN`, with both
parsing and native split witnesses.

Review additionally repaired the `BEGIN` transaction probe after parentheses,
preserved `Name` classifications for `TRAN`/`DISTRIBUTED` without closing a block,
and restricted statement-batch dispatch to the private factory source. A custom
filter's callable or noncallable `statements` metadata no longer bypasses token
segmentation, including with both prototype switches disabled. Regression witnesses
compare both public token entry points, parse/parsestream trees, and native split
in both semicolon modes against the pin. Focused rebuilt-native checks pass **447
tests**. Corrected-build Linux/CPython 3.13 verification passes **1,384 tests**,
**17 Rust tests** and strict frozen native split **12/12**. Segmentation-enabled
adapted plus focused checks pass **763 tests, 2 xfailed, 1 xpassed**. The adapted
suite with both new APIs enabled passes **537 tests, 2 xfailed, 1 xpassed**. Native scanning and
segmentation followed by Python-owned grouping/construction remains hybrid
parsing. The investigation is inconclusive on timing controls; neither API is
shipped or receives installed-artifact acceptance from these local results. The
pre-review timing/RSS evidence does not cover these runtime corrections. The
[commit-pinned archive (restricted)](docs/evidence-access.md#historical-source-reports) preserves all original
captures and the separate corrected-build receipt; fresh retrieval and offline
verification passed for its 2,059 inventoried files on 2026-11-25. Archival integrity
does not extend compatibility or performance acceptance.

### Grouping kernel and predicate matrix

The [latest kernel investigation](docs/milestone-3-rust-migration.md#extension-outcome--2026-11-18)
adds a disabled native 14-pass grouping computation over Python-owned objects.
On installed Linux CPython 3.10–3.14 wheels, the default suite reports **820
passed, 2 xfailed, 1 xpassed** per interpreter. A separate kernel-enabled capture
reports **645 passed, 2 xfailed, 1 xpassed** per interpreter, including all 540
adapted tests and 108 kernel checks. These cover exact trees, retained objects,
mutations, lazy lexer changes, resource errors, surrogate/dynamic token types,
malformed assignment slices and the existing generated cases. No-upstream and
coexistence probes observe actual kernel calls, then restore disabled dispatch.
The full local gate passes **1,061 Python tests** and strict split acceptance
12/12. The [receipts (restricted)](docs/evidence-access.md#pr-107) establish
finite compatibility for the recorded corrected build; timing quality and final
native processing coverage remain unresolved.

The [#108 differential matrix](tests/test_m3_grouping_predicate_matrix.py)
adds 59 selected-pass witnesses against the pinned reference operations. It
covers exact token identity and tuple membership, hierarchical ordering/number
membership, keyword-flag behavior, dotted-component negatives, and trigger,
previous and following predicates in the 14-pass cluster. Every supported
candidate witness asserts actual native selection and exact recursive trees;
unsupported token-type rejection is checked before mutation, followed by owned
fallback comparison. The public custom-keyword parse witness also observes a
native call. Focused rebuilt-native verification passes **171 tests**; the full
local gate passes **1,144 Python tests**, 17 Rust tests and strict split
acceptance **12/12**. This is local Linux/CPython 3.13 evidence only; the kernel
remains disabled and the matrix does not establish installed or performance
acceptance.

### Integrated hybrid parser

The [M3 follow-through](docs/milestone-3-rust-migration.md#integrated-follow-through--2026-11-17)
verifies the active hybrid parser in installed release wheels on Linux x86-64 /
CPython 3.10–3.14: **703 passed, 2 xfailed, 1 xpassed** per interpreter,
including all 540 adapted cases and 166 additional checks. Every version passes
no-upstream/coexistence probes and strict native split acceptance **12/12**;
installed Python/native bytes match the audited wheels. Public-call probes observe
native token delivery and live native-to-owned lazy continuation. The broader
grouping planner remains disabled after its no-go; Python still owns segmentation,
all grouping mutations and the public trees. The final local gate passes **944
tests**. This establishes bounded installed compatibility, not complete native SQL
processing or renewed integrated performance acceptance.

### Rust complexity refactor

The [Rust complexity refactor](docs/rust-complexity-refactor.md) preserves native
tokenization/splitting in the rebuilt local gate: 879 pytest cases, 17 Rust tests,
12/12 strict frozen batches, 2,048 extended exact-token checks, 4,096 extended
native split checks and 256 stable-configuration concurrent calls pass. Both
release scaling reports pass 160 paired output/route checks and 32 exact-token
comparisons. Mete 0.1.2 verifies CC ≤ 10 and cognitive complexity ≤ 15 across
all 159 reported Rust entries, including helpers and tests. This is local Linux /
CPython 3.12 evidence, not a broader platform or universal compatibility claim.

### Earlier parsing and grouping investigations

The [issue #77 parsing investigation](docs/issue-77-parsing-investigation.md)
retains an experimental native-token/owned-tree comparison and 262 selected
candidate-enabled tests. A separate witness shows that eagerly materializing
tokens changes lexer customization during lazy `parsestream()` iteration. The
eager prototype remains rejected and is not used by public parsing.

### Resumable token delivery

The [Milestone 3-A token-delivery investigation](docs/milestone-3-rust-migration.md#a-investigation-outcome--2026-11-17)
adds a separate resumable native cursor to public `parse()` and `parsestream()`
for exact `str` inputs with no encoding and the pristine default lexer. Native
stages are scanning and one-token delivery. Token-type mapping, statement
segmentation, grouping, and the mutable public trees remain Python-owned; this
is a verified **hybrid slice**, not complete native parsing. Non-string/stream
inputs, explicit encodings, lone surrogates and customized lexer configurations
use the owned route. Focused cursor checks passed 92 tests; the complete selected
parse/grouping differential passed 262 tests with the native route enabled. The
two release runs report wide ratios **0.741/0.759**, nested ratios
**0.754/0.787**, and **1.021–1.022** peak-RSS ratios on a 4.9 MB multi-statement
input. The integrated local gate passed 909 Python tests and strict native split
acceptance 12/12. These are local Linux/CPython 3.13 results, not installed-artifact
matrix acceptance; see the
[M3-A reports](BENCHMARKS.md#milestone-3-a-resumable-native-token-delivery--2026-11-17).

### Selected grouping pass and shared operation checks

The M3-C experiment exercised a private Rust `group_identifier_list` candidate
on existing Python-owned trees. The
[candidate preflight (restricted)](docs/evidence-access.md#historical-source-reports) matched
recursive classes, token types/values and parent links against sqlparse 0.6.1
for all 13 frozen timing cases; every selected statement used the native candidate
pass. Direct-pass identity, navigation, mutation, custom-filter,
subclass-fallback, resource-limit and lazy-iteration witnesses passed in the
focused suite. The candidate is disabled by default and was parked after failing
the complete-call performance gate. Public `parse()` remains Python-owned; native
execution of this one pass is not a native parsing claim.

The initial [Milestone 3-D complete-operation check (restricted)](docs/evidence-access.md#historical-source-reports)
compares 19 inputs through owned `parse()` and `parsestream()`, and 43 formatting
case/bundle combinations, with sqlparse 0.6.1. Owned outputs, recursive tree
structure, parent links and mutation probes match; the candidate format and
selected static eager-token parse checks also match their applicable expectations.
The report separately detects the known lazy-configuration mismatch and records
hybrid versus owned stages. It is Linux/CPython 3.13.15 local correctness/routing
evidence, not native parsing or formatting performance acceptance. A separate
[large-input parse memory report (restricted)](docs/evidence-access.md#historical-source-reports)
also confirms exact recursive results and parent links for the reused multi/wide
memory probes; its development-build RSS ratios are diagnostic only.

The issue #78 focused phrase-prefix differential covers overlapping ordered
phrases, ASCII case, special Unicode folds, adjacent identifiers and punctuation,
and numeric prefixes. It compares exact native tokens and both split modes with
sqlparse 0.6.1 and verifies native routing. The candidate was not retained; see
the [investigation](BENCHMARKS.md#issue-78-ordered-native-word-prefix-investigation--2026-11-12).

### Successor installed integration and acceptance

The [S14 Linux CPython matrix report](docs/successor-s14-linux-matrix.md)
records release-wheel tests on Linux x86-64 for CPython 3.10.21–3.14.4. All five
versions passed the 540-case adapted upstream suite (537 passed, 2 xfailed,
1 xpassed), installed no-upstream checks, coexistence smoke, installed hook/file
effects and wheel attribution audit. Additional direct API and resource checks
passed on the reported interpreter. This demonstrates the Linux matrix for the
recorded source revision; it does not establish macOS/Windows support or close
Milestone 1's independent platform gate.

The [S15 final acceptance report](docs/successor-s15-acceptance.md) records the
Linux-only Milestone 2 exit: all agreed successor stages and the interpreter
matrix are complete, strict frozen split correctness passes 12/12 cases, and the
complete reduced-sampling release timing aggregate is **27.265×**. The maintainer
accepted that measurement with its pyperf instability warnings retained. This
does not change Milestone 1's separate platform acceptance gap.

The [S13 independence report](docs/successor-s13-independence.md) records
independent wheel and sdist installations, runtime surface probes and hook use
without upstream on Linux/CPython 3.14.4, plus a separate both-installed isolation
check. Its review follow-up adds direct grouping-pass, helper, subclass-seam and
CLI file/encoding witnesses to both no-upstream artifact probes. The oracle is a
development dependency only. The later S14 report extends observed runtime
independence through CPython 3.10–3.14.

The [S12 pre-commit report](docs/successor-s12-pre-commit.md) records a clean
consumer installation from the repository hook and SQL file-effect checks on
Linux/CPython 3.13, plus earlier local-hook checks on CPython 3.14.

The [S11 CLI report](docs/successor-s11-cli.md) records both installed command
entry points and callable CLI APIs, 25 adapted CLI cases, file-effect tests and
a subprocess origin negative control against a Linux/CPython 3.13 release wheel.
No-upstream installation and the wider interpreter matrix remain later work.

The [S10 split transition](docs/successor-s10-split-transition.md) switches
`split()` to owned lexer configuration and fallback in version `0.2.0`, while
ordinary default strings retain native dispatch. The pinned sqlparse 0.6.1
package remained the behavioral oracle and a runtime dependency at that stage.
The report records the pre-switch artifact, current route/isolation evidence,
and the final-release performance and platform gaps.

The [S6 parsing/grouping report](docs/successor-s6-parsing-grouping.md) records
owned `parse()`/`parsestream()`, mutable grouped trees and 25 direct grouping
passes. On Linux/CPython 3.13, 188 adapted upstream grouping/parse tests, 70
selected adapted regression tests, two adapted nested-resource tests, and 74
focused owned tests pass, including structural differential samples, direct-pass
comparisons, `_pprint_tree` and grouping-limit behavior. This is stage-scoped evidence, not full
successor acceptance or a complete adapted-suite run; see the report for exact
coverage and remaining gaps.

The [S9 owned split report](docs/successor-s9-owned-split.md) records private
execution of the complete owned lexer-to-statement fallback chain and exact
sqlparse 0.6.1 comparisons across input, encoding, stream, semicolon-option,
lexer-isolation, and recursion-error cases. These are historical private-path
results before S10 and are not native execution evidence.

The [S8 formatting follow-up](docs/successor-s8-formatting.md) records owned
grouped and reindent filters, the adapted formatting and regression outcomes,
helper and Q73 checks, and bounded resource diagnostics. The earlier
[S7 report](docs/successor-s7-formatting.md) covers lexical formatting and
serialization. No formatter acceleration or broad platform claim is made.

The [S5 owned statement-pipeline report](docs/successor-s5-statement-pipeline.md)
records 25 installed-wheel tests for owned token-preserving statement
segmentation and filter-stack execution, including targeted custom-filter
differentials against sqlparse 0.6.1. A separate adapted public-split selection
passed 26 cases in both checkout and installed-wheel environments; those results
confirm the existing split boundary is preserved and are not owned-splitter
execution evidence. Public parse/parsestream and grouping are now covered by the
S6 report above; the S5 evidence remains scoped to its ungrouped pipeline.

The [S3 lexer report](docs/successor-s3-lexer.md) records successor-owned
configurable tokenization: 26 adapted upstream cases and 14 direct differential
tests passed against an installed wheel on Linux/CPython 3.12.14. At that stage
split followed upstream lexer state; the rebuilt strict frozen gate passed 12/12
native batches. This is not full successor or platform
acceptance, and does not measure tokenization performance.
The first-call dispatch regression described in that report now detects an
upstream default-keyword mutation made before or after package import, preserving
reference output and fallback routing until the upstream value is restored.

The [S2 owned-foundation report](docs/successor-s2-foundation.md) records 21
passing adapted sqlparse 0.6.1 cases and additional direct differentials for
owned token types, tree objects, exceptions and utilities on Linux/CPython
3.12.14. Forty S2-associated name/alias cases await the later `parse()` API;
the same seam is exercised with manually constructed owned trees. This is not
full successor or platform acceptance.

The [issue #51 parsing bridge experiment](docs/parsing-bridge-feasibility.md)
compared seven reference-backed Python trees and records explicit unsupported
input/customization witnesses. It does not add a public parse API or establish
successor coverage.

The [issue #50 full upstream-suite inventory](docs/issue-50-surface-inventory.md)
records a reference-only sqlparse 0.6.1 baseline: 540 cases executed, with
537 passes, two expected failures, and one unexpected pass on Linux/CPython
3.12. This is not a successor-targeted run or additional evidence of
fast-sqlparse compatibility.

### Milestone 1 local split assessment

The [issue #21 final local assessment](docs/milestone-1-assessment.md) against
sqlparse 0.6.1 passed the 12/12 strict frozen batches with exact token/split
results and all cases natively routed. It also passed 452 bounded split checks
(448 native, 4 intended fallback), 2,048 extended token checks, 4,096 native
extended splits and 256 stable-configuration concurrent calls. A clean release
wheel smoke passed on Linux x86-64 / CPython 3.12.14. This is finite local
evidence; other platform combinations remain unobserved.

### sqlparse 0.6.1 migration — 2026-11-04

The adopted behavioral reference is **`sqlparse==0.6.1`**. At the time of this
historical assessment it was also the runtime fallback. On local
CPython 3.12.14 / Linux x86-64, the release build matches **12/12 frozen batch**
token streams and public split outputs, all native. Independent old/new comparison
of **2,286 case observations / 4,572 split comparisons** found **zero** reference,
public-output or attempted native-token differences. The case observations include
overlapping bounded/extended generated samples; they are not a unique-input count.

Bounded verification passes **448 native + 4 fallback split checks** across 226
case IDs in both stripping modes, with **221 exact token checks / 2 fallback token
exclusions** across 223 distinct inputs. Extended verification passes **2,048
exact token checks**, **4,096 native split checks**, **256 native concurrent calls**
under stable configuration and **4 fallback compatibility checks**. These
denominators describe separate checks rather than additive unique-input coverage.

See [migration evidence and reproduction](docs/sqlparse-0.6.1-migration.md) and
[maintenance scope](MAINTENANCE.md). Old evidence below keeps its 0.6.0 identity;
it is not a fresh platform or performance result.

### Historical issue #15 evidence (sqlparse 0.6.0)

On the current CPython 3.12 checkout, the issue #15 development build matches
**12/12 frozen batch** token streams and public split outputs, all with native
routing. All **448/448** bounded verification inputs match canonical tokens and
public splits and execute natively. The 448 cases represent 224 SQL inputs under
both stripping modes. This bounded evidence is not a universal compatibility
claim.

Reproduce with `python scripts/dev.py native-test`, `uv run --locked --no-sync
python -m benchmarks.acceptance strict`, and `uv run --locked --no-sync python -m
benchmarks.acceptance baseline`. The strict command is a required correctness gate
in `scripts/dev.py check`. The baseline reports actual routes per case. Routing
eligibility and native splitting share the same Rust token spans; the diagnostic
tokenizer is not materialized on public split calls.

The adversarial balanced input `"%(" * n + ")" * n` now scales approximately
linearly: local release medians were 0.027 seconds for 96 KB, 0.053 seconds for
192 KB, and 0.206 seconds for 768 KB. The reviewed implementation took about
2.9 seconds at 192 KB. Measurements include public dispatch and are bounded
local diagnostics, not cross-platform performance guarantees.

### Historical frozen evidence

The 2026-11-01 [initial frozen acceptance baseline](benchmarks/acceptance-data/README.md)
extends the historical assessment below. All 12 batch public split results match
sqlparse 0.6.0, with **8 native / 4 fallback routes** and **8 exact / 4 mismatching
native token streams**. The 448 bounded verification calls (224 case IDs × both
stripping modes) have **448 exact public splits**, **226 native / 222 fallback
routes**, and **182 exact / 266 mismatching token comparisons**. No token was
unavailable in this release-extension run. These are separate evidence counts;
fallback success does not establish native equivalence.

The saved baseline includes upstream source/function provenance, complete small
inputs, fixed generated seeds, exact first differences, and mismatch counts.
Deletion-minimal token witnesses are retained as diagnostic data. Strict native
acceptance deliberately fails six batch cases, including native subquery splits
whose `IN` token classification differs. Existing required checks retain exact
public split assertions; known token/routing gaps are explicit non-gating
diagnostics, not blanket skips or expected-failure assertions.

The reference and runtime dependency for this historical assessment was
`sqlparse==0.6.0`. The supported public operation remains
`split(sql, encoding=None, strip_semicolon=False)`.

The 2026-10-31 local assessment on CPython 3.12.14/Linux ran `.venv/bin/python -B -m pytest -p no:cacheprovider`: **43 passed**, with no failures or skips. Ruff also passed. These are local results, not evidence that the configured cross-platform CI matrix passed.

| Boundary | Evidence | Meaning |
| --- | --- | --- |
| Main public split corpus | 21/21 matched | 9 native-routed and 12 reference-routed cases |
| Native subset of that corpus | 9/9 matched | Limited direct splitting evidence |
| Fallback subset of that corpus | 12/12 matched | Reference fallback, not native equivalence |
| Private native tokenizer | 15/15 matched | Complete ordered canonical token types and exact values |
| Additional stripping examples | 2/2 passed | One simple script with stripping disabled/enabled |

The remaining tests cover input handling, backend selection, and customization scenarios. Passing the full suite is not a universal compatibility claim.

## Public input and customization contract (issue #8)

On CPython 3.12.14/Linux with the extension built, `uv run pytest` passed **76 tests**.
The issue-specific cases compare public split results or exception type/message with
sqlparse 0.6.0 for positional/keyword binding, option truthiness/evaluation, bytes and
decoding, text streams, unsupported objects, embedded NUL, and lone surrogates. They
also assert reference routing for supported lexer customization and same-size keyword
value changes, followed by native routing after default restoration. The compact
regression set is in `tests/test_split.py`; this is bounded evidence, not universal
compatibility. Commands run: `uv run pytest`, `uv run ruff check python tests`, and
`cargo test --locked` (0 Rust unit/doc tests were defined at that time).

## Rust unit tests

The Rust crate now has 17 focused unit tests for numeric forms and boundaries,
Unicode decimal digits, escaped/doubled quotes, terminated and unterminated
delimiters, scanner token precedence and comment handling, and statement-splitting
state including nested/malformed blocks and transaction boundaries. These exercise
private native implementation helpers; Python differential and acceptance tests
remain the compatibility authority.
Verify with `cargo test --locked`.

## Current routing limitations

Scope: native splitting. Parsing and formatting have separate eligibility and
processing boundaries in [M3](docs/milestone-3-rust-migration.md#reading-paths).

### Ordinary-recognition review fixes

The Python extension initializes immutable native `\w` and `\d` ranges from
the running interpreter once at module import. Token recognition then uses
native lookups only, preserving the reference runtime's Unicode semantics on
Python 3.10, 3.12, and 3.14. Initialization performs a bounded full-code-point
scan; it is not repeated per SQL input. No Python callback or Python token object
is used by the scanner.

Numeric recognition shares ordered hexadecimal, exponent, decimal, and integer
rules across all prefixes. Complete dollar placeholders, including `$1GO`,
preserve statement boundaries. Comparison and arithmetic operators use separate
reference character classes. Malformed percent placeholders no longer repeatedly
search the remaining input. Regression tests cover these cases and exercise the
running interpreter's entire decimal-digit set. These changes do not establish
complete native coverage of the deferred families listed below.

The wrapper falls back for a missing extension, non-string inputs, lone surrogates, and non-default lexer snapshots. There are no SQL-content eligibility exclusions: malformed and unbalanced delimiters, Unicode whitespace, comment markers, quote/tag contents, procedural words, and GO tokens are handled natively. These observed cases and the finite corpus below do not establish universal compatibility.

Rust follows the reference splitter's statement emission/reset timing, including token-hierarchy-sensitive whitespace/comment consumption and trailing semicolon filtering. Comment, hint, mixed-line-ending, quoted-marker, malformed ordinary, procedural, transaction, and GO cases execute natively in the issue-specific matrix. Broader compatibility beyond the recorded corpus remains verification work.

The migration rechecks the existing input/error/customization suite, pathological
samples and stable-configuration concurrency. Broader platform and final milestone
evidence remain verification work in the completion plan.

## Accepted completion boundary

Scope: the split-only Milestone 1 contract and its original evidence boundary.
The [successor contract](docs/sqlparse-successor-spec.md) separately covers parsing,
grouping, formatting and the public tokenizer; [S15](docs/successor-s15-acceptance.md)
records Milestone 2's accepted Linux result.

The [completion specification](docs/milestone-1-completion-spec.md) requires native routing for all ordinary UTF-8-representable strings under the default lexer, including malformed SQL. SQL-content exclusions will be removed incrementally after exact token, split, and routing checks. Remaining content exclusions mean incomplete native coverage.

Compatibility fallback remains part of the intended contract for reference-supported non-string inputs, lone-surrogate strings, and custom lexer configurations. Supported customization includes `clear`, `set_SQL_REGEX`, `add_keywords`, `default_initialization`, and same-size registered keyword-value mutations. Concurrent configuration mutation, arbitrary monkeypatching, and direct replacement of private lexer attributes are outside the guarantee.

Parsing, grouping, formatting, ASTs, and a public tokenizer iterator remain out of scope. No complete compatibility or full-workload 3× acceptance claim is made from the current evidence.
