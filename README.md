# fast-sqlparse

**Rust-accelerated SQL splitting, with sqlparse-compatible parsing and formatting.**

[![Python: >=3.10](https://img.shields.io/badge/Python-%3E%3D3.10-blue)](https://github.com/etnalubma/fast-sqlparse/blob/master/pyproject.toml)
[![Reference: sqlparse 0.6.1](https://img.shields.io/badge/reference-sqlparse%200.6.1-blue)](https://github.com/etnalubma/fast-sqlparse/blob/master/COMPATIBILITY.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](https://github.com/etnalubma/fast-sqlparse/blob/master/LICENSE)

`fast-sqlparse` splits SQL scripts, parses them into editable token trees, and
formats SQL through a Python API and command-line tool. Rust accelerates statement
splitting and a restricted flat-SELECT formatting bundle; the package runs
independently of upstream sqlparse. Its behavioral
reference is **sqlparse 0.6.1**.

The accepted Linux release benchmark measured a **27.27× geometric-mean split
speedup** across all 12 frozen batches. This is a local, reduced-sampling result
with pyperf instability warnings; see [benchmarks](#benchmarks) for context.

[Installation](#installation) · [Examples](#quick-start) ·
[Benchmarks](#benchmarks) · [Compatibility](#compatibility-and-status) ·
[Development](#development) · [Documentation](#documentation)

## Why use it?

- **Faster batch splitting:** useful when splitting large SQL scripts is a
  bottleneck in migration tooling, script processing, or SQL ingestion.
- **A familiar API:** replace calls to `sqlparse.split()` with
  `fast_sqlparse.split()`, keeping the same arguments and ordered list of strings.
- **Compatibility first:** the pinned `sqlparse==0.6.1` reference defines input
  handling, statement boundaries, errors, and quirks. Supported inputs or lexer
  configurations outside the native path use the owned Python fallback.
- **Evidence you can inspect:** frozen inputs, exact-output checks, routing
  checks and upstream provenance are retained in the repository. Historical raw
  reports containing private metadata are restricted; public readers cannot
  independently inspect those captures. See [evidence access](docs/evidence-access.md).

### Available operations

| API or tool | Use | Implementation |
| --- | --- | --- |
| `split()` | Return a list of statement strings | Rust for default string inputs; Python compatibility fallback |
| `parse()` | Return a tuple of grouped `Statement` trees | Hybrid: native scanning for eligible default strings; Python segmentation, grouping and trees |
| `parsestream()` | Iterate lazily over grouped statements | Same hybrid path, preserving live lexer changes and Python compatibility routes |
| `format()` | Change case, indentation, comments, and layout | Rust for the restricted flat-SELECT/reindent-uppercase bundle; Python otherwise |
| `fast_sqlparse.lexer.tokenize()` / `Lexer` | Iterate over tokens and configure lexical rules | Python |
| `fast-sqlformat` / `python -m fast_sqlparse` | Format SQL from files or stdin | Same guarded native/owned formatter dispatch |

Mutable token trees, filters, grouping helpers, and a repository pre-commit hook
are also available. Parsing uses a resumable native token cursor for exact strings
with no encoding under the pristine default lexer. Supported non-string inputs,
encodings, lone surrogates and customization retain Python compatibility routes.
Parsing statement segmentation, grouping and public trees remain Python-owned.
Formatting uses Rust only for the [accepted narrow boundary](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/milestone-3-rust-migration.md#frozen-115-production-boundary).
The split speedup is separate from the [final formatter evidence](https://github.com/etnalubma/fast-sqlparse/blob/master/BENCHMARKS.md#final-guarded-formatter-outcome--2026-11-25).

## Installation

The initial accepted release target is Linux x86-64 with standard CPython
3.10–3.14. macOS, Windows, PyPy and free-threaded CPython are not verified release
targets. The `0.2.0rc1` prerelease is available on
[PyPI](https://pypi.org/project/fast-sqlparse/0.2.0rc1/); install it with:

```bash
python -m pip install --pre fast-sqlparse==0.2.0rc1
```

`--pre` allows pip to select the prerelease. A compatible wheel avoids a local Rust
build. When no compatible wheel is available, pip may build from the source
distribution and requires a Rust toolchain; the project toolchain is pinned in
[`rust-toolchain.toml`](https://github.com/etnalubma/fast-sqlparse/blob/master/rust-toolchain.toml).
The published RC wheel is built from tag `v0.2.0rc1`. Changes merged after that tag
are not present in its files. For example, the later native-split change reduced
median peak process memory by 27.5–50.5% across three large scripts; its timing
differences were inconclusive. See the source-bound
[Issue #7 measurements](https://github.com/etnalubma/fast-sqlparse/blob/master/BENCHMARKS.md#issue-7-incremental-native-split--2026-12-08)
and [release history](https://github.com/etnalubma/fast-sqlparse/releases) before
attributing current-checkout improvements to the RC wheel.

To build from a source checkout, Git and a Rust toolchain available through
[rustup](https://rustup.rs/) are required:

```bash
git clone https://github.com/etnalubma/fast-sqlparse.git
cd fast-sqlparse
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
```

Installation builds the Rust extension through Maturin. The package does not
require upstream sqlparse at runtime; `sqlparse==0.6.1` remains the development
and test oracle. Independent wheel and sdist installations are documented in the
[S13 report](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/successor-s13-independence.md).
The Linux x86-64 / CPython 3.10–3.14 wheel evidence is recorded in the
[S14 report](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/successor-s14-linux-matrix.md).
That evidence identifies its tested source revision; consult the reports for exact
scope and limitations.
The current prerelease build and archive audit commands are in the
[distribution procedure](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/distributions.md); artifact creation does not
publish to an index.

## Quick start

```python
import fast_sqlparse

statements = fast_sqlparse.split("SELECT 1; SELECT 2;")
print(statements)
# ['SELECT 1;', 'SELECT 2;']
```

### Replace an existing split call

```python
from fast_sqlparse import split  # replaces: from sqlparse import split

print(split("SELECT 1; SELECT 2;"))
# ['SELECT 1;', 'SELECT 2;']
```

Since version `0.2.0`, split observes `fast_sqlparse.lexer.Lexer`, rather than
upstream's lexer. Move lexer customizations to the `fast_sqlparse` namespace;
upstream and successor token objects are not interchangeable. See the
[split transition and migration guide](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/successor-s10-split-transition.md).

### Remove trailing statement semicolons

```python
from fast_sqlparse import split

print(split("SELECT 1; SELECT 2;", strip_semicolon=True))
# ['SELECT 1', 'SELECT 2']
```

### Preserve semicolons inside quoted text and handle Unicode

```python
from fast_sqlparse import split

sql = "SELECT 'hello; world'; SELECT 'こんにちは';"
print(split(sql))
# ["SELECT 'hello; world';", "SELECT 'こんにちは';"]
```

### Split encoded input through compatibility fallback

```python
from fast_sqlparse import split

sql = "SELECT 'café'; SELECT 2;".encode("utf-8")
print(split(sql, encoding="utf-8"))
# ["SELECT 'café';", 'SELECT 2;']
```

The public signature is `split(sql, encoding=None, strip_semicolon=False)`.
It returns a `list[str]`; `encoding` controls decoding for byte inputs, and
`strip_semicolon=True` removes trailing statement semicolons.

### Parse statements and format SQL

```python
import fast_sqlparse

statement = fast_sqlparse.parse("select id from users;")[0]
print(statement.get_type())
# SELECT

print(fast_sqlparse.format("select id from users;", keyword_case="upper"))
# SELECT id FROM users;
```

`parse(sql, encoding=None)` returns a tuple of grouped `Statement` objects.
Use `parsestream(stream, encoding=None)` for a lazy statement iterator over a
string or text stream. `format(sql, encoding=None, **options)` returns a string.

The complete grouping pipeline automatically uses a guarded **14-pass native
expression/identifier cluster**, retaining Python-owned mutable trees. Unsupported
trees, customized grouping behavior and nondefault limits use owned execution.
The other 11 passes, statement segmentation and public direct-pass grouping remain
Python. This is partial native parsing; see the
[verified boundary and acceptance](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/milestone-3-rust-migration.md#issue-114-final-grouping-outcome--2026-12-03).
The subsequent [mutable-marker final outcome](docs/milestone-3-rust-migration.md#mutable-marker-final-outcome--2026-12-05)
verifies the repaired source's local gate, five-version installed artifacts and
numerical/RSS gates with ADR 0005 control variance accepted; the strict verdict
remains inconclusive. The slice is unreleased.

Native formatting is automatic for eligible ASCII flat SELECTs with
`reindent=True, keyword_case="upper"`, default normalized options, a pristine
default lexer/pipeline and default grouping limits. For example:

```python
print(fast_sqlparse.format(
    "select id from items where id=1;", reindent=True, keyword_case="upper"
))
# SELECT id
# FROM items
# WHERE id=1;
```

The recognized shape is `SELECT columns FROM table [bare_alias] WHERE name=integer`;
the [exact grammar and input/option restrictions](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/milestone-3-rust-migration.md#frozen-115-production-boundary)
also specify permitted column expressions and multi-statement separators. Other
supported SQL/options/inputs and custom configurations use owned Python formatting.

### Format SQL from the command line

```bash
fast-sqlformat --reindent --keywords upper query.sql
python -m fast_sqlparse --reindent - < query.sql
fast-sqlformat --in-place --reindent query.sql
```

Use `--help` for options. Multiple files require `--in-place`; `-o` writes a
single input to a separate destination. The callable equivalents are
`fast_sqlparse.cli.create_parser()` and `fast_sqlparse.cli.main(args=None)`.

### Format SQL with pre-commit

The [installed-hook report and migration example](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/successor-s12-pre-commit.md)
show a working configuration pinned to an existing commit. The hook selects SQL
files and defaults to `--in-place --reindent`. A clean installation from the
repository hook has been verified on Linux/CPython 3.13.

## Benchmarks

The accepted [Milestone 2 release measurement](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/successor-s15-acceptance.md)
timed complete public `split()` calls, including Python dispatch and Rust binding
overhead. The frozen workload covers six SQL families at 1,000 and 10,000
**script repetitions** each. Below are the 10,000-repetition results, rounded
from the recorded means:

| SQL family | sqlparse 0.6.1 | fast-sqlparse | Speedup |
| --- | ---: | ---: | ---: |
| Simple SELECTs | 1.319 s | 47.2 ms | 27.93× |
| Joins | 3.303 s | 101.8 ms | 32.46× |
| Nested subqueries | 3.279 s | 119.1 ms | 27.52× |
| Comments and comment attachment | 1.915 s | 77.3 ms | 24.78× |
| Unicode | 1.423 s | 52.1 ms | 27.35× |
| Mixed procedural scripts | 11.939 s | 648.9 ms | 18.40× |

**Across all 12 cases: 27.27× equally weighted geometric-mean speedup.**
Every case passed exact token/split and native-routing checks before timing.
Script repetitions are not necessarily returned statement counts; comment and
procedural scripts emit multiple statements per repetition.

Measured on an Intel Core i7-10875H, Linux x86-64, CPython 3.12.14, Rust 1.99.1,
with a release extension and pyperf's reduced 6-process × 3-value protocol.
All 24 measurements emitted instability warnings; the maintainer accepted the
complete result as meeting the numeric 3× criterion. These are local, host-noisy
measurements, not a stable high-precision estimate or cross-machine guarantee.

In the older local assessment, short-input public-call means were about
**26–31 µs**; the batch speedup should not be applied to tiny queries. In a separate isolated-process
comparison, median lifetime peak RSS was **39.99 MiB native vs 23.21 MiB
reference**, including interpreter/import state. The native call retains the GIL.

The separate [final guarded-formatter evaluation](https://github.com/etnalubma/fast-sqlparse/blob/master/BENCHMARKS.md#final-guarded-formatter-outcome--2026-11-25)
on Linux/CPython 3.13 measured final-dispatch / forced-owned family ratios of
**0.1650 / 0.1656** for multi-statement and **0.0470 / 0.0475** for wide-statement
in two opposite-order runs. All frozen family members, including owned-routed
ones, remain included; all regression, control-quality and meaningful-RSS gates
pass. These compare the narrow slice with this package's owned formatter, not
upstream or general formatting. Installed correctness passes CPython 3.10–3.14;
the changes are unreleased and Milestone 3 remains partial.

Each stable release also publishes a compact, sanitized benchmark report tied to
the exact Linux CPython 3.12 wheel. It contains public inputs, raw timing samples,
machine/runtime details, exact-output checks and observed routes for short split,
batch split, first `parsestream()` yield, a fully consumed stream and complete
`parse()`. The measurement command and interpretation gates are in the
[release procedure](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/releasing.md#public-installed-wheel-benchmark).

See [all results and interpretation](https://github.com/etnalubma/fast-sqlparse/blob/master/BENCHMARKS.md),
[raw release timing data (restricted)](docs/evidence-access.md#historical-source-reports), and
[reproduction instructions](https://github.com/etnalubma/fast-sqlparse/blob/master/benchmarks/README.md).

## Compatibility and status

**Milestone 2 is accepted for Linux x86-64 / CPython 3.10–3.14** on the recorded
source revision. The [final acceptance report](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/successor-s15-acceptance.md)
and [Linux matrix report](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/successor-s14-linux-matrix.md) record:

| Check | Observed result |
| --- | --- |
| Adapted sqlparse 0.6.1 suite | All 540 cases on each of five interpreters: 537 passed, 2 xfailed, 1 xpassed |
| Frozen acceptance corpus | 12/12 exact split outputs and token streams; all native |
| Extended verification | 2,048 exact token checks and 4,096 exact native splits |
| Stable-configuration concurrency | 256 exact native calls across 8 threads |
| Installed Linux wheels | No-upstream probes, coexistence, hook/file effects, and attribution audits passed on all five interpreters |

Ordinary UTF-8-representable strings under the default lexer route natively,
including comments, Unicode, procedural SQL, and malformed SQL. Supported
non-string inputs (such as bytes and text streams), lone-surrogate strings, and
custom lexer configurations use compatibility fallback. Concurrent lexer
mutation and arbitrary monkeypatching are outside the current guarantee.

These are finite checks, not a universal compatibility claim or transparent
upstream object interchangeability. macOS/Windows successor support, PyPy, and
free-threaded CPython are outside this accepted Linux scope. Milestone 1's
independent cross-platform gate remains incomplete; see its
[completion specification](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/milestone-1-completion-spec.md).

## Documentation

- [Task-oriented documentation index](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/README.md): contracts, development,
  evidence workflows, code lookup scopes, and historical records.
- [Compatibility and observed coverage](https://github.com/etnalubma/fast-sqlparse/blob/master/COMPATIBILITY.md)
- [Supported successor API and extension contract](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/sqlparse-successor-spec.md)
- [Migration from upstream lexer state](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/successor-s10-split-transition.md)
- [CLI usage and verification](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/successor-s11-cli.md)
- [Pre-commit hook configuration](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/successor-s12-pre-commit.md)
- [Linux acceptance and remaining platform scope](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/successor-s15-acceptance.md)
- [Contributing and reporting bugs](https://github.com/etnalubma/fast-sqlparse/blob/master/CONTRIBUTING.md)
- [Milestone 3: native parsing and formatting migration](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/milestone-3-rust-migration.md)
  (partial/blocked; hybrid installed checks pass; investment-gate gaps remain)
- [Architecture decisions](https://github.com/etnalubma/fast-sqlparse/tree/master/docs/adr) and [project terminology](https://github.com/etnalubma/fast-sqlparse/blob/master/GLOSSARY.md)

## Development

```bash
uv sync --locked --no-install-project
cargo install cargo-nextest --locked
cargo install bacon --locked
bacon
.venv/bin/python scripts/dev.py native-test tests/test_tokenizer.py -q
.venv/bin/python scripts/dev.py check
.venv/bin/python scripts/dev.py snapshot
.venv/bin/python scripts/check_whitespace.py --base origin/master
```

Synchronize the checkout once, then run commands through `.venv` directly;
this avoids a separate `uv run` invocation for each command. On Windows, use
`.venv\Scripts\python.exe` in place of `.venv/bin/python`. The helper resolves
the checkout from its own location, so it also works when invoked by absolute
path elsewhere.
`native-test` builds the extension with the `dev` profile, verifies the loaded
package and extension belong to this checkout, checks ordinary SQL routes natively,
and forwards remaining arguments to pytest. `check` runs Ruff, rustfmt, Clippy,
Rust tests through cargo-nextest, generated keyword-table verification, a fresh
native build plus the complete pytest suite, and strict frozen native acceptance.
Bacon's default `nextest` job watches
the checkout and reruns only the Rust test suite as files change; keep it running
while iterating, then run `scripts/dev.py check` for the full local gate. Bacon and
cargo-nextest must be installed as shown above. The check stops at the first
failure. Prepare `.venv` explicitly with the sync command above; these helpers
never synchronize dependencies.
Rust unit tests cover scanner and splitter helpers; Python differential tests
exercise the rebuilt native extension against the pinned reference.
`snapshot` prints Git status, staged and unstaged whitespace errors, diff statistics,
and recent commits. It prints all sections and returns failure if any inspection fails.
`check_whitespace.py --base <ref>` checks committed changes from the merge base as
well as staged and unstaged changes. Git does not include untracked files in these
diffs; stage intended new files before the final check. Use a locally available base.

### Orca worktree lifecycle

`orca.yaml` runs `scripts/worktree_lifecycle.py setup` when Orca prepares a
worktree. This creates that checkout's locked `.venv` with
`uv sync --locked --no-install-project`; it does not build the native extension
or install global Rust helper tools. The native extension is built by
`scripts/dev.py native-test` or `scripts/dev.py check` when required.

Before removing a worktree, stop its agents and terminals through Orca, then run
the archive hook:

```bash
orca worktree rm --worktree <selector> --run-hooks
```

The archive script refuses to proceed if Git reports tracked or untracked
changes. For a clean worktree it removes only its `.venv/` and `target/`
directories; shared Cargo caches and source files are retained. A failed hook
blocks removal. Do not add `--force` or
`--allow-failed-archive-hook` to the normal removal flow.

Full compatibility and release/performance evidence use the separate
[acceptance workflow](https://github.com/etnalubma/fast-sqlparse/blob/master/benchmarks/README.md). The local gate includes strict native
acceptance; performance and broader platform acceptance require separate evidence.

The Rust toolchain is pinned in `rust-toolchain.toml`. See
[repository safeguards](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/repository-safeguards.md) for CI, dependency audits,
secret scanning, and repository contribution safeguards.

Enable local staged-content and dependency security checks with:

```bash
git config core.hooksPath .githooks
```

The hook requires Gitleaks 8.30.1; Python and Rust dependency audits also require
`uv` and `cargo-audit` when their dependency files are staged. CI runs automatically
on pull requests and pushes to `master`; manually dispatch CI before release to run
the full Linux CPython 3.10–3.14 matrix. The complete security workflow runs weekly
and can also be manually dispatched as part of release preparation. See
[repository safeguards](docs/repository-safeguards.md) for the required hosted-run
evidence and remaining platform boundaries.

## Architecture

The Python boundary preserves reference input handling and dispatches ordinary UTF-8-representable strings under the default lexer to the private PyO3 extension. Rust scans lexical spans and splits statements without creating Python token objects. The owned Python implementation provides compatibility fallback for non-string inputs, lone surrogates, and custom lexer configurations; SQL content does not define routing eligibility. The current native split call retains the GIL.

## Maintenance and reporting

Maintenance is best effort for the advertised, accepted successor Python API and
CLI, including native and Python-owned routes. See
[MAINTENANCE.md](https://github.com/etnalubma/fast-sqlparse/blob/master/MAINTENANCE.md)
for scope, tested platforms and limitations,
[SECURITY.md](https://github.com/etnalubma/fast-sqlparse/blob/master/SECURITY.md)
for private vulnerability reporting, and
[CHANGELOG.md](https://github.com/etnalubma/fast-sqlparse/blob/master/CHANGELOG.md)
for release changes.

## License

fast-sqlparse is licensed under the [MIT License](https://github.com/etnalubma/fast-sqlparse/blob/master/LICENSE).

The behavioral reference, [sqlparse](https://github.com/andialbrecht/sqlparse),
is licensed under BSD-3-Clause. Its copyright notice and license terms are
preserved in [LICENSE-sqlparse](https://github.com/etnalubma/fast-sqlparse/blob/master/LICENSE-sqlparse) for upstream-derived material;
third-party material retains its applicable license.
