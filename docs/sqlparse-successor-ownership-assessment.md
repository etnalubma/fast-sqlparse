# Milestone 2 feasibility: ownership and split transition

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Status: Phase 0 assessment for [issue #53](evidence-access.md#historical-development-records),
based on source inspection. The layout, transition steps, and test designs below
are proposals for implementation after the feasibility checkpoint, not implemented
features or new release decisions. They follow the accepted
[specification](sqlparse-successor-spec.md), [plan](sqlparse-successor-plan.md),
and [ADR 0004](adr/0004-python-owned-successor-objects.md). They do not authorize
production implementation or change Milestone 1 acceptance.

## Finding and evidence

An attributed Python-owned fallback is a plausible route to independence, but it
must own the complete execution chain, not just replace one import. Today
[`python/fast_sqlparse/__init__.py`](../python/fast_sqlparse/__init__.py) imports
`sqlparse`, its lexer and tokens at module import. It snapshots the upstream
default lexer, delegates fallback to `sqlparse.split`, and maps native token
kinds to upstream token-type objects. [`pyproject.toml`](../pyproject.toml)
declares `sqlparse==0.6.1` as a runtime dependency. The current wheel therefore
cannot establish upstream-independent operation.

The reference implementation inspected is the locked 0.6.1 installation. Its
`split` constructs a `FilterStack`, which calls the default lexer, statement
splitter, token/statement classes, and optional semicolon filter. The filter
stack translates `RecursionError` to `SQLParseError`. The lexer reads
`TextIOBase` streams, decodes bytes with a supplied encoding or UTF-8 followed
by `unicode-escape` fallback, and raises `TypeError` for unsupported inputs.
Its lexer, keywords and statement splitter also appear in the independently
hashed [selected upstream inventory](../benchmarks/reference-0.6.1/upstream/provenance.json).
That inventory is not the complete source or test suite; issue #50 must acquire
and classify the complete suite separately.

This is an architecture and dependency assessment, not a completed prototype,
upstream-suite run, no-upstream installation, or measured compatibility result.
The [full-surface assessment](sqlparse-full-surface-assessment.md) and
[COMPATIBILITY.md](../COMPATIBILITY.md) retain their existing evidence scope.

## Proposed source ownership and distribution

Use `fast_sqlparse` as the only successor runtime namespace; retain upstream's
module-shaped public paths where required by the surface inventory. Proposed
paths, subject to the full inventory and checkpoint:

| Location | Responsibility and upstream-derived inputs |
| --- | --- |
| `python/fast_sqlparse/__init__.py` | Existing split wrapper plus owned parse, parsestream and format entry points; preserve signatures and dispatch semantics. Do not replace it wholesale with upstream's initializer. |
| `python/fast_sqlparse/{tokens,keywords,lexer,utils,exceptions,sql}.py` | Owned token hierarchy, lexer and defaults, utility behavior, exceptions, mutable token/statement classes. Rewrite internal imports into the successor namespace. |
| `python/fast_sqlparse/engine/` | Owned filter stack, statement splitter and grouping; split fallback needs lexer → splitter → statement construction and semicolon stripping even before grouped parsing is available. |
| `python/fast_sqlparse/filters/` and `formatter.py` | Owned token, statement, output and serializer filters and formatting validation/pipeline. Support documented extension contracts and filter state. |
| `python/fast_sqlparse/cli.py`, `__main__.py` | Owned CLI and module entry point; register `fast-sqlformat` in distribution metadata. Do not claim these exist yet. |
| `src/` and `scripts/generate_keyword_tables.py` | Existing native scanner/splitter and generated table; keep native implementation and source provenance independently auditable. The generator currently reads the pinned upstream inventory, not the installed package. |
| `benchmarks/successor-reference-0.6.1/upstream/` (proposed, development only) | Acquire the complete 0.6.1 suite and source in this fresh, versioned location with archive, commit and per-file hashes, license, applicability and acquisition instructions. Retain the installed `sqlparse==0.6.1` as a development/test oracle; do not package the oracle in the successor wheel. |

Copy only required reference components into the runtime tree with original
copyright and license headers intact, a source-to-owned-file manifest identifying
upstream paths, version, commit, hashes, local modifications and attribution,
and a documented update process. The existing 0.6.1 inventory identifies commit
`09dbe1eec31ed1b3cd05366748865f11ba427d32` and archive SHA-256
`79939c629412a69f7328d09486b5cf7c7180fb91a22367dc9f7ba09c0c25b02d`;
verify any newly acquired complete archive and file mapping independently.

Upstream's [BSD-3-Clause license](../benchmarks/reference-0.6.1/upstream/LICENSE)
requires retention of its copyright, conditions and disclaimer in source, their
reproduction in documentation or other materials for binary distributions, and
prohibits unauthorized endorsement. Preserve any additional applicable notices
discovered in copied material, including upstream's Pygments-related source
attributions; audit the complete acquired sources rather than assume the selected
inventory is exhaustive. The project's [MIT license](../LICENSE) remains
applicable to project-owned material and does not replace upstream notices.
Include third-party notices in both wheel and sdist and verify their actual
contents. Final packaging/notice placement is an implementation decision.

### Import and dependency audit

The following are reference import edges to rewrite or replace, not an assertion
that these proposed modules already exist. Include dynamic imports, entry points,
package data and installed metadata in the eventual audit:

| Surface | Reference/current edges that must become owned |
| --- | --- |
| Current public split and private diagnostics | `sqlparse.split`, `sqlparse.lexer`, `sqlparse.tokens`; `_native` remains the package's own extension. |
| Lexer and split fallback | `lexer` → `keywords`, `tokens`, `utils`; `keywords` → `tokens`; `engine.filter_stack` → lexer, grouping, splitter, exceptions and semicolon filter; splitter → `sql`, `tokens`. Resolve transitive imports even if grouping is disabled for split. |
| Token trees and parsing | `sql` → tokens/utilities; grouping → sql, tokens, exceptions/utilities; parse/parsestream → filter stack. Preserve owned class identity, object links, mutation, and recursion/resource behavior. |
| Formatting and extensions | `formatter` → filters/exceptions; filters → sql, tokens, utilities and other filters; filter stack orchestrates pre-, statement- and post-processing. User-provided filters must import successor classes/types. |
| CLI and module execution | Reference `cli` imports `sqlparse` and its exception; `__main__` imports `sqlparse.cli`. Point both successor entry points and calls to owned modules; inspect version display, stdin/files, output and error handling. |
| Development and evidence | Tests and `benchmarks/` intentionally import the reference for independent comparisons; the generator reads checked-in upstream source. These are not runtime package dependencies and must not be pulled into installed runtime paths. |

The final whole-package audit must cover the complete issue #50 surface matrix,
including public and extension submodules, rather than assuming this map is an
exhaustive per-symbol inventory. Scan built artifacts and metadata as well as
source; exercise lazy and exceptional branches with upstream unavailable.

## Owned split semantics and routes

The default native path must retain exact split behavior and native routing for
ordinary UTF-8-representable strings under the applicable default lexer, including
malformed SQL and both boolean strip modes. The Python wrapper currently routes
non-strings, non-boolean `strip_semicolon`, non-default lexer snapshots, missing
extensions, native `Exception`s, and `None` native results to reference fallback;
PyO3's `UnicodeEncodeError` sends lone-surrogate strings there too. A Rust panic
is not swallowed by the `except Exception` handler. Preserve observable failure
and routing requirements while replacing the fallback with owned execution;
verify the existing failure tests rather than assuming a native failure is safe.

The owned Python path needs the reference's lexer, splitter, statement and
semicolon-filter behavior, including both boolean and non-boolean option
truthiness and its evaluation timing/count. Compare positional/keyword binding,
return type and order, decoding and errors, `TextIOBase` consumption from a
nonzero position, invalid encodings and objects, embedded NUL, lone surrogates,
missing extension, native error/unsupported result, and both strip modes. Use
fresh streams/side-effectful arguments for each oracle call. Preserve built-in
exception types and intentional messages; compare successor-owned library
exceptions by corresponding class and message, since upstream and successor
exception classes are separate. Exception timing matters for public iterators.

The owned lexer must expose separate default singleton state, initialized from
owned regex/keyword definitions and owned token types. Configuration detection
must catch `clear`, `set_SQL_REGEX`, `add_keywords`, `default_initialization`,
and registered dictionary mutations including same-size value replacement; a
pristine snapshot must work even if the singleton was customized before the
first split. Supported custom configurations run through the owned Python path,
not the native default scanner, until an equivalent native customization path is
proved. Restore defaults and native routing after changes. Concurrent mutation,
arbitrary monkeypatching and private-attribute replacement remain outside the
existing guarantee; exercise repeated/concurrent calls with stable configuration.

Token types are a hierarchy with aliases, cached children and parent links;
splitter and filters use identity and membership operations. Own the whole type
family and ensure the lexer, keyword dictionaries, native-kind mapping, tree
objects and filters use the same family. Upstream `_TokenType` is tuple-derived,
so values from distinct families can compare equal even when they are not the
same objects; equality alone does not prove family isolation. Test identity,
class origin, aliases, parents, hierarchy and behavior within each family.
Custom filters and regex/keyword actions must migrate their imports; do not rely
on mixing upstream and successor token classes, exceptions or mutable objects.

## Staged switch and migration

1. **Before the switch:** introduce owned components behind separate paths while
   split continues to observe the upstream default lexer and use the existing
   upstream fallback. Run the existing customization and restoration tests,
   including pre-first-call and same-size changes, plus ordinary native-route
   assertions. Separate owned state must not mutate upstream state. A staged
   release must accurately state its remaining upstream runtime dependency.
2. **Switch as one documented release boundary:** move split's configuration
   snapshot, pristine default, token actions and Python fallback together to the
   owned family. Compare owned fallback with an independently configured 0.6.1
   oracle on inputs, errors and behavior; compare native behavior under owned
   defaults. Tests must establish that changing upstream state no longer changes
   successor results or routes, while changing successor state affects successor
   splitting and selects the Python path; restoration recovers native routing.
   Also verify the reverse: successor customization does not change upstream
   tokenization/splitting. Choose witnesses whose reference tokenization and/or
   statement boundary demonstrably changes, not just a route label.
3. **Release migration:** record the actual last upstream-state-observing version
   and first owned-state-observing version in release notes, maintenance docs,
   and migration guidance when selected; no version number is decided here.
   Before the boundary configure `sqlparse.lexer.Lexer.get_default_instance()`
   and `sqlparse.tokens`; after it configure the corresponding
   `fast_sqlparse.lexer.Lexer.get_default_instance()` and
   `fast_sqlparse.tokens`, including keyword dictionaries and regex actions.
   Re-import custom filter base/classes, token types and exceptions from the
   successor namespace. Restore each package's own default in `finally` blocks.
4. **After the switch:** retain tests for the old release behavior against the
   actual pre-switch build and for the new release against the switched build;
   label versions, environments and results. Run coexistence tests with both
   installed and independently restored, then run no-upstream tests. Do not
   silently reinterpret a historical upstream-state test as an owned-state test.

The approved state transition is the exception to the existing split-only
customization boundary. It does not waive Milestone 1's independent historical
acceptance, authorize additional behavior changes, or imply a full-successor
release as soon as split switches.

## Evidence and diagnostic migration

| Evidence seam | Required transition work |
| --- | --- |
| `_split_with_backend` | Keep call-scoped actual execution evidence. If the current `reference` label changes for owned Python fallback, migrate every assertion, summary, minimizer and report schema consistently; distinguish owned fallback from native and from any transitional upstream delegation. Test missing extension and forced fallback independently. `_debug_backend()` remains deprecated and does not establish routing. |
| `_tokenize_native` | Map native kinds to owned canonical types after the switch. Replace direct cross-package token-object equality in tests and `benchmarks.acceptance` with an explicitly checked canonical hierarchical path plus exact value/order; test each family and native mapping locally for identity, aliases, parent and membership semantics. Do not assume tuple equality establishes correct family. Preserve native-token unavailability as an error/exclusion, not a match. |
| Differential outcomes | Compare split outputs and builtin error types/messages exactly; map corresponding owned/upstream exception classes explicitly. Record input, options, configuration, both outcomes, class provenance and actual route for mismatches; retain original and minimized witnesses. Exercise owned fallback against an independent upstream oracle as well as default native behavior. |
| Successor-targeted upstream suite | Issue #50 must design an isolated, reproducible import adaptation for the complete applicable suite, distinct from its unmodified upstream baseline. Verify module paths and object/class origins, including lexer, tokens, filters, exceptions and CLI subprocesses, so a passing test cannot exercise the reference accidentally. Report collected/executed counts, exclusions, failures and adaptation provenance separately. Add coexistence tests outside any process-wide import aliasing. |
| Frozen and generated verification | Keep frozen 0.6.0 inputs/outputs, 0.6.1 oracle checks, both source inventories, hashes and historical reports intact. Update `benchmarks.acceptance` and dependent bounded/extended verification, migration, scaling and tests for owned types and route labels without relaxing integrity checks, case counts or strict failure conditions. Check generator provenance and compare owned default keyword behavior to generated native data; flag drift, do not regenerate history to hide it. |
| Performance | On the final release build after split-affecting changes, first establish frozen integrity, exact outputs, exact canonical native tokens and actual native routes for all 12 batches. Use the complete public-call release timing and aggregation protocol in [benchmarks/README.md](../benchmarks/README.md), including all 12 equally weighted ratios, ≥3× geometric mean, warnings and source/build/environment provenance. Update timing preflights and fingerprinting for changed wrapper, route labels, owned modules, oracle and build; run the 0.6.1 reference separately. Publish fresh evidence paths and all ratios; fallback equality is never native equivalence or permission to omit a batch. |

`benchmarks.acceptance check` validates frozen/reference integrity; `baseline`
is diagnostic and can succeed despite gaps; `strict` must fail on any fallback,
token mismatch/unavailability or split mismatch. Keep these distinct. Existing
reports and the current [performance evidence](../BENCHMARKS.md) describe their
original builds and do not establish the successor's results.

## Whole-package dependency-removal gate

Removing `sqlparse==0.6.1` from runtime metadata is the last step, not proof of
independence. Before claiming the full successor, all agreed foundations,
split/fallback, tokenization, parse/stream, trees and mutation, formatting,
filters, extensions and CLI must be owned and pass the applicable contract,
successor-targeted suite, differential and migration checks. Resolve all
remaining runtime imports, lazy imports and entry points, and maintain the pinned
oracle only as a development/test dependency. Verify the installed wheel and
sdist carry notices and correct runtime requirements; build/install metadata and
lock changes must agree.

For each Linux CPython 3.10–3.14, build the release artifact, create a fresh
isolated environment without system site packages or the checkout on the import
path, install the built wheel without installing the upstream oracle, and verify
distribution metadata, dependency consistency and that `sqlparse` cannot be
imported. Run supported operations from outside the checkout, including native
default split, explicitly Python-only split paths (surrogate, bytes/stream,
custom lexer and restoration), public tokenization, parse/stream and mutation,
format, filters, exceptions, `fast-sqlformat` and `python -m fast_sqlparse`.
Check installed module/extension paths and actual route. Exercise CLI stdin,
files, encoding, output, errors and file effects. Test sdist build/install and
license contents as well. Compare against oracle results generated separately,
or in a different environment with the pinned reference; do not install it into
the no-upstream environment. Record commands, artifact hashes, interpreter,
platform, import paths, output and failures for each actual run. Configuration
of a matrix alone is not observed platform evidence.

Also run a separate both-installed environment for state and class-family
isolation. Full acceptance additionally requires the Linux version matrix,
coverage classification, applicable test and resource evidence, and fresh
release performance gate in the [specification](sqlparse-successor-spec.md).
Milestone 1's separate cross-platform requirements remain unchanged.

## Risks and decisions for feasibility synthesis

- The complete source/surface and test inventory (#50) may expose additional
  imports, notices, APIs or hidden coupling; this map is not its substitute.
- Staging an owned object model alongside upstream split can accidentally mix
  families or use a shared lexer; test identity and both directions of isolation.
  Tuple-like token equality can mask this defect.
- Reimplementing fallback can change lazy failure timing, non-boolean option
  effects, decoding or recursion error classes even when normal SQL matches.
  Python-only and missing-extension paths need first-class differential coverage.
- Default-configuration detection and mapping may add public-call overhead;
  the ≥3× gate requires fresh measurement, not an inference from old results.
- Select exact source/test acquisition location, distribution notice placement,
  diagnostic route/schema naming and release version boundary during execution.
  Select an import-adaptation mechanism after #50's suite analysis; preserve
  independent reference and successor runs. These proposals do not decide them.
- Bridge and formatting feasibility (#51 and #52), complete-suite observations
  (#50), and the revised estimate and go/no-go synthesis (#54) remain separate
  work. This assessment supplies their ownership constraints, not their results.
