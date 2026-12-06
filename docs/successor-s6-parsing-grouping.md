# Milestone 2 S6 parsing, grouping, and mutable trees

S6 adds the owned public `parse()` and `parsestream()` operations, enables
grouping in the owned `FilterStack`, and implements `engine.grouping` with the
25 individually callable pass functions and the established ordered `group`
pipeline. The implementation works on `fast_sqlparse.sql` and
`fast_sqlparse.tokens`; it does not call the runtime reference package.
`parse()` returns a tuple, while `parsestream()` returns the lazy iterator from
the owned filter stack. Grouping limits remain mutable and accept `None` to
disable each corresponding check.

## Evidence collected

Environment: Linux x86-64, CPython 3.13.15, pinned sqlparse 0.6.1. The active
reference and adapted source/test copy are retained under
`benchmarks/successor-reference-0.6.1/`; no upstream source, frozen data, or
historical evidence was modified.

- `python3 scripts/dev.py native-test tests/test_successor_engine.py tests/test_successor_grouping.py -q`
  rebuilt the development extension, verified checkout identity and native
  routing, then passed **74 tests**. Coverage includes public tuple/iterator
  behavior, owned class origins, recursive class/type/value tree comparisons on
  ten SQL shapes, each of the 25 direct passes on a pass-specific positive
  witness, approved grouping constants/match-attribute reads, `_pprint_tree`
  argument/output/return differentials, grouping return/mutation/parent identity,
  limit and recursion-error behavior, three deep/wide resource witnesses, and
  existing S5 engine cases. Native routing here verifies the existing split
  development gate; parsing is Python-owned and makes no native parsing claim.
- `uv run --locked --no-sync pytest benchmarks/successor-reference-0.6.1/adapted/tests/test_grouping.py benchmarks/successor-reference-0.6.1/adapted/tests/test_parse.py -q`
  passed **188/188** applicable adapted upstream grouping and parse cases against
  the installed editable `fast_sqlparse` package. The two files contain no
  deselected nodes in this command. This is not the complete adapted suite.
- The adapted regression selector
  `pytest benchmarks/successor-reference-0.6.1/adapted/tests/test_regressions.py -k '(issue9 or issue13 or issue26 or issue34 or issue39 or issue78 or issue83 or dont_alias or stream or issue190 or issue186 or issue212 or issue227 or token_next or issue284 or issue322 or issue489 or issue632 or copy_issue672 or primary_key or alter_table_row_format or between_leading_dot_float or keyword_before_qualified_name or max_recursion) and not issue90' -q`
  passed **70 tests; 29 were deselected**. The selection covers parse/tree,
  navigation, names/aliases, streams, recursion and selected procedural regressions.
  Deselected cases require S8 formatting or test public split behavior; parse
  portions of mixed cases are covered by the complete adapted parse/grouping
  files and the S6 assignment differential.
- The adapted DoS selection
  `pytest benchmarks/successor-reference-0.6.1/adapted/tests/test_dos_prevention.py -k 'nested_paren_within_cap or nested_case_within_cap' -q`
  passed **2 tests**. The other DoS cases invoke grouped formatting and remain
  outside S6; the focused S6 suite separately checks deep nesting, wide token
  lists and large tuple input through `parse()`.
- `uv run --locked --no-sync python -m benchmarks.successor_grouping_scaling`
  compared recursive structures before timing five parses per route for wide
  identifier lists and nested parentheses on Linux x86-64 / CPython 3.13.15.
  All shapes matched. Median owned/reference seconds and ratios were:

  | Family / size | Input bytes | Owned / reference (s) | Ratio |
  | --- | ---: | ---: | ---: |
  | Wide / 100 | 502 | 0.006383 / 0.006121 | 1.04 |
  | Wide / 500 | 2,902 | 0.030824 / 0.030643 | 1.01 |
  | Wide / 1,000 | 5,902 | 0.062904 / 0.060688 | 1.04 |
  | Wide / 2,000 | 12,902 | 0.125393 / 0.126724 | 0.99 |
  | Deep / 10 | 28 | 0.000734 / 0.000723 | 1.02 |
  | Deep / 25 | 58 | 0.001631 / 0.001625 | 1.00 |
  | Deep / 50 | 108 | 0.003252 / 0.003106 | 1.05 |
  | Deep / 90 | 188 | 0.005758 / 0.012239 | 0.47 |

  Reference samples varied notably at depth 90 (0.0077–0.0170 s), so the ratio
  is noisy. This local diagnostic is not performance acceptance or a broad speed
  claim.
- `uv run --locked --no-sync python -m benchmarks.successor_tests check`
  verified the pinned archive, all **21** source mappings and the **540-node**
  upstream baseline ledger. The new grouping module is recorded as owned source
  with its BSD provenance and hash.
- `python3 scripts/dev.py check` passed the repository gate: Ruff, rustfmt,
  Clippy, **17 Rust tests**, generated-keyword verification, **816 pytest tests**,
  and strict frozen split acceptance (**12/12** exact results with native routing
  for every batch).

## Scope and remaining evidence

No mismatch was observed in the applicable adapted grouping/parse tests, selected
parse regressions, resource witnesses, or direct-pass comparisons above. Public
tree shapes and direct-pass differential coverage remain bounded to those cases;
all 540 baseline nodes were not run against the successor. S8-only formatting
regressions were excluded from S6 and remain assigned to that stage. Timing is a
local diagnostic, not performance acceptance. No native parsing claim is made.
The current public `split()` route and upstream lexer-customization boundary are
unchanged.

Before the assignment fix, an exploratory run of adapted regression and
DoS-prevention files also exercised S8 formatting cases that are intentionally
not implemented in S6. It returned 79 passed, 27 failed and one xfailed; most
failures were expected calls to the unimplemented grouped formatter. The run
exposed an assignment-grouping index error in S6, now fixed and covered by a
recursive-shape differential. Those cross-stage outcomes are not presented as an
all-clear on the regressions file.

The S4 report also records the issue chronology accurately: the affirmative #65
authorization comment and #65 closure preceded #64's closure, despite the
comment's stated intent to leave the decision issue open until checkpoint review.
The authorization is explicit; closure ordering is not treated as evidence that
the review condition had already occurred.
