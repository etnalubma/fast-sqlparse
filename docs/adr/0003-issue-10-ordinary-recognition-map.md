# Issue 10 ordinary-recognition rule map

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Pinned source: `benchmarks/acceptance-data/upstream/sqlparse/keywords.py`,
`SQL_REGEX` (sqlparse 0.6.0). The scanner is a byte-span native implementation;
the sequence below describes source precedence, not longest-match rules.

| Reference rule(s) | Native treatment | Status / limitation |
|---|---|---|
| 119–125 single-line comments, CR/LF, whitespace | scanner's comment and whitespace branches | Supports common cases; comment hints and Unicode whitespace need explicit differential coverage. |
| 127–128 `:=`, `::` | explicit ordered branches | `:=` is Assignment; `::` is Punctuation. |
| 130 wildcard; 132–133 quoted identifiers | explicit scanner branches | Backticks supported; acute-accent identifiers remain uncovered. |
| 135–139 placeholders and commands | `placeholder_end` recognizes `?`, `%s`, `%(name)s`, and complete `:word`/`$word` spans using the runtime word class; the command branch recognizes `\\\w+` as Command (`Generic.Command`) | Failed percent placeholders inspect only the contiguous word and immediate suffix, avoiding repeated suffix searches. Digit-prefixed dollar placeholders and commands share the word recognizer. Broader dollar-delimiter behavior remains open. |
| 147 prefixed names | `prefixed_name_end` recognizes `(@\|##\|#)[A-ZÀ-Ü]\w+` before operator grouping | Requires at least one word character after the initial. The initial class captures Python's Unicode/case-insensitive semantics at initialization, including literal range members such as `×`. Failed matches fall through to ordered operators and ordinary names. |
| 145, 156–160 word/name lookarounds | generated keyword tables plus scanner branches, with runtime word classification for ordinary words | Contextual member/function precedence remains assigned to #12. |
| 161–165 hex, exponent, decimal, integer | shared `numbers::recognize` applies the four rules in reference order for ASCII, Unicode, signed and dot-leading inputs | First-digit endpoints use UTF-8 widths; decimal/exponent failures fall through to subsequent rules. Runtime decimal classification follows the active interpreter rather than a fixed Unicode release. |
| 166–173 strings and bracket names | explicit delimiter handlers | Unterminated/multiline/contextual edge cases remain open. |
| 174–198 compound keywords/operators and keyword lookup | ordinary words use generated tables; operator grouping is explicit | Compound keyword precedence and first-match combinations are not yet complete. |
| 199–203 punctuation, JSON operators, comparison/operators | punctuation and JSON operator handlers precede separate comparison `[<>=~!]+` and arithmetic/operator `[+/@#%^&|^-]+` recognizers | Differential coverage enumerates one-, two-, and three-character operator combinations, excluding comment openers covered separately. |

No Rust regex crate is used by the scanner. At extension initialization,
`characters::Characters` captures compact word, decimal, and case-insensitive
prefixed-name initial ranges from the
running interpreter's `re` module. Module-owned immutable native data is then
used for every scan, with no Python callbacks or Python token objects during
recognition. This follows Python 3.10/3.12/3.14 Unicode database differences
without selecting a fixed Unicode release for the Python interface. There is no
standalone Rust recognizer: the former `split_sql` entry point was
removed because its Rust word semantics and Unicode 15.0 decimal classification
diverged from the runtime-parity interface. Historical benchmark results remain
in `BENCHMARKS.md` and do not measure the current recognizer. The Rust `regex`
crate lacks the Python-style lookbehind and lookaround required by several pinned rules, so it
would not implement the concrete semantics needed here. Native handlers retain
ordered matching plus delimiter/context behavior; these limitations remain
explicit rather than being attributed to regex-dependency behavior.

Issue #10 owns the complete prefixed-name rule, including its required character
semantics, and the context-free command category. Function/member context,
array indexing, compound keywords, and broader Unicode compatibility remain
with #12; delimiter families remain with #11. The acceptance set below is
bounded to this ordinary-recognition scope, not full lexer equivalence.

## Issue #10 verification snapshot

### Current scoped acceptance

A Linux Python 3.12 release-extension run passed all 127 tests. The enumerated
`test_prefixed_names_and_commands_match_reference_tokens_and_native_split`
checks 3,024 inputs: four prefixes (`@`, `#`, `##`, backslash), 21 initial
variants, six continuations, and six preceding operator variants. These include
empty and single-character suffixes, digit/underscore starts, Unicode case and
range boundaries, combining marks, and non-word characters. All canonical
sequences matched; all 6,048 public split calls matched and reported native
routing. `test_prefixed_initial_class_matches_reference_exhaustively` also
checks every initial accepted by the running reference character class under
all three name prefixes. Focused regressions retain `SELECT @x;`, `SELECT #x;`,
and `SELECT \command;`.

The 64 fixed-seed ordinary queries now include prefixed names and commands as
well as the existing numeric/operator/placeholder atoms. All canonical token
comparisons and both-mode native split assertions passed. Together with the
retained focused, upstream-derived, numeric-boundary, and operator-adjacency
regressions, **#10's defined ordinary-recognition scope passes** locally.

`python -m benchmarks.acceptance baseline --output /path/to/work/issue10-baseline.json`
reported 448/448 verification split comparisons equal, 298/448 canonical token
comparisons equal, and 226/448 native routes. The 12 frozen batches separately
reported 12/12 equal splits, 8/12 equal tokens, and 8/12 native routes. Full
milestone native acceptance still fails on subquery, comment, and procedural
batches; this scoped result does not close those gaps. `ruff check .`,
`cargo fmt --check`, and strict all-target/all-feature Clippy passed locally.
Remote CI and Security checks must still be green before merge readiness.

### Historical evidence

The original bounded baseline below is historical evidence. Review regressions
now also cover `$1GO` public splitting in both modes, signed multibyte-digit
boundaries, runtime-dependent Unicode additions, all runtime decimal digits,
operator adjacency, and a timeout-isolated malformed-placeholder stress case.
Post-fix release-wheel runs passed 122 tests on each of Python 3.10, 3.12, and
3.14 on Linux. The Python 3.12 baseline retained 448/448 exact public splits and
226/448 native routes, with exact token comparisons improving to 296/448.

`tests/test_tokenizer.py::test_deterministic_ordinary_queries_match_reference_tokens_and_native_split`
checks 64 fixed-seed ordinary queries (seeds 10 and 1010): all 64 complete
canonical token sequences matched, and all 128 public split calls (64 queries
under each stripping mode) matched and reported native routing. Focused token
cases in that file cover the retained numeric, placeholder, punctuation,
operator, assignment/cast, and case-mismatched dollar-tag regressions.

`python -m benchmarks.acceptance baseline --output /tmp/issue10-baseline.json`
also evaluates adapted examples selected from the vendored sqlparse 0.6.0
`test_tokenize.py`, `test_split.py`, `test_regressions.py`, and
`test_keywords.py`: among 131 selected upstream inputs, public split matched
131/131, canonical tokens matched 75/131, and 73/131 actually routed natively.
The entire bounded verification set matched split output 448/448, but token
equality was 264/448 and native routing 226/448. These diagnostics include
contextual and delimiter families outside this slice; they remain gaps, not
passed issue acceptance. The upstream project test suite itself was not run.
