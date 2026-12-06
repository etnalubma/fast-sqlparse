# Issue #50: sqlparse 0.6.1 surface and upstream-suite inventory

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Status: Phase 0 investigation, 2026-11-05. This inventories the **reference**
and the accepted future successor scope; it is not a successor implementation,
successor test result, or full-library compatibility claim. The governing
[specification](sqlparse-successor-spec.md) and [decisions](sqlparse-successor-decisions.md)
still apply. The maintainer confirmed during this investigation that an
equivalent pre-commit hook is in initial Milestone 2 scope and that ambiguous
undocumented internals must be decided individually. The subsequent review
confirmed support for `TokenList._pprint_tree()` calls.

Issue #54 synthesis amendment, 2026-11-06: the maintainer resolved the inventoried
scope questions in [decisions Q1–Q94](sqlparse-successor-decisions.md#issue-54-feasibility-amendment--2026-11-06).
The classifications below incorporate those decisions. They describe target
contracts, not a successor test run; the reference results remain historical.

## Source, acquisition, and reproduction

The pin is `sqlparse==0.6.1` in [pyproject.toml](../pyproject.toml). The
annotated upstream [0.6.1 tag](https://github.com/andialbrecht/sqlparse/tree/0.6.1)
is object `b47c49f8f776f890f74648c8e4602adb4f1326f1`, resolving to commit
`09dbe1eec31ed1b3cd05366748865f11ba427d32`. The independently acquired,
unmodified [complete source archive](../benchmarks/research/issue-50/sqlparse-0.6.1-09dbe1ee.tar.gz)
comes from
`https://codeload.github.com/andialbrecht/sqlparse/tar.gz/09dbe1eec31ed1b3cd05366748865f11ba427d32`.
Its SHA-256 is
`79939c629412a69f7328d09486b5cf7c7180fb91a22367dc9f7ba09c0c25b02d`.
This digest also agrees with the independently retained earlier source
inventory; that inventory and all frozen artifacts remain untouched.

The archive contains all upstream tracked tests, 17 SQL fixture files, upstream
source and docs, `LICENSE`, and `AUTHORS`. The upstream source is BSD-3-Clause;
retain those unmodified notices and source headers with any redistributed copies.
The lexer and token files also identify their Pygments origins. The archive is
separate from the historical selected subset and is not a replacement for it.

From this repository root, reproduce the archive-based run in a newly created
temporary directory. Run this block in Bash; it stops if verification or a
command fails:

```bash
set -eu
uv sync --locked --no-install-project
ROOT="$(pwd -P)"
PYTHON="$ROOT/.venv/bin/python"
ARCHIVE="$ROOT/benchmarks/research/issue-50/sqlparse-0.6.1-09dbe1ee.tar.gz"
RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/sqlparse-issue50.XXXXXXXX")"
printf '%s  %s\n' '79939c629412a69f7328d09486b5cf7c7180fb91a22367dc9f7ba09c0c25b02d' "$ARCHIVE" | sha256sum -c -
tar -xzf "$ARCHIVE" -C "$RUN_DIR"
cd "$RUN_DIR/sqlparse-09dbe1eec31ed1b3cd05366748865f11ba427d32"
"$PYTHON" -c 'import sys, platform, pytest, sqlparse; from pathlib import Path; print(sys.version); print(platform.platform()); print("pytest", pytest.__version__); print("sqlparse", sqlparse.__version__, sqlparse.__file__); assert sqlparse.__version__ == "0.6.1" and Path(sqlparse.__file__).resolve() == (Path.cwd() / "sqlparse/__init__.py").resolve()'
"$PYTHON" -m pytest --collect-only -qq -p no:cacheprovider tests
"$PYTHON" -m pytest -q -ra -p no:cacheprovider --junitxml="$RUN_DIR/baseline.xml" tests
printf 'Run directory: %s\n' "$RUN_DIR"
```

The import check ensures the run uses the extracted source, not an installed
package. Each invocation creates a fresh XML destination; retain or remove the
printed run directory as appropriate. Upstream does not require project
installation to run these tests. For reacquisition,
download the commit URL above to a **new** path and verify the digest before
extracting; do not overwrite the retained archive.

## Baseline result and applicability

Observed on Linux x86-64, kernel `7.0.0-42-generic`, glibc `2.43`, CPython
`3.12.14` (Clang 22.1.3), pytest `9.2.0`, using this checkout's locked dev
environment (pytest-xdist `3.8.0`, no `PYTEST_ADDOPTS` or disabled plugin
autoload; serial run). `sqlparse.__version__` was `0.6.1` and `sqlparse.__file__` was
the extracted archive's `sqlparse/__init__.py`. The separately collected count
was **540**; all **540** cases reached execution, with **537 passed, 2 xfailed,
1 xpassed, 0 skipped, 0 failed**, exit status 0, in 2.47 seconds. Xfail cases
are included in executed, not passed; the xpass is non-strict upstream pytest
behavior and is counted separately. A git checkout of the same commit also
gave the same outcomes. The fresh-directory reproduction above was rerun after
the review fixes and produced the same 540-case outcomes, in 1.82 seconds.
No tests were deselected or explicitly excluded.

| Upstream test file | Collected / executed | Outcome | Successor applicability |
| --- | ---: | --- | --- |
| `test_cli.py` | 25 | 25 pass | CLI behavior; adapt names and subprocess invocations, add installed entry-point checks |
| `test_dos_prevention.py` | 8 | 8 pass | Limits and regression guards; timing thresholds are environment-sensitive |
| `test_format.py` | 78 | 76 pass, 2 xfail | Formatting; preserve failures and investigate xfails |
| `test_grouping.py` | 100 | 100 pass | Grouping, classes, and tree inspection |
| `test_keywords.py` | 6 | 6 pass | Lexer/keyword behavior |
| `test_parse.py` | 88 | 88 pass | Parse, trees, input, and lexer customization |
| `test_regressions.py` | 99 | 98 pass, 1 xpass | Cross-surface regressions; separately account for xpass |
| `test_split.py` | 49 | 49 pass | Split and input behavior |
| `test_tokenize.py` | 71 | 71 pass | Tokenization and token objects |
| `test_utils.py` | 16 | 16 pass | Utility helpers now explicitly supported; assign adapted cases to delivered stages |

The upstream expected failures are
`test_format.py::TestOutputFormat::test_python_multiple_statements_with_formatting`
and `test_format.py::test_format_right_margin`, both marked “Needs fixing”.
The unexpected pass is
`test_regressions.py::test_issue484_comments_and_newlines`, marked “Needs to be
fixed”. These are upstream marks, not evidence that the successor reproduces
either behavior. `right_margin` validates before reaching the exported
`RightMarginFilter.process`, which raises `NotImplementedError`; this failure
is in the accepted initial contract, and needs an explicit successor assertion.
The other xfail expects no additional whitespace between formatted Python
output statements; the reference actually emits an extra quoted whitespace line.
The xpass asserts comment removal preserves the expected line breaks.

All files are relevant to understanding the reference; relevance to a staged
successor claim is narrower and must be assigned at case level, not inferred
from filenames. Apply the individual scope decisions below when adapting cases;
newly discovered ambiguous internals still require adjudication. Full-suite
baseline includes all cases without exclusion.
The suite does not by itself establish independent package families, direct
list mutation/identity, complete filter extension lifecycles, installed CLI
entry points, pre-commit integration, absent-upstream operation, all errors,
all CPython versions, native routing, or performance. Add targeted tests for
those boundaries rather than treating the case count as complete coverage.

## Classification key

**Supported** below means *required by the accepted successor contract*, not
currently implemented or verified. Today only the project's `split` is a
supported public operation. **Excluded** means expressly outside the initial
contract. **Deferred** means later platform or release work. **Decision** means
an importable or documented boundary that still requires maintainer approval;
it is not silently excluded. Surfaces can be supported with narrower extension
guarantees than arbitrary implementation replacement. Sources below refer to
paths inside the retained archive at the exact commit.

### Public functions, modules, and data

| Surface | Classification and behavior | Source |
| --- | --- | --- |
| `parse(sql, encoding=None)` | Supported: tuple of grouped `Statement` objects; exact structure and errors matter | `sqlparse/__init__.py`, `sqlparse/engine/grouping.py` |
| `parsestream(stream, encoding=None)` | Supported: lazy statement iterator; lexer reads `TextIOBase` fully, so not bounded input streaming | `sqlparse/__init__.py`, `sqlparse/lexer.py` |
| `split(sql, encoding=None, strip_semicolon=False)` | Supported: ordered stripped strings; encoding and option behavior, including the documented owned-lexer transition | `sqlparse/__init__.py`, successor spec §Compatibility boundaries |
| `format(sql, encoding=None, **options)` | Supported: validates/coerces options, builds filters and joins serialized statements; see options below | `sqlparse/__init__.py`, `sqlparse/formatter.py` |
| `__version__`, `__all__` | Supported with approved identity/export differences: successor version; `__all__` contains the four operations plus `cli`, `engine`, `filters`, `formatter`, `sql`, `tokens` (Q20–Q21) | `sqlparse/__init__.py` |
| `sql`, `tokens`, `lexer`, `keywords`, `filters`, `engine`, `exceptions`, `cli` | Supported for the specific objects and contracts listed below; corresponding `fast_sqlparse` imports, not transparent `sqlparse` substitution | `sqlparse/` and `docs/source/` |
| `formatter` and `formatter.validate_options`, `build_filter_stack` | Supported as direct callable APIs; preserve mapping mutation, validation order and direct stack-building behavior (Q9–Q10) | `sqlparse/formatter.py` |
| `utils`: `remove_quotes`, `split_unquoted_newlines`, `recurse`, `imt`, `consume`, `offset`, `indent` | Each supported directly (Q13–Q19), including `remove_quotes('')` raising `IndexError` and no context-state restoration when a context body raises | `sqlparse/utils.py`, `tests/test_utils.py` |
| `engine.grouping` passes `group_brackets`, `group_parenthesis`, `group_case`, `group_if`, `group_for`, `group_begin`, `group_typecasts`, `group_tzcasts`, `group_typed_literal`, `group_period`, `group_as`, `group_assignment`, `group_comparison`, `group_identifier`, `group_over`, `group_arrays`, `group_operator`, `group_identifier_list`, `group_comments`, `group_where`, `group_aliased`, `group_functions`, `group_order`, `align_comments`, `group_values`, `group` | Each supported as a direct callable API (Q27–Q52); preserve mutation, returns and errors, without promising arbitrary pass order equals `parse` | `sqlparse/engine/grouping.py` |
| `engine.grouping` constants `MAX_GROUPING_DEPTH`, `MAX_GROUPING_TOKENS` | Supported documented configuration, including `None` to disable; defaults 100 and 10,000 | `docs/source/api.rst`, `sqlparse/engine/grouping.py` |
| Grouping constants `T_NUMERICAL`, `T_STRING`, `T_NAME` | Each supported for reading, preserving contents/order using owned types; reassignment is not guaranteed customization (Q53–Q55) | `sqlparse/engine/grouping.py` |
| `py.typed`, type annotations | Supported marker in installed artifacts and adopted public-entry-point annotations rewritten to owned classes; no fully annotated-library promise or new runtime restrictions (Q22) | `sqlparse/py.typed`, `sqlparse/__init__.py` |
| `__main__` and console entry point | Supported under successor names; upstream uses `sqlformat` and `python -m sqlparse` | `sqlparse/__main__.py`, `pyproject.toml` |

### Token types and SQL objects

Supported: hierarchical, dynamically extensible token types and aliases in
`tokens`: `Token`, `Text`, `Whitespace`, `Newline`, `Error`, `Other`,
`Keyword`, `Name`, `Literal`, `String`, `Number`, `Punctuation`, `Operator`,
`Comparison`, `Wildcard`, `Comment`, `Assignment`, `Generic`, `Command`,
`DML`, `DDL`, and `CTE`; preserve alias identity, parent links, containment,
and lazily created descendants. Their underlying `_TokenType` is private;
direct construction/subclassing is intentionally excluded (Q60). Dynamic custom
descendants remain supported through the canonical hierarchy. Owned token types are
a separate family from upstream's.

Supported tree types in `sqlparse/sql.py`: base `Token` and `TokenList` and
the produced specialized classes `Statement`, `Identifier`, `IdentifierList`,
`TypedLiteral`, `Parenthesis`, `SquareBrackets`, `Assignment`, `If`, `For`,
`Comparison`, `Comment`, `Where`, `Over`, `Having`, `Case`, `Function`,
`Begin`, `Operation`, `Values`, and `Command`. Class identity and inheritance
matter for `isinstance` and custom filters; private helper replacement does not
follow from support for observed instances. `NameAliasMixin` as a separately
importable/subclassable helper is **supported** on compatible token-list
subclasses (Q8), without a guarantee for unrelated classes supplying replacement
private helpers.

| Object surface | Classification and required observations |
| --- | --- |
| `Token(ttype, value)` and attributes `ttype`, `value`, `parent`, `is_group`, `is_keyword`, `is_whitespace`, `is_newline`, `normalized` | Supported; string/repr, identity, cached fields, ancestry, and types are observable |
| `Token.flatten`, `match`, `within`, `is_child_of`, `has_ancestor` | Supported, including exact type matching and keyword case semantics |
| `TokenList(tokens)`, `tokens`, iteration, indexing, stringification, `flatten`, `get_sublists`, `get_token_at_offset` | Supported; direct list changes are exposed; do not assume cached `value` or parent pointers automatically update |
| `TokenList.token_first`, `token_next`, `token_prev`, `token_index`, `group_tokens`, `insert_before`, `insert_after` | Supported navigation and mutation, including defaults, return pairs, ordering, identity and parent links |
| `TokenList.token_next_by`, `token_not_matching`, `token_matching` | Each supported as a direct callable method (Q5–Q7) |
| `TokenList.has_alias`, `get_alias`, `get_name`, `get_real_name`, `get_parent_name`; `NameAliasMixin.get_alias`, `get_real_name` | Supported on returned objects, including overrides and inherited behavior |
| `Statement.get_type`; `Identifier.is_wildcard`, `get_typecast`, `get_ordering`, `get_array_indices`; `IdentifierList.get_identifiers` | Supported |
| `Comparison.left`, `right`; `Comment.is_multiline`; `Case.get_cases`; `Function.get_parameters`, `get_window` | Supported |
| Specialized class attributes `M_OPEN`, `M_CLOSE`, `M_EXTEND` where defined | Supported for reading on each class listed in decisions Q61–Q70; replacing built-in attributes is not guaranteed customization |
| `TokenList._pprint_tree` | Supported, including reference-compatible arguments, output and return behavior; upstream `test_parse.py::test_pprint` and `test_non_ascii` call it |
| `Token._get_repr_name`, `_get_repr_value`; `TokenList._get_repr_name`, `_groupable_tokens` (including overrides), `_token_matching`, `_get_first_name` | Individually excluded as direct/override APIs (Q82–Q87); supported repr, pretty-printing, grouping, navigation and naming behavior still required |
| `engine.grouping._group`, `_group_matching`, `_is_delimiter` | Individually excluded as direct APIs (Q88–Q90); public passes and safeguards remain required |
| Other newly discovered ambiguous internals | Require individual decisions before classifying; no blanket exclusion by underscore |
| Arbitrary private replacement and internal monkeypatching | Excluded from initial guarantees; supporting a callable method does not guarantee replacement of its implementation |

### Formatting options

All named options below are **supported target behavior** including invalid
input, interactions, ordering, and reference quirks. Exact validations are in
`sqlparse/formatter.py`; the table is an index, not a substitute for them.

| Options | Reference behavior |
| --- | --- |
| `keyword_case`, `identifier_case` | `None`, `upper`, `lower`, `capitalize`; invalid values raise `SQLParseError` |
| `output_format` | `None`, `sql`, `python`, `php`; Python/PHP use output filters |
| `strip_comments`, `strip_whitespace`, `use_space_around_operators` | Boolean-equality validation; comment/whitespace and operator filters |
| `truncate_strings`, `truncate_char` | Integer coercion and width > 1; default truncation text `[...]` |
| `reindent`, `reindent_aligned`, `indent_columns`, `indent_after_first`, `indent_tabs` | Boolean-equality validation; `indent_columns` implies `reindent`, reindent modes imply stripping whitespace; tabs select indentation character |
| `indent_width`, `wrap_after` | Integer coercion; width >= 1 (default 2), wrap >= 0 (default 0) |
| `comma_first`, `compact` | Boolean-equality validation, default false |
| `right_margin` | `None` or integer coercion >= 10, but active filter raises `NotImplementedError`; preserve this failure initially |
| Unknown `**options`, `indent_char` | Supported reference behavior (Q71–Q72): retain unknown keys without promising effects; validation overwrites `indent_char` from `indent_tabs`, while direct stack building consumes an explicit value with the other required keys present |

Note `x in [True, False]` validation accepts values equal to booleans, not
only instances of `bool`; messages and coercion quirks are observable.

### Lexer, keywords, filters, and errors

- **Supported:** `lexer.tokenize`, `Lexer.get_default_instance`,
  `default_initialization`, `clear`, `set_SQL_REGEX`, `add_keywords`,
  `is_keyword`, `get_tokens`. `SQL_REGEX`, `PROCESS_AS_KEYWORD` and
  `KEYWORDS`, `KEYWORDS_COMMON`, `KEYWORDS_ORACLE`, `KEYWORDS_MYSQL`,
  `KEYWORDS_PLPGSQL`, `KEYWORDS_HQL`, `KEYWORDS_MSACCESS`,
  `KEYWORDS_SNOWFLAKE`, `KEYWORDS_BIGQUERY` are needed by the documented lexer
  customization example. Regex precedence, ordered keyword dictionaries,
  in-place mutations, initialization/restoration, lazy error timing and the
  successor/upstream isolation boundary require explicit tests. The current
  split observes upstream configuration until the separately planned switch.
- **Excluded as direct APIs:** `keywords.DelimitedSpans` and
  `keywords.find_delimited_spans` (Q80–Q81). Their effect on supported
  tokenization and scaling remains required. Additional ambiguous internal
  span/configuration attributes require individual adjudication if discovered;
  supported configuration methods and dictionary mutations remain in scope.
- **Supported:** the `engine` exports `FilterStack`, `StatementSplitter`, and
  `grouping`, and the `filters.__all__` classes `AlignedIndentFilter`,
  `IdentifierCaseFilter`, `KeywordCaseFilter`, `OutputPHPFilter`,
  `OutputPythonFilter`, `ReindentFilter`, `RightMarginFilter`,
  `SerializerUnicode`, `SpacesAroundOperatorsFilter`, `StripCommentsFilter`,
  `StripTrailingSemicolonFilter`, `StripWhitespaceFilter`, and
  `TruncateStringFilter`. Include `FilterStack(strip_semicolon=...)`,
  `preprocess`, `stmtprocess`, `postprocess`, `enable_grouping`, `run`, and
  `StatementSplitter.process`. Preprocessors transform `(type, text)` streams;
  statement filters mutate a statement; postprocessors return replacements.
  Test ordering, generator behavior, grouping, state, and restoration.
- **Supported (Q56–Q59):** `filters.output.OutputFilter` construction/subclassing,
  explicitly including `_process(stream, varname, has_nl)` as a subclass seam;
  `ReindentFilter.leading_ws` reads, `ReindentFilter.nl`, and
  `AlignedIndentFilter.nl` calls, preserving their distinct behavior.
- **Supported import paths (Q11–Q12, Q74–Q79):** `engine.filter_stack.FilterStack`,
  `engine.statement_splitter.StatementSplitter`, and the listed classes under
  each of `filters.aligned_indent`, `reindent`, `right_margin`, `output`,
  `tokens`, `others`. See the decision tables for the exact per-module class
  lists. Require identity with package-level exports where present; this does
  not support every helper in those modules.
- **Supported:** `exceptions.SQLParseError` is an owned class family. Preserve
  exceptions and messages at public boundaries, including formatting validation,
  grouping limits, translated recursion errors, `TypeError` for unsupported
  lexer inputs, decoding errors, and the unfinished `NotImplementedError`.
  The lexer reads text streams, decodes bytes with explicit encoding or UTF-8
  followed by `unicode-escape`; laziness and stream position matter.

### CLI, hook, and outside scope

**Supported:** successor commands `fast-sqlformat` and `python -m
fast_sqlparse` accept upstream's `filename` (`-` means stdin), `-o/--outfile`,
`--in-place`, `--version`, `-h/--help`, `-k/--keywords`, `-i/--identifiers`,
`-l/--language`, `--strip-comments`, `-r/--reindent`, `--indent_width`,
`--indent_after_first`, `--indent_columns`, `-a/--reindent_aligned`,
`-s/--use_space_around_operators`, `--wrap_after`, `--comma_first`,
`--compact`, and `--encoding`. Preserve argument parsing and quirks such as
`type=bool` for the last two boolean-valued options. Test stdin and output
encoding, files, stdout/stderr, exit statuses, and formatting before opening
destinations. Multiple input files require `--in-place`, cannot use `-o`, and
continue after per-file errors; `--in-place` rejects stdin. Distinct command
names are intentional. Help/usage identify `fast-sqlformat`; preserve applicable
option descriptions and defaults. `--version` prints only the successor version
(Q25), whose actual release number remains a later decision.

**Supported, confirmed 2026-11-05:** an equivalent pre-commit hook, based on
upstream `.pre-commit-hooks.yaml` and `docs/source/ui.rst`: Python environment,
SQL file selection, default in-place reindentation, customizable args and file
effects. Hook ID and executable entry are `fast-sqlformat`, with default
`--in-place --reindent` args (Q26); choose an example revision when an actual
release/commit is selected. Verify real pre-commit installation and invocation in
a clean test. Direct `cli.create_parser()` and `cli.main(args=None)` are supported
(Q23–Q24), including parser exits, return codes and effects.

**Excluded:** validation, semantic AST/dialect analysis or optimization,
transparent `sqlparse` namespace replacement, cross-package class or mutable
lexer-state interchangeability, guaranteed arbitrary private monkeypatching,
true bounded-memory streaming, and a requirement for native execution of every
feature. **Deferred:** macOS/Windows builds, testing and support to
[issue #49](evidence-access.md#historical-development-records); PyPy and
free-threaded Python are outside the initial target, with no later commitment.
Initial full release acceptance is Linux CPython 3.10–3.14, individually observed.

## Successor-targeted upstream testing

No successor-targeted runtime test has been executed. S1 now provides the separate
suite copy, tokenizer-based namespace adaptation, 540-node ledger, and source
manifest in the [S1 report](successor-s1-source-adoption.md). For each stage,
retain an adaptation manifest
mapping every upstream node ID to its adapted node ID, source transformation,
stage applicability, and reason for each excluded or changed case. Rewrite
imports using an auditable syntax-aware transform plus reviewed explicit edits
for dynamic imports, strings, monkeypatch targets, CLI/module subprocesses and
fixtures. Replace `sqlparse` references with corresponding `fast_sqlparse`
symbols only for the successor run; preserve original assertions and xfail
markers unless a recorded, approved migration difference requires an edit.
Keep the archive and the independent upstream baseline untouched. Do not alias
`sys.modules['sqlparse']` to the successor: it hides accidental upstream
dependencies and can corrupt identity/coexistence checks.

Run the adapted suite outside the upstream source root, against a freshly built
and installed successor in a clean environment. At startup and in subprocesses,
assert `fast_sqlparse.__file__` and relevant submodules resolve inside that
installation. For each stage, assert the origin and actual use of the objects
and operations delivered by that stage, without requiring later APIs:

| Stage | Minimum successor-targeted origin and execution checks |
| --- | --- |
| 1a. First owned-foundation checkpoint (#54 S1–S4) | Delivered `Token`/base tree classes, token types, utilities, `Lexer`, `SQLParseError`, public tokenization and customization; preserve and separately test existing split's upstream-lexer behavior. Do not require later filter-stack/grouping APIs for this checkpoint. |
| 1b. Remaining execution infrastructure (#54 S5) | Add owned `Statement`, `FilterStack`, `StatementSplitter`, delivered custom filter instances and their actual execution/origins; verify ungrouped segmentation/filter contracts before public grouped parsing. |
| 2. Parsing and trees | Stage 1 plus actual parse/stream operations, successor statement and token classes, tree behavior and `_pprint_tree` |
| 3. Formatting | Stages 1–2 plus actual formatting, filters and serialization |
| 4. CLI and independence | Stages 1–3 plus installed `fast-sqlformat`, `python -m fast_sqlparse`, and the installed pre-commit hook; test the owned-lexer split transition and operation without upstream |
| Full release | All applicable stage checks together, plus the remaining full-release acceptance requirements in the specification |

Audit adapted tests for remaining upstream imports and subprocess targets; fail
closed except explicitly declared oracle-only references. For each stage, include
a negative control that deliberately points an applicable adapted import or, when
available, a CLI subprocess at upstream and confirms the guard fails. For oracle
differentials and coexistence, use separate explicit reference imports or processes,
never substitute reference instances into the successor family. Run a second
clean install without upstream for the final independence gate.

Report baseline and successor **independently**: source/archive digest,
environment, installation/build and import provenance, adaptation manifest and
hash, exact commands, collected node IDs/count, selected/excluded node IDs and
reasons, executed counts, pass/fail/skip/xfail/xpass and failure details. Treat
unexpected passes explicitly, and require investigation rather than silently
equating xfail with compatibility. Reconcile adapted coverage against all 540
reference node IDs and disclose newly added targeted tests separately. The
contract allows approved namespace/command migration differences only; add
structural comparisons and explicit witnesses for behavior such as cached values,
parent links, identity and mutation. Per-stage results do not imply full release
or native/performance acceptance.

## Decisions for synthesis

Issue #54 resolves the inventoried helpers/imports, metadata, hook identity and
grouping attributes in the linked decision tables. Q73 requires explicit
behavioral assertions for all three upstream xfail/xpass observations, while
retaining original marks and reporting each outcome separately in the adapted
suite. Assign adapted cases/exclusions at node level to these decisions; a
case calling an excluded helper cannot justify excluding its supported public
observations wholesale.

The [synthesis](sqlparse-full-surface-assessment.md) records the conditional
roadmap recommendation and revised estimate. This inventory does not approve
implementation. Remaining execution decisions include actual release versions,
hook example revision, new operation-specific acceleration targets after profiling,
and any additional ambiguous symbols discovered during adoption/test adaptation.
