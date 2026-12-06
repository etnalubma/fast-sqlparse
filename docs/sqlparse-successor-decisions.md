# Milestone 2: sqlparse successor decisions

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Status: accepted on 2026-11-04 after five interview rounds, clarification of
the CLI decision, and final confirmation. Documentation was subsequently
authorized. This records a future product contract, not implemented coverage.

Review amendment (2026-11-05): the maintainer named this roadmap Milestone 2,
approved the lexer transition, successor-targeted upstream testing, a fresh split
performance gate, and Linux-only initial acceptance. macOS and Windows are
deferred to [issue #49](evidence-access.md#historical-development-records).
During [issue #50](issue-50-surface-inventory.md), the maintainer included an
equivalent pre-commit hook in the initial release and confirmed that undocumented
importable internals need individual scope decisions. The issue #54 amendment
below resolves the inventoried scope and hook naming.
The subsequent issue #50 review confirmed support for calling
`TokenList._pprint_tree()` with reference-compatible arguments and output;
other private methods remain subject to individual scope decisions. This does
not guarantee arbitrary private replacement or internal monkeypatching.

The [assessment](sqlparse-full-surface-assessment.md) records inspected evidence;
the [specification](sqlparse-successor-spec.md) defines deliverables; the
[plan](sqlparse-successor-plan.md) orders execution. The architecture decision is
[ADR 0004](adr/0004-python-owned-successor-objects.md).

## Accepted decisions

1. **Product destination:** cover the public functions, token-tree inspection and
   mutation, lexer customization, filter extensions, and CLI. Own maintenance;
   introduce native acceleration selectively rather than require an all-Rust engine.
2. **Behavioral baseline:** preserve sqlparse 0.6.1 observable behavior, including
   quirks and failures. Deliberate incompatibilities require explicit decisions.
3. **Milestone separation:** assess and finish Milestone 1 under its existing
   criteria. This expansion has its own roadmap and acceptance contract.
4. **Implementation ownership:** eventually ship and maintain attributed copies
   of necessary Python components. The upstream dependency may remain during
   transition; preserve provenance and applicable license notices.
5. **Object model:** initially retain Python-owned, reference-compatible token
   objects. Require compatibility and performance evidence before replacing
   them with Rust-owned objects.
6. **Python namespace:** adoption uses explicit import migration to
   `fast_sqlparse`, including corresponding submodules. Transparent replacement
   of the `sqlparse` namespace is a separate future decision.
7. **Extension boundary:** support public APIs, documented object behavior,
   lexer customization, and exported extension contracts. Arbitrary private
   replacement and internal monkeypatching are outside the initial guarantee;
   classify ambiguous surfaces individually.
8. **Delivery order:** establish owned foundations, parsing/trees, formatting,
   then CLI/release integration. Use early experiments and later measured
   optimization; new speedups are not prerequisites for compatibility acceptance.
9. **Evidence baseline:** evaluate the complete pinned upstream suite, record
   applicability and exclusions, and add differential evidence for behavior the
   suite does not adequately establish. Run an independently verified
   successor-targeted suite separately from the upstream baseline; passing
   upstream's own tests against upstream alone is insufficient.
10. **Performance contract:** report compatibility, native coverage, timing, and
    memory separately. Re-establish the existing frozen split performance criterion
    on the Milestone 2 release build; set new operation-specific targets only after
    measurement.
11. **Customization:** supported custom lexers and filters may execute through
    owned Python components. Verify changes and restoration so acceleration
    never bypasses customization.
12. **Platform target:** initially support CPython 3.10–3.14 on Linux, with
    observed test and clean installed-package evidence for each version. Defer
    macOS and Windows builds, testing, and support claims to issue #49. PyPy and
    free-threaded Python are outside the initial target. Milestone 1 retains its
    separate, unchanged platform acceptance criteria.
13. **Coexistence:** both distributions may be installed, but their token
    classes, objects, exceptions, and lexer configurations are separate families.
    Cross-package object interchangeability is not promised; custom extension
    imports must migrate too. When split switches to the owned lexer, upstream
    lexer customization no longer affects it. Document that transition for future
    maintainers and migrate configurations to `fast_sqlparse.lexer`. The
    maintainer reports no current library users at this decision point.
14. **Runtime independence:** a release claiming full successor coverage must
    operate without upstream sqlparse installed at runtime. Keep the pinned
    upstream package as a development/test reference.
15. **Divergences:** record each approved behavior-changing fix with a witness,
    regression, old/new behavior, compatibility impact, release notes, and an
    appropriate version boundary. Do not introduce a global legacy/corrected
    mode initially. Output-preserving resource improvements need not diverge.
16. **CLI names:** expose `fast-sqlformat` and `python -m fast_sqlparse`, with
    compatible agreed arguments and behavior. These are future entry points,
    not currently installed commands. Distinct names avoid competing with
    upstream's `sqlformat` executable in one environment.
17. **Completeness accounting:** classify every discovered surface as supported,
    intentionally excluded, or deferred; require decisions for ambiguous APIs.
    Preserve unfinished-feature failures initially, rather than silently implement
    different behavior. Publish exclusions alongside coverage claims.
18. **Migration examples:** require reproducible inspection, mutation,
    customization, filtering, formatting, and CLI workflows. Claim third-party
    compatibility only for integrations actually tested.
19. **Staged releases:** allow useful releases of completed stages with explicit
    scope, gaps, dependency status, and native coverage. Reserve the full-library
    successor claim for the complete agreed acceptance boundary and explicitly
    identify its initial Linux platform scope.
20. **Feasibility checkpoint:** first inventory the complete surface and tests,
    experiment with the native-to-Python parsing bridge and formatting, assess
    dependency removal, and revise effort estimates. Require a go/no-go review
    before committing to the complete implementation roadmap.

## Authorization and uncertainty

The user confirmed the consolidated plan and authorized these documents.
The original documentation task did not perform production implementation,
feasibility execution, issue publication, commits, or release publication. The
review amendment separately authorized creation of issue #49.
The initial 1–2 engineer-week checkpoint budget and 3–6 engineer-month hybrid
estimate were provisional planning assumptions, not measured delivery commitments.
The issue #54 amendment below supersedes the delivery estimate.

## Issue #54 feasibility amendment — 2026-11-06

The maintainer approved interview decisions Q1–Q94 and then authorized the
documentation synthesis. The numbered groups below retain the interview IDs for
traceability. These are required future contracts, not implemented coverage.

### Direction and approval gates (Q1–Q4, Q91–Q94)

- **Q1:** a maintained, independent successor has value even if its initial
  parsing/formatting performance resembles the reference; retain native split.
- **Q2:** no-go for shipping the current reference-backed parsing prototype;
  conditional go for a future production bridge investigation. Native parsing
  acceleration is optional and outside the first compatibility release's critical
  path. Shipping it requires owned-baseline compatibility and end-to-end timing
  and memory evidence; operation-specific thresholds remain to be set after
  profiling. A rejected bridge does not reject the successor.
- **Q3:** decide the inventoried ambiguous APIs individually, as recorded below.
- **Q4/Q91:** separate compatibility/independence delivery from optional
  acceleration. Plan **12–24 engineer-weeks** for one experienced engineer working
  substantially full-time; this is judgment-based, not measured throughput or a
  deadline. The [plan](sqlparse-successor-plan.md#revised-effort-and-first-checkpoint)
  records the 11–21-week workstream subtotal and integration allowance.
- **Q92:** the first proposed implementation checkpoint delivers the attributed
  owned foundation, public tokenization, family/configuration isolation, applicable
  successor-targeted tests and a negative import-origin control. Existing split
  continues to observe upstream configuration. Re-estimate after this checkpoint.
- **Q93:** foundation precedes parsing → formatting → CLI/hook; a separate complete
  owned-fallback branch enables the atomic split transition. All surfaces and the
  transition precede whole-package independence and final Linux/performance gates.
- **Q94:** conditional go for that staged roadmap is a recommendation. Publishing
  implementation tickets, starting production implementation, or committing to
  the complete build requires separate authorization. Issue #54 authorizes the
  assessment documentation, not those actions, commits, PRs or releases.

### Callable navigation, pipeline and utility APIs

All names are under `fast_sqlparse`. Supported calls preserve reference
arguments/defaults, return values, mutation, lazy failure timing and errors where
applicable, using owned classes/types. This does not promise arbitrary replacement
of internal methods or cross-package object interchangeability.

| Interview decision | Supported surface and boundary |
| --- | --- |
| Q5 | `sql.TokenList.token_next_by` |
| Q6 | `sql.TokenList.token_matching` |
| Q7 | `sql.TokenList.token_not_matching` |
| Q8 | Importable/subclassable `sql.NameAliasMixin`; public methods on compatible token-list subclasses, not unrelated classes supplying replacement `_get_first_name` implementations |
| Q9 | `formatter.validate_options`, including coercion, validation order, mutation and return of the supplied mapping |
| Q10 | `formatter.build_filter_stack`, including stack configuration and direct-call argument behavior |
| Q11 | `engine.filter_stack.FilterStack`, identical to the class exported by `engine` |
| Q12 | `engine.statement_splitter.StatementSplitter`, identical to the class exported by `engine` |
| Q13 | `utils.remove_quotes`; no new SQL unescaping; preserve `None` and empty-string behavior (`IndexError`) |
| Q14 | `utils.split_unquoted_newlines`; string conversion, quoted CR/LF handling and malformed quotes |
| Q15 | `utils.imt`; instance, match and token-type comparisons |
| Q16 | `utils.recurse`; child-first traversal and excluded classes |
| Q17 | `utils.consume`; iterator advancement, including `n=None`, return behavior and errors |
| Q18 | `utils.offset`; retain its lack of restoration if the context body raises |
| Q19 | `utils.indent`; retain its default increment and lack of restoration if the context body raises |

Exception-safe context restoration would be a separate approved correction with
an old/new witness, not an incidental adoption change.

### Identity, exports, typing, CLI and hook

| Decision | Required successor behavior |
| --- | --- |
| Q20 | `__version__` identifies the successor distribution version; identify the 0.6.1 behavioral reference separately. Actual release number remains undecided. |
| Q21 | `__all__` contains `split`, `parse`, `parsestream`, `format`, `cli`, `engine`, `filters`, `formatter`, `sql`, `tokens`. Including the four operations is an explicit difference from upstream's module-only list. |
| Q22 | Distribute `py.typed` and retain adopted public-entry-point annotations rewritten to owned classes. No fully annotated-library promise or new runtime input restrictions. |
| Q23 | Callable `cli.create_parser()` returning the compatible configurable argument parser with successor command identity |
| Q24 | Callable `cli.main(args=None)`; preserve explicit argv, process-argv default, return codes, parser exits and effects |
| Q25 | Help/usage identify `fast-sqlformat`; `--version` retains version-only output using the successor version. Preserve applicable option names/defaults/descriptions and behavior. |
| Q26 | Hook ID and executable entry are `fast-sqlformat`; Python environment, SQL selection, default `--in-place --reindent`, customizable args. Select example revision when an actual release/commit is chosen; verify installed invocation and file effects. |

### Direct grouping APIs

Support `engine.grouping.group` (Q27), including ordered passes, in-place mutation,
returned statement and errors. Each pass below is also independently callable;
this does not promise that arbitrary pass orders reproduce `parse()`.

| Decision | Function | Decision | Function |
| --- | --- | --- | --- |
| Q28 | `group_brackets` | Q29 | `group_parenthesis` |
| Q30 | `group_case` | Q31 | `group_if` |
| Q32 | `group_for` | Q33 | `group_begin` |
| Q34 | `group_typecasts` | Q35 | `group_tzcasts` |
| Q36 | `group_typed_literal` | Q37 | `group_period` |
| Q38 | `group_as` | Q39 | `group_assignment` |
| Q40 | `group_comparison` | Q41 | `group_identifier` |
| Q42 | `group_over` | Q43 | `group_arrays` |
| Q44 | `group_operator` | Q45 | `group_identifier_list` |
| Q46 | `group_comments` | Q47 | `group_where` |
| Q48 | `group_aliased` | Q49 | `group_functions` |
| Q50 | `group_order` | Q51 | `align_comments` |
| Q52 | `group_values` | — | — |

### Grouping data and filter helpers

| Decision | Surface | Guarantee |
| --- | --- | --- |
| Q53 | `engine.grouping.T_NUMERICAL` | Read access; reference tuple contents/order using owned types |
| Q54 | `engine.grouping.T_STRING` | Same read-access boundary |
| Q55 | `engine.grouping.T_NAME` | Same read-access boundary |
| Q56 | `filters.output.OutputFilter` | Import, construction and subclassing, explicitly including `_process(stream, varname, has_nl)` as a subclass seam; preserve state, variable naming, mutation and lazy processing/errors |
| Q57 | `ReindentFilter.leading_ws` | Read-only computed property |
| Q58 | `ReindentFilter.nl(offset=0)` | Callable newline-token helper, including zero-clamping |
| Q59 | `AlignedIndentFilter.nl(offset=1)` | Callable helper with its distinct offset/alignment behavior |
| Q60 | `tokens._TokenType` | Direct construction/subclassing intentionally excluded; canonical hierarchy, dynamic descendants, caching, aliases, parents and membership remain supported |

The tuple guarantees do not include reassignment as a customization mechanism.
Documented `MAX_GROUPING_DEPTH` and `MAX_GROUPING_TOKENS` remain writable
configuration, including `None` to disable.

The following class attributes support read access with reference values and
owned token types. Replacing built-in class attributes is not a guaranteed
customization mechanism; custom classes can still be passed to `group_tokens`.

| Decision | Class in `sql` | Attributes |
| --- | --- | --- |
| Q61 | `TypedLiteral` | `M_OPEN`, `M_CLOSE`, `M_EXTEND` |
| Q62 | `Parenthesis` | `M_OPEN`, `M_CLOSE` |
| Q63 | `SquareBrackets` | `M_OPEN`, `M_CLOSE` |
| Q64 | `If` | `M_OPEN`, `M_CLOSE` |
| Q65 | `For` | `M_OPEN`, `M_CLOSE` |
| Q66 | `Where` | `M_OPEN`, `M_CLOSE` |
| Q67 | `Over` | `M_OPEN` |
| Q68 | `Having` | `M_OPEN`, `M_CLOSE` |
| Q69 | `Case` | `M_OPEN`, `M_CLOSE` |
| Q70 | `Begin` | `M_OPEN`, `M_CLOSE` |

### Formatting quirks and baseline marks

- **Q71:** retain permissive unknown-option handling. The validator retains
  unrecognized keys; acceptance does not imply that they have an effect.
- **Q72:** validation overwrites `indent_char` according to `indent_tabs`;
  direct `build_filter_stack` consumes an explicit value with its other required
  keys present. Preserve both paths, without adding a public `format` override.
- **Q73:** keep upstream marks in the adapted suite and separately assert the
  observed behaviors of active `right_margin` (`NotImplementedError`), the Python
  multi-statement extra quoted whitespace line, and the successful comment/newline
  regression currently marked xfail upstream. Report xfail/xpass separately;
  neither mark can hide a successor behavioral mismatch.

### Filter submodule paths

Each listed class is identical to its package-level export where one exists.
Supporting the paths does not support every helper inside those modules.

| Decision | Module under `fast_sqlparse.filters` | Supported classes |
| --- | --- | --- |
| Q74 | `aligned_indent` | `AlignedIndentFilter` |
| Q75 | `reindent` | `ReindentFilter` |
| Q76 | `right_margin` | `RightMarginFilter` |
| Q77 | `output` | `OutputPythonFilter`, `OutputPHPFilter`, `OutputFilter` |
| Q78 | `tokens` | `IdentifierCaseFilter`, `KeywordCaseFilter`, `TruncateStringFilter` |
| Q79 | `others` | `SerializerUnicode`, `SpacesAroundOperatorsFilter`, `StripCommentsFilter`, `StripTrailingSemicolonFilter`, `StripWhitespaceFilter` |

### Individually excluded internal APIs

These can remain present internally. Exclusion means no independent direct-call,
construction, or override guarantee; their effects through supported operations
remain required. `_pprint_tree` and `OutputFilter._process` are explicit supported
exceptions, not covered by this exclusion.

| Decision | Excluded surface | Required observable seam |
| --- | --- | --- |
| Q80 | `keywords.DelimitedSpans` direct construction/use | Tokenization, malformed delimiter behavior and scaling |
| Q81 | `keywords.find_delimited_spans` direct calls | Same tokenization seam |
| Q82 | `Token._get_repr_name` | repr and pretty-print output |
| Q83 | `Token._get_repr_value` | repr and pretty-print output |
| Q84 | `TokenList._groupable_tokens`, including specialized overrides | Grouping |
| Q85 | `TokenList._token_matching` | Supported navigation |
| Q86 | `TokenList._get_first_name` | Supported name/alias methods |
| Q87 | `TokenList._get_repr_name` | repr and pretty-print output |
| Q88 | `engine.grouping._group` | Supported grouping passes |
| Q89 | `engine.grouping._group_matching` | Supported grouping passes and limits |
| Q90 | `engine.grouping._is_delimiter` | Supported grouping passes |

Other internal methods are not silently classified by this list. If implementation
or test adaptation discovers an additional ambiguous boundary, identify the exact
symbol and seek an individual decision before claiming its support or exclusion.
