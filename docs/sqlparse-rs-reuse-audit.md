# sqlparse-rs reuse audit

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Date: 2026-11-02. **Status: completed investigation; adoption direction accepted
in the companion plan after interview.**

Follow-up: adoption interviews are recorded in the
[decision and implementation plan](sqlparse-rs-adoption-plan.md), and a compact
[reproduction bundle](../benchmarks/research/sqlparse-rs/README.md) is retained.
The historical baseline findings below are unchanged; the local report-destination
path was omitted from this rendering during the 2026-12-06 disclosure cleanup.
Later PR #28 completed comment
handling after this baseline; see the plan's current-state correction before
treating historical comment failures as outstanding implementation work.

## Executive finding

The audited Rust project is useful as a source of regression inputs and as a
historical implementation reference. It is **not a compatible replacement** for
the current tokenizer or statement splitter. Even feeding Python's exact tokens
to its unchanged splitter leaves observable differences. Its own passing suite
does not establish Python sqlparse 0.6.0 compatibility.

The highest-value proposed work is to preserve useful witnesses in the existing
differential harness, then finish the existing native splitter against Python's
reference state machine. Wholesale dependency adoption, replacing the lexer with
the Rust port, or transplanting its splitter unchanged are rejected by this
audit's evidence. These are recommendations for discussion, not adoption decisions.

This audit's oracle is **Python `sqlparse==0.6.0`**, including its quirks, token
boundaries/types/values, output ordering, and both semicolon modes. Native routing
is a separate requirement. Public equality obtained through fallback does not
establish native equivalence. The original workspace also contains the accepted
[future 0.6.1 migration specification](sqlparse-0.6.1-compatibility-spec.md); none
of the results below is relabeled as 0.6.1 evidence.

Only this report was added to the original workspace. Experiments live under
`/path/to/work`; no production code, dependencies, tests, licenses, or ADRs were
changed. Next step: **grill-with-docs before deciding adoption or implementation**.

## 1. Identity, checkout and evidence provenance

| Item | Verified identity |
| --- | --- |
| Rust upstream | [`xxf098/sqlparse`](https://github.com/xxf098/sqlparse), not `sqlparser-rs`; package `sqlparse` 0.3.3 |
| Upstream clone | `/path/to/work/sqlparse-rs-audit`, clean tracked checkout at `d0f12f2b4f72db1ad830d80c8508dffa9d5ad763` |
| Upstream last commit at pin | 2022-07-26, `add badge`; this establishes the audited revision's date, not a claim about today's remote maintenance |
| fast-sqlparse baseline | `/path/to/work/fast-sqlparse-audit`, clean tracked checkout at `05415dd36aace218b6d24630c6469686cd538d48` |
| Original report destination | Local checkout (machine-specific path omitted), HEAD `06a4a1af927b6e6f3263e39cc793560faf3204e2` at inspection; pre-existing untracked `.opencode/` retained |
| Python reference source | [`andialbrecht/sqlparse@2f40da99b50d81135aecf96f6b08fcfa338a96de`](https://github.com/andialbrecht/sqlparse/tree/2f40da99b50d81135aecf96f6b08fcfa338a96de), 0.6.0 |
| Runtime imports | baseline's `python/fast_sqlparse/__init__.py`, its local `_native.cpython-312-x86_64-linux-gnu.so`, and baseline `.venv/.../sqlparse/__init__.py` version 0.6.0 |

The baseline was checked rather than assumed from its folder name. Its native
extension and `src/lib.rs` SHA-256 match the prior approved baseline artifact:

```text
src/lib.rs: e655a27e8cafd2e7efef89ecf18c601de81ecb1d1512a701a42978fbff70f9ce
extension:  4102cf002385d310eeb556421c4873e1a6f3b7e2d44d5f55ffe239b0f3ec884c
```

This confirms reuse of that exact recorded extension; its original build profile
was recorded as `unknown`. It is not a fresh-build provenance claim. The source
hash in that artifact covers `src/lib.rs`, not every Rust source file; clean Git
identity supplies the broader source pin.

Toolchain: Linux x86_64, CPython 3.12.14 (Clang 22.1.3), pytest 9.2.0,
`rustc 1.99.1 (58cf8f9c3 2026-10-13)`,
`cargo 1.99.1 (5f94df478 2026-08-27)`, uv 0.12.5.
Upstream uses edition 2021, `regex = "1"`, dev dependency `criterion = "0.3"`
([manifest, lines 1–24][u-cargo]). No MSRV is declared there.

Lock SHA-256 values used locally:

```text
upstream Cargo.lock: 6fee3da9809c150d308a7d954915a85ef6ace740c332e3d85f02296f5313feae
baseline Cargo.lock: 0f19c0f78c63d1f52add5b6956cfaaa731059c5295f6a6636dddec928ddcc911
harness Cargo.lock:  7bee247c0f71b213c101260fe2d0a5a2dedec8a44e4226286fcc1824602ac935
```

Upstream's lock is local/ignored, not tracked at the upstream revision. Thus
`cargo test --locked` here pins this resolved local graph, not an upstream-shipped
lockfile. The harness depends on the absolute-path upstream clone and pins
`serde_json = "=1.0.154"`.

## 2. Source architecture and complete module reuse matrix

All 15 upstream `src/**/*.rs` modules were inspected. Paths and line ranges below
refer to the immutable upstream commit, not to the original workspace.

Flow:

```text
Parser -> FilterStack(regs, trie, persistent StatementSplitter)
       -> tokenize_internal -> optional splitting -> optional grouping
Formatter -> same machinery + token/statement/token-list/post filters
```

The no-grouping path is available through `Parser::parse_no_grouping` and
`parse_multi_no_grouping`; it avoids the grouping/formatting behavior that is
outside this project's split-only public scope ([API, lines 52–108][u-lib]).

| Module | Architecture / review evidence | Proposed reuse disposition |
| --- | --- | --- |
| [`src/lib.rs`][u-lib] | Lines 37–50 declare/re-export modules. Parser owns a FilterStack, lines 52–87; Formatter builds/mutates filters, lines 110–159. `format` warns against repeated use, line 128. | Use the no-grouping API only for isolated comparisons. Do not adopt the public object model or formatting API. |
| [`src/lexer.rs`][u-lexer] | Token owns `String value`, nested TokenList, and separate normalized String, lines 5–40; alias/name helpers, lines 85–140. Ordered regex scan with capture/backward/shortest/trie branches, lines 148–208. | Reject scanner transplant. Preserve bug witnesses. Existing span-oriented native tokens avoid requiring these owned trees for splitting. |
| [`src/keywords.rs`][u-keywords] | RegexToken configuration, lines 6–79; rule list 82–145; handwritten match classification 149–209 plus separate arrays/trie initialization 211–275. | Do not copy tables as the 0.6.0 oracle. Existing generated Python-derived data is a better authority. Useful rule-order comparison material only. |
| [`src/tokens.rs`][u-tokens] | Flat enum mixes lexical categories and grouped node types, lines 3–62. Has Error but lacks KeywordDCL; no Python token-parent containment model. | Keep current canonical Python mapping. Any experimental adapter must account for category differences explicitly. |
| [`src/trie.rs`][u-trie] | HashMap-per-node character trie, lines 4–58; terminal lookup 61–83; token matcher and ASCII-ish name recognizer 110–144. Character enumeration positions can later be used as byte offsets by lexer. | Conceptual lookup candidate only, after a measured need. Reject this scanner/trie combination unchanged. |
| [`src/engine/mod.rs`][u-engine] | Six-line module/re-export wiring. | No independent algorithm to reuse. |
| [`src/engine/filter_stack.rs`][u-stack] | Compiles regexes/builds trie at construction, lines 21–30. Tokenizes then splits with an owned persistent splitter, lines 42–45; mutable formatting pipeline, lines 49–71. | Construction reuse is a design idea, but persistent split state leaks across calls. Prefer per-call mutable state with independently reusable immutable lexical data. |
| [`src/engine/splitter.rs`][u-splitter] | Five Cell state fields, lines 8–14; CREATE/DECLARE/BEGIN depth transitions 38–76; delayed whitespace/comment emission and final tail 79–100. | Highest algorithmic relevance, but reject unchanged transplant: proven transition, tail and lifecycle differences. Small emission pattern may inform a new reference-checked implementation. |
| [`src/engine/grouping.rs`][u-grouping] | TokenList navigation 53–138; clones/splices groups 140–152; group passes 238–644; recursive matching 674–760. Handles aliases, expressions, parentheses, functions, CASE, identifiers and VALUES. | No production reuse for split/tokenizer objective. Selected SQL inputs can test lexical preservation without importing grouping expectations. |
| [`src/formatter.rs`][u-formatter] | Options 10–40; option mutation/minimum width 60–71; pushes filters onto existing stack 75–126; right_margin TODO line 123. | Exclude from current product work. Passing its tests does not extend the compatibility contract to format. |
| [`src/filters/mod.rs`][u-filters] | Filter/StmtFilter/TokenListFilter traits 12–24; keyword layout navigation 26–54. | No required split implementation seam. Retain only as architecture reference. |
| [`src/filters/tokens.rs`][u-filter-tokens] | Case conversion strategy 5–18; keyword and identifier mutation 32–69. | Exclude transformations from exact tokenizer/split behavior. |
| [`src/filters/others.rs`][u-others] | Comment replacement 6–70; recursive whitespace stripping 73–143; operator spacing 145–185; stripping before newline 189–234. | Do not use formatting comment stripping to solve split comment attachment; they are different observable operations. Inputs may be useful. |
| [`src/filters/reindent.rs`][u-reindent] | Mutable indent/offset/previous SQL state 5–18; recursive dispatch 120–129; identifier/CASE/VALUES processing 175–335; accumulated prior SQL 337–351. | Out of scope. Owned strings, recursive mutation and indexed assumptions need separate review if formatting is ever proposed. |
| [`src/filters/aligned_indent.rs`][u-aligned] | Mutable layout state 5–12; keyword alignment 43–60; parenthesis/list/CASE recursion 63–155. | Out of scope; no justification for adding it to the splitter dependency graph. |

### Rust-specific integration findings

- The relevant code uses safe Rust, but safe indexing can panic: `&sql[i..]`
  with `i = index.saturating_sub(backward)`, lexer lines 155–156; transformed
  uppercase text positions reused to slice original text, lines 166–192. Unicode
  length/boundary assumptions are not valid for all input strings.
- On an unrecognized character the lexer **breaks and returns the accepted
  prefix**, lines 202–204; it does not emit the Error variant and continue.
- Each flat Token owns both its value and normalization plus a children vector.
  Suffix lowercasing in the rule loop and repeated string construction are visible
  allocation/work candidates, not measured bottlenecks or measured speedups.
- `Cell` state permits mutation through `&self`; it does not make parser calls
  stateless or concurrent-safe. Moving a Parser into a shared cache would require
  a deliberate lifecycle/concurrency design. No such production change is proposed.
- Grouping's cloned trees, recursive operations and formatting assumptions are
  avoidable dependencies for a splitter. No grouping/formatter fuzzing, resource
  bound proof, Miri run, or full Python API conformance is claimed by this audit.
- Upstream `cargo test` reports an unused re-export at engine/mod.rs:6 and an
  ineffective `drop(&mut Token)` at grouping.rs:739. They are warnings, not test
  failures. There is no need to fix upstream during this audit.

## 3. Executed checks and reused experiments

The complete prior experiments were retained. They were not inferred from task
completion messages. `results-approved-canonical.json` was parsed and a fresh run
compared **equal as the entire JSON object**, including rows, witnesses, inventory
and repeated-call sequences. The unchanged splitter probe was independently fed
the exact reference tokens again, and all saved outputs/expectations reproduced.

Commands executed on this finish pass (working directory explicitly indicated):

```bash
# /path/to/work/sqlparse-rs-audit
git status --short --branch
git rev-parse HEAD
git remote -v
cargo test --locked

# /path/to/work/sqlparse-reuse-harness
rustc --version
cargo --version
uv --version
cargo build --release --locked

# /path/to/work/fast-sqlparse-audit
uv run python -c "import sys,sqlparse,fast_sqlparse,pytest; print(sys.version); print(sqlparse.__version__, sqlparse.__file__); print(fast_sqlparse.__file__); print(fast_sqlparse._native.__file__); print('pytest',pytest.__version__)"
uv run pytest -q
uv run python /path/to/work/sqlparse-reuse-harness/audit.py results-final-validation.json
uv run python /path/to/work/sqlparse-reuse-harness/validate_final.py
uv run python -m benchmarks.acceptance check
uv run python -m benchmarks.acceptance baseline --output /path/to/work/fast-audit-final-baseline.json
uv run python /path/to/work/sqlparse-reuse-harness/frozen.py frozen-final-validation.json
uv run python /path/to/work/sqlparse-reuse-harness/validate_frozen_tail.py
uv run python /path/to/work/sqlparse-reuse-harness/summarize_final.py
```

`cargo test --locked`: **187 ordinary Rust tests + 1 doctest passed**:
39 module/unit, 33 format, 55 grouping, 22 parse, 18 regressions, 11 split,
9 tokenize. Some unit tests only print output or timings (e.g. lib.rs:167–194),
and several integration assertions only count statements/tokens; a passing
count can conceal lost text. Particularly, split.rs:52–65 checks one dollar-body
statement while its full round-trip assertion is commented out.

Baseline `uv run pytest -q`: **492 passed**. Acceptance integrity check verified
all 12 frozen inputs, exact reference outputs, and pinned source inventory.
All 27 inventoried Python source/fixture/license files also passed the independent
SHA-256 checks in `validate_final.py`.

### 3.1 Small-input differential results

| Family | Inputs | Split mode comparisons | Upstream exact flat tokens | Upstream token round-trip | Upstream panic / timeout | Upstream adapted split equal | Baseline public split equal | Baseline direct native split equal |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Existing verification | 224 | 448 | 137 | 171 | 23 / 0 | 297 | 448 | 426 |
| Source-derived edge probes | 35 | 70 | 15 | 24 | 3 / 0 | 32 | 70 | 64 |
| Extracted Rust-test literals | 288 | 576 | 272 | 285 | 0 / 0 | 568 | 576 | 574 |

Baseline native tokenization matched Python for **all 547 case rows**. Rows across
families can duplicate inputs; 547 is not a claim of 547 unique SQL strings.
Routing per two-mode family: verification **226 native / 222 reference**, edges
**46 / 24**, Rust literals **442 / 134**. Every observed mismatch is retained in
the JSON with the exact SQL, both modes, oracle, upstream output, direct native
output and actual public backend.

The baseline's [Python wrapper:60–107][f-api] supplies call-scoped routing and
conservative guards; its [private tokenizer:119–159][f-api] maps canonical types.
The existing [native splitter:601–768][f-native] already has span-based output,
block-stack and GO handling, but its observed direct-call failures show that
those mechanisms are not yet complete. The comparison corpus comes from the
baseline's [verification selection/extraction:24–193][f-verification], rather
than from treating every original parse/format assertion as a split requirement.

Method: `audit.py:24–57` spawns the release adapter with a 10-second per-input
timeout. Each ordinary case constructs a fresh Parser. It calls
`parse_no_grouping` for tokens and `parse_multi_no_grouping` for statements,
concatenating token values. Rust token enum debug names are mapped to Python's
flat category names; equality still requires exact category and value, not just
a common parent type. DCL has no upstream equivalent and consequently fails exact
token equality where present. Public strip/semicolon finishing is applied in
Python (`s.strip()` or `s.strip().rstrip(';').rstrip()`), not claimed as a native
upstream split API. Upstream does not supply the Python split signature/options.

The adapter catches unwinding panics and records `panic: true`, suppressing the
panic hook. That preserves audit process progress, not production error parity.
It evaluates tokens and statements within one catch; a panic in either can hide
the intermediate result. Panic counts therefore identify failing case executions,
not a proof that every failure originates in one particular sub-call.

### 3.2 Splitter isolated from lexer

`src/bin/splitter_probe.rs:1–5` includes the pinned splitter source unchanged and
uses upstream Token/TokenType. Python supplies exact reference tokens. A new
StatementSplitter is created per row, eliminating cross-call state as a cause.
KeywordDCL is mapped to generic Keyword solely for transition behavior; it is
not a claim of exact enum compatibility. All other encountered categories have
explicit mappings, and an unmapped category panics instead of being ignored.

| Family | Comparisons | Equal with reference tokens | Still unequal |
| --- | ---: | ---: | ---: |
| Verification | 448 | 417 | 31 |
| Edges | 70 | 56 | 14 |
| Rust literals | 576 | 574 | 2 |

This isolates **47 mode mismatches in 1,094 comparisons** after bypassing the
upstream lexer. It rules out “replace just the lexer and use this splitter as-is.”

### 3.3 Frozen batches and strict native distinction

The rerun baseline artifact at `/path/to/work/fast-audit-final-baseline.json`
reproduces the approved baseline summaries:

- Public split **12/12**, token comparison **12/12** on frozen batches.
- Public split **448/448**, token comparison **448/448** on verification modes.
- Batch routing: **8 native, 4 reference**; fallback on both comment and both
  procedural sizes. Verification routing: **226 native, 222 reference**.
- `native_acceptance: "failed"`, `gating: false`. This is an executed diagnostic
  baseline, not an executed successful strict acceptance run.

Upstream batch outcomes from the complete saved artifact, rechecked this pass:

| Family | 1,000 repetition input | 10,000 repetition input |
| --- | --- | --- |
| simple | Equal, 52,229 bytes | 15 s timeout, 522,347 bytes |
| join | Equal, 89,779 bytes | 15 s timeout, 917,779 bytes |
| subquery | Equal, 121,669 bytes | 15 s timeout, 1,246,669 bytes |
| comments | Equal, 147,779 bytes; 2,001 statements | 15 s timeout, 1,497,779 bytes |
| unicode | Panic, 55,669 bytes | Panic, 586,669 bytes |
| procedural | 15 s timeout, 418,669 bytes | 15 s timeout, 4,216,669 bytes |

Verification detail: `frozen.py` reproduced the first ten rows in its captured
stdout, then the **outer 120-second tool budget terminated the process** before
its end-of-run JSON write. It did not produce `frozen-final-validation.json`.
The last two upstream-only checks were then rerun by
`validate_frozen_tail.py`, with the same 15-second limits; both timeouts matched
the saved complete artifact and were saved to `frozen-tail-validation.json`.
The full baseline check above independently revalidated Python/native/public
results for all twelve batches. The tail helper initially failed to import
`benchmarks` because it was launched by absolute path; adding the baseline root
to its import path fixed that audit-only setup error before its successful run.

There are **4 upstream equal batches, 2 panic batches and 6 timeout batches**.
Timeouts cover the JSON adapter process, tokenization and splitting (the adapter
tokenizes twice); they are bounded-completion observations, **not** isolated
splitter latency measurements, a benchmark ratio, or proof that every timed-out
case would eventually return incorrect output. No speedup, memory advantage, or
performance acceptance conclusion follows from these experiments.

## 4. Concrete findings and witnesses

1. **Silent prefix loss:** `SELECT 🙂; SELECT 2;`, `SELECT é; SELECT 2;`,
   `SELECT 名; SELECT 2;`, `SELECT $$a;b$$; SELECT 2;`, and
   `SELECT \x00; SELECT 2;` yield upstream adapted split `["SELECT"]`.
   Python preserves the full inputs and boundaries. `é🙂` yields no statements
   upstream versus `["é🙂"]`. See edge/1–4,8,10 and lexer.rs:202–204.
2. **Unicode panics:** `SELECT K; SELECT 2;`, `SELECT ı; SELECT 2;`,
   and `SELECT a\u0301;` panic upstream; baseline tokens/public output match
   Python. Byte slicing, Unicode case transformation and character-position
   mixing in lexer.rs:155–192 and trie.rs:110–143 explain why this code warrants
   rejection unchanged, even though not every panic was separately backtraced.
3. **Quoted bracket splitting:** `SELECT [a;b]; SELECT 2;` produces three
   upstream statements rather than two. Bracket punctuation/grouping cannot
   substitute for correct flat lexical recognition (edge/7).
4. **Lexical classification/rule drift:** GRANT lacks DCL classification;
   DROP is classified in the port's DML table (keywords.rs:153); IN has an early
   comparison rule (line 108); `GROUP\tBY x` does not satisfy the literal `" by"`
   needle (lines 135–136); number/name/operator differences are exercised by
   edges/29–33. Matching split strings alone can conceal token mismatches.
5. **GO quirks must remain exact:** Python splits uppercase `GO` and `GO 2`,
   but the lower-case `go` witness remains unsplit. Upstream does not implement
   that delimiter transition. Baseline direct native false-mode output matches
   those two uppercase examples but true-mode incorrectly drops the GO delimiter;
   public calls fall back. Do not “fix” case behavior by normalizing the oracle.
6. **Newline tails:** `SELECT 1;\n` gives an extra adapted empty string upstream;
   `\n` and ` \n ` give `[""]` rather than Python's `[]`. Splitter tail filtering
   checks only exact Whitespace, excluding Newline (splitter.rs:96–99).
7. **Procedural transitions:** `BEGIN SELECT 1; END; SELECT 2;` is split inside
   the anonymous block upstream. The FOR/END LOOP witness at edge/23 consumes the
   trailing SELECT into the routine. Python 0.6.0 has a block stack, confirmed
   FOR/WHILE starts, standalone BEGIN/transaction handling, and typed closers;
   the port's begin-depth approximation lacks these semantics. Compare
   [Python statement_splitter.py:30–149][p-splitter] with [Rust:38–76][u-splitter].
8. **Compatibility includes whitespace-sensitive quirks:** edge/24 with
   `END  IF` intentionally follows the reference result, which differs from
   the baseline direct native true-mode result. Arbitrary whitespace
   canonicalization in transitions would silently change compatibility.
9. **Repeated Parser state leaks:** using one Parser for `["SELECT 1;",
   "SELECT 2;"]` produces `[["SELECT 1;"], ["", "SELECT 2;"]]`; fresh parsers
   do not. After `"("`, the next `"SELECT 1; SELECT 2;"` stays combined;
   likewise after an incomplete CREATE FUNCTION block. `process()` does not reset
   on entry or after its final tail, while FilterStack retains the same splitter
   (splitter.rs:79–100; filter_stack.rs:11,42–45).
10. **Baseline native comment gap remains:** the Rust-test inputs at
    [split.rs:69–77 and 133–138][u-test-split] mismatch only in true mode when
    called directly: a semicolon remains on the preceding statement before a
    newline comment. Public output is correct through reference fallback. These
    witnesses are already duplicated in the acquired Python source/active cases;
    import them only if they add an explicit native-route requirement or new
    option combination.

Python's token stream and splitter remain the authority, not a SQL grammar
interpretation and not the Rust tests' expected grouped trees.

## 5. Tests: genuinely new coverage versus duplicates

The six upstream integration suites are tokenize, split, parse, grouping, format
and regressions. Their executed counts are in §3. Much of the port's test corpus
is recognizably adapted from Python sqlparse; it is not an independent second
specification. The test-only SQL is still useful when projected onto the accepted
flat-token and split seams, with Python regenerated expectations.

`audit.py:92–118` conservatively extracts string literals from `let sql/sqls`
bindings in those six Rust files without executing Rust test bodies. It compares
exact strings against AST string constants in baseline tests, benchmark modules,
acquired Python test modules, and active `verification_cases()` inputs.

| Rust suite | Extracted occurrences | Unique within file | Exact duplicates in inspected baseline sources/active cases | Exact-new within file |
| --- | ---: | ---: | ---: | ---: |
| format.rs | 62 | 58 | 0 | 58 |
| grouping.rs | 113 | 111 | 0 | 111 |
| parse.rs | 45 | 43 | 7 | 36 |
| regressions.rs | 40 | 34 | 32 | 2 |
| split.rs | 14 | 14 | 11 | 3 |
| tokenize.rs | 28 | 28 | 27 | 1 |

Global de-duplication yields **302 occurrences, 288 distinct extracted strings,
77 exact duplicates and 211 exact-new strings**. Per-file unique counts overlap
and must not be summed to infer the global total.

**“Exact-new” is not “new behavior”, “newly authored SQL”, or “missing upstream
test”.** The acquired baseline inventory deliberately excludes Python format,
grouping and parse suites. Many apparent additions simply come from those original
suites. The extractor can also collect tuple elements used as expected values:
`"\"z\""` from regressions.rs:114–120 is an example, not a meaningful new SQL
scenario. It can miss dynamic inputs, Rust-specific string escapes, concatenation,
different binding names and tests inside modules; it is a supplementary corpus,
not a complete parser or coverage proof.

Particularly actionable classifications:

- **Mostly duplicate:** 27/28 tokenize strings, 11/14 split strings, 32/34
  regressions strings. Existing Python acceptance extraction already covers most
  of their relevant behavior; do not add a parallel near-identical test suite.
- **Three exact-new split strings:** backslash spelling at split.rs:23 and
  whitespace/body variants of CREATE FUNCTION at lines 31 and 53. These are
  variants of Python's existing backslash/function coverage, not three new
  behavioral capabilities. The dollar-body test's weak assertion is an argument
  for exact round-trip checks, not for trusting its success.
- **One exact-new tokenize string:** the MAX/GROUP BY/ORDER BY query at
  tokenize.rs:70; useful ordinary-query input, no demonstrated new lexical rule.
- **High potential discovery pool:** parse/grouping/format SQL projected onto
  exact flat token and split comparisons. All 288 extracted strings tokenize
  identically in the baseline; their 576 public split comparisons all pass.
  Only two direct-native comparisons fail, both known comment/strip situations.
- **Most valuable new regression requirements:** the source-derived Unicode,
  prefix-loss, reusable-parser lifecycle, tail, GO mode/case and procedural
  witnesses in §4. Their importance is the exposed failure and required route,
  not their exact-string novelty score.

### Original provenance verification

Original Python tests were fetched directly from immutable commit
`2f40da99b50d81135aecf96f6b08fcfa338a96de` for all six corresponding suites.
`final-evidence-validation.json` records their URLs, SHA-256 and shared names.
The downloaded regressions/split/tokenize hashes match the already acquired
provenance. For example:

- Rust [tokenize.rs:3–65][u-test-tokenize] reproduces the same basic, backtick,
  newline, inline-keyword and negative-number test structure as
  [Python test_tokenize.py:11–65][p-test-tokenize].
- Rust [split.rs:9–26,67–91,132–150][u-test-split] corresponds to
  [Python test_split.py:11–90][p-test-split], including the umlaut and end-of-line
  comment witnesses; some SQL is in Python's `tests/files/` fixtures rather than
  as one source string literal.
- Rust regressions.rs:19–34 retains the issue26/issue34 examples corresponding
  to [Python test_regressions.py:30–43][p-regressions], despite renaming tests.

The downloaded extra Python suites have these SHA-256 values:

```text
test_format.py:   38095d4f26b43b004214b5e80b62e869de6cfb4f47acc6d10882f1f522d79f58
test_grouping.py: d8a53b590c5811c904834fcfa5be2af3c48c0bc79fd4fcf4759aa47ff2a8c7f1
test_parse.py:    1a6b78f29812893ccf6b3bffd6aaeb7eff4f42c97558c3d1a8034ed5aa190369
```

This verifies common provenance against original Python material. It does not
establish the first historical Python commit from which every Rust line was
translated, nor establish that each exact-new literal originated with the Rust
author. Prefer copying an applicable original Python test directly when possible.

## 6. Licensing and packaging implications

**fast-sqlparse stays MIT.** Its own [LICENSE at the baseline][f-license] does not
need replacement. Reused BSD material must retain its own attribution and terms;
it must not be presented as solely MIT-authored project code.

- Upstream's [Cargo manifest:10][u-cargo] declares BSD-3-Clause; its
  [LICENSE:1–25][u-license] names **Copyright (c) 2022, xxf098**. Source
  redistribution retains that notice, the three conditions and disclaimer;
  binary redistribution reproduces them in documentation/materials. Neither
  author/contributor names may be used for endorsement without permission.
- Original [Python LICENSE:1–25][p-license] names **Copyright (c) 2016,
  Andi Albrecht** and the same three conditions. Python source modules also
  carry sqlparse-authors/contributors notices (e.g. [splitter:1–6][p-splitter]).
  The baseline already has `LICENSE-sqlparse` and the unmodified acquired
  `benchmarks/acceptance-data/upstream/LICENSE`; the latter hash was verified.
- Because test structure, literals and implementation patterns have demonstrable
  Python provenance, using only the Rust port's xxf098 notice would not faithfully
  describe those origins. For copied/transformed Rust material, retain both the
  port notice and relevant original Python attribution. For directly reused
  Python tests, retain Python attribution and cite the exact original source.
- Before shipping any adopted material, inventory the copied files/line ranges,
  source revision, transformations, and applicable notices. Verify licenses are
  included in the actual wheel/sdist and binary distribution documentation.
  This audit did not build redistribution artifacts containing new reused code.
  No license-file edits are necessary merely to publish this analysis.

BSD permits modification and redistribution subject to these conditions; no
relicensing of the whole project is proposed. Dependency adoption would also
require accounting for its resolved dependency licenses, rather than assuming
the top-level BSD declaration covers regex and its dependencies.

## 7. Options assessed

| Option | Assessment and reason |
| --- | --- |
| Depend on upstream as the native implementation | Reject for current compatibility objective: truncation, panic, lifecycle, token-category and split differences; adds parser/formatter structures and dependencies. |
| Replace only current tokenizer with upstream lexer/trie | Reject unchanged: 137/224 verification token matches, 23 panics in that family, missing token categories and lost suffixes. Current baseline already matches all audited flat token rows. |
| Feed current exact tokens to upstream splitter unchanged | Reject: isolated splitter still differs in 47/1,094 mode comparisons. |
| Fork/repair entire upstream engine | Low-ranked: repair plus broad ownership surface while current scanner and splitter already exist. No evidence that this is less work than completing the current native state machine. |
| Copy selected splitter emission logic with attribution | Conditional study candidate: preserve delayed emission insight, but implement exact Python tail, block, GO and reset behavior over existing spans. This is an adaptation proposal, not a proven drop-in slice. |
| Reuse applicable original Python tests and selected Rust-only variants | Highest-ranked evidence reuse: project onto token/split seam, regenerate oracle outputs, de-duplicate, retain provenance; explicit native checks where relevant. |
| Adopt grouping/formatting modules now | Reject for split/tokenizer objective. Source reviewed, but no behavioral conformance audit justifies expanding scope. |
| Declare Rust port faster from timeout observations or its Criterion code | Reject: different work, adapter/startup/JSON overhead, double tokenization, correctness failures, and no controlled timing comparison. |

Upstream's [Criterion source:4–27,89–107][u-bench] exercises formatting and
reuses mutable Formatter state; it is not this project's frozen end-to-end split
workload. Its [CI:11–47][u-ci] configures stable Linux/macOS/Windows tests and
bench execution. Configured CI is not evidence this audit executed those platforms.

## 8. Proposed ranked implementation slices (not accepted decisions)

These are bounded candidate slices for the later interview. Preserve the current
test/verification/acceptance architecture; do not create a second acceptance
system or weaken existing reference/native requirements.

| Rank / slice | Scope and dependencies | Required checks / exit evidence |
| --- | --- | --- |
| 1. Curate failure-driven regressions | No production dependency. Select §4 witnesses; deduplicate against active Python cases, adding new mode/route assertions where useful. Acquire original Python provenance for any additional fixtures; reject expected-value fragments from literal extraction. | Exact canonical token types/values and complete split outputs in both modes; explicit per-call route; ordinary supported strings cannot pass native claims through fallback. Preserve original and minimized witnesses. Existing public-customization/restore and unusual-input tests remain meaningful. |
| 2. Complete comment emission and tail semantics | Depends on 1; use current native scanner/spans. Study upstream delayed-emission structure, but match Python's distinction among horizontal whitespace, Newline, exact Comment.Single, hints and multiline comments. Fix strip behavior before changing route guards. | §4 comment/empty-tail cases, comment-only/hint/EOF/CRLF variants; both frozen comment sizes; direct native and public output equality; route native only for actually validated cases; repeated calls do not affect each other. |
| 3. Complete procedural/GO transition fidelity | Depends on 1; can develop alongside 2, but broad route enablement depends on both. Follow Python 0.6.0 block stack, pending FOR/WHILE, DECLARE/BEGIN transition, transaction and typed-close semantics. Preserve case/spacing quirks and malformed-input behavior. | Both modes on procedural, unmatched delimiters, BEGIN transaction variants, END variants, GO/lowercase/GO count; repeated-call sequences and long/deep cases; full verification corpus and both frozen procedural sizes. Do not infer native coverage from token coverage alone. |
| 4. Consolidate and prove native routing | Depends on 2–3 and their review; narrow/remove conservative wrapper guards only as evidence permits. Keep default-lexer detection, restoration, bytes/streams/surrogate and option behavior consistent with the adopted contract. | Rebuild the extension for implementation changes, verify actual import path/build/source provenance, run relevant Rust and Python checks, generated-table drift and `benchmarks.acceptance check`; strict native gate across all 12 batches plus supported-boundary tests. Diagnostic baseline success is insufficient. |
| 5. Measure optimization candidates | Depends on 4's correctness/routing prerequisites. Profile current scanner/state transitions first; compare immutable table caching or alternative lookup only if a measured hotspot warrants it. | Controlled release end-to-end frozen workload with explicit routes/toolchain/artifact hashes; all 12 results and geometric mean under the project's performance policy, plus agreed memory evidence. Report regressions/shortfalls. No imported formatter benchmark substitutes. |

The separately approved 0.6.1 migration checkpoint must precede final acceptance
under that future reference. Retain this 0.6.0 evidence and collect separately
versioned results if/when the migration is implemented; do not change this audit's
oracle or claim that the implementation sequence above settles that migration.

## 9. Questions for grill-with-docs

1. Is the desired reuse boundary **test/provenance reuse only**, or is there a
   concrete splitter subroutine worth adapting despite the repair cost? What
   evidence would justify the additional copied-code maintenance obligation?
2. Should the next implementation checkpoint be native comment/tail parity,
   followed by procedural/GO parity, with route enablement as each slice's gate?
3. Which of the 211 exact-new extracted strings adds a behavioral requirement
   beyond existing coverage, and which should simply point back to original
   Python tests rather than be imported as another corpus?
4. Are Python's observed case, spacing, malformed-input and semicolon quirks all
   still required unchanged? If any change is desired, that needs a separate
   explicit contract decision rather than an incidental Rust “fix”.
5. What retained evidence location should replace temporary audit scripts/results
   if an implementation proposal is accepted? The report is durable; `/tmp`
   artifacts are local evidence and can be removed by machine cleanup.

No ADR has been created. A subsequent grill-with-docs session should record only
decisions actually settled by the owner, with this report as supporting evidence.

## Appendix: evidence locations and fingerprints

All paths below were inspected/reused, not reconstructed from scratch:

- `/path/to/work/sqlparse-reuse-harness/audit.py`: complete small-input comparison
  and static-literal inventory; source origins retained as `tests/*.rs:line`.
- `src/main.rs`: fresh-parser JSON adapter plus deliberate same-parser sequences.
- `src/bin/splitter_probe.rs`: unchanged upstream splitter against reference tokens.
- `frozen.py`: baseline public/direct and bounded upstream frozen-batch comparisons.
- `results-approved-canonical.json`: 67,004-line complete prior artifact; equal to
  fresh `results-final-validation.json` as parsed JSON.
- `frozen-approved-complete.json`: 12 complete prior batch rows; rechecked as
  documented in §3.3, with final two upstream outcomes in `frozen-tail-validation.json`.
- `splitter-probe-results.json`: complete prior isolated-splitter outputs,
  independently reproduced by `validate_final.py` without overwriting them.
- `final-evidence-validation.json`: fingerprints, baseline source/extension match,
  Python provenance verification, per-file inventory and original-test URL/hash checks.
- `/path/to/work/fast-audit-approved-baseline.json` and
  `/path/to/work/fast-audit-final-baseline.json`: approved and rerun diagnostic
  baseline; summaries, native-acceptance state and batch failures agree.

Key SHA-256 values for independently identifying saved evidence:

```text
audit.py                         c50a157c86517e9551858e8a71d10c83b42fc093e449d4e1b3fb3f22a5f2611a
frozen.py                        eefafd457c7ca0a59fda16265f10a01158c3d89649ce483352a26088e87526fa
splitter_probe.py                8422459e37744a24194302554df186c81e06812a500879267a77a99d17161044
results-approved-canonical.json  595831dabba4a1682310703b59ab816988955c26bd1d4b7a4e2ea3b50be4c5b8
frozen-approved-complete.json    4e058e4923d3f971ed79ad75668f05c8de6554322fc71e860c40668eb2b935f9
splitter-probe-results.json      4cde5ed36fee48022a75ef68900cf3eea39da544df8965d61815f92dcf4bf50b
release/sqlparse-reuse-harness   416298ba544e43fd02b95842e070dd617035502a730b6a408aae86dc8ac5a288
release/splitter_probe           ff090097425fd4f685aff91e5336169fc8df1fcff37d2c66a58e2e42ab117a14
```

### Immutable source references

[u-cargo]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/Cargo.toml#L1-L24
[u-lib]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/lib.rs#L37-L159
[u-lexer]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/lexer.rs#L5-L208
[u-keywords]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/keywords.rs#L6-L275
[u-tokens]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/tokens.rs#L3-L62
[u-trie]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/trie.rs#L4-L144
[u-engine]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/engine/mod.rs#L1-L6
[u-stack]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/engine/filter_stack.rs#L8-L71
[u-splitter]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/engine/splitter.rs#L5-L100
[u-grouping]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/engine/grouping.rs#L53-L760
[u-formatter]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/formatter.rs#L10-L126
[u-filters]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/filters/mod.rs#L1-L55
[u-filter-tokens]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/filters/tokens.rs#L5-L69
[u-others]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/filters/others.rs#L6-L234
[u-reindent]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/filters/reindent.rs#L5-L351
[u-aligned]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/src/filters/aligned_indent.rs#L5-L155
[u-test-split]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/tests/split.rs#L9-L150
[u-test-tokenize]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/tests/tokenize.rs#L3-L110
[u-license]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/LICENSE#L1-L25
[u-bench]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/benches/bench.rs#L4-L107
[u-ci]: https://github.com/xxf098/sqlparse/blob/d0f12f2b4f72db1ad830d80c8508dffa9d5ad763/.github/workflows/rust.yaml#L11-L47
[p-splitter]: https://github.com/andialbrecht/sqlparse/blob/2f40da99b50d81135aecf96f6b08fcfa338a96de/sqlparse/engine/statement_splitter.py#L1-L196
[p-test-tokenize]: https://github.com/andialbrecht/sqlparse/blob/2f40da99b50d81135aecf96f6b08fcfa338a96de/tests/test_tokenize.py#L11-L65
[p-test-split]: https://github.com/andialbrecht/sqlparse/blob/2f40da99b50d81135aecf96f6b08fcfa338a96de/tests/test_split.py#L11-L90
[p-regressions]: https://github.com/andialbrecht/sqlparse/blob/2f40da99b50d81135aecf96f6b08fcfa338a96de/tests/test_regressions.py#L30-L43
[p-license]: https://github.com/andialbrecht/sqlparse/blob/2f40da99b50d81135aecf96f6b08fcfa338a96de/LICENSE#L1-L25
[f-license]: evidence-access.md#historical-development-records
[f-api]: evidence-access.md#historical-development-records
[f-native]: evidence-access.md#historical-development-records
[f-verification]: evidence-access.md#historical-development-records
