# fast-sqlparse

**Split large SQL scripts faster with a familiar Python API.**

[![Python: >=3.10](https://img.shields.io/badge/Python-%3E%3D3.10-blue)](https://github.com/etnalubma/fast-sqlparse/blob/master/pyproject.toml)
[![Reference: sqlparse 0.6.1](https://img.shields.io/badge/reference-sqlparse%200.6.1-blue)](https://github.com/etnalubma/fast-sqlparse/blob/master/COMPATIBILITY.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](https://github.com/etnalubma/fast-sqlparse/blob/master/LICENSE)

`fast-sqlparse` uses Rust to split SQL scripts into statements for tools such as
database migrations and batch SQL processing. It also provides editable token
trees, formatting, and a command-line formatter compatible with the supported
`sqlparse 0.6.1` APIs. It runs without upstream `sqlparse` installed.

**27.27× geometric-mean speedup for batch `split()`** versus `sqlparse 0.6.1`
across 12 workloads on one Linux release build. See the
[benchmark results](#benchmarks) for the individual workloads and measurement limits.

[Installation](#installation) · [Quick start](#quick-start) ·
[Benchmarks](#benchmarks) · [Compatibility](#compatibility-and-status) ·
[Documentation](#documentation)

## Installation

Install the [0.2.0rc1 prerelease on PyPI](https://pypi.org/project/fast-sqlparse/0.2.0rc1/)
using a prebuilt wheel for **Linux x86-64 with glibc 2.28 or newer** and
**standard CPython 3.10–3.14**.

```bash
python -m pip install --only-binary=:all: fast-sqlparse==0.2.0rc1
```

The wheel needs no local Rust toolchain. For a source build, see
[build from source](#build-from-source). The
[release verification report](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/releasing.md#observed-production-launch--2026-12-07-utc)
records the installed-wheel checks for all five Python versions.

## Quick start

### Replace an existing split call

Change the import from `from sqlparse import split` to
`from fast_sqlparse import split`. The signature stays
`split(sql, encoding=None, strip_semicolon=False)` and the result is a
`list[str]` in statement order.

```python
from fast_sqlparse import split

sql = "SELECT 'hello; world'; SELECT 'café';"
print(split(sql))
# ["SELECT 'hello; world';", "SELECT 'café';"]

print(split(sql, strip_semicolon=True))
# ["SELECT 'hello; world'", "SELECT 'café'"]
```

Pass `encoding` for byte input. If you customize the lexer, move that setup to
`fast_sqlparse.lexer`. See the
[migration guide](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/successor-s10-split-transition.md)
for configuration and import changes.

## Benchmarks

![Horizontal bar chart of batch split speedups across six SQL families and two script sizes. Speedups range from 18.40× to 34.30×, with a 27.27× overall geometric mean.](docs/assets/split-benchmark.png)

The chart compares complete public `split()` calls, including Python dispatch
and Rust binding overhead. Each SQL family was measured at 1,000 and 10,000
**script repetitions**. A single repetition can emit multiple statements.
Every batch passed exact token and split output checks against `sqlparse 0.6.1`
and used the native split route before timing.

<details>
<summary>Wall-clock means for 10,000 script repetitions</summary>

| SQL family | sqlparse 0.6.1 | fast-sqlparse | Speedup |
| --- | ---: | ---: | ---: |
| Simple SELECTs | 1.319 s | 47.2 ms | 27.93× |
| Joins | 3.303 s | 101.8 ms | 32.46× |
| Nested subqueries | 3.279 s | 119.1 ms | 27.52× |
| Comments and comment attachment | 1.915 s | 77.3 ms | 24.78× |
| Unicode | 1.423 s | 52.1 ms | 27.35× |
| Mixed procedural scripts | 11.939 s | 648.9 ms | 18.40× |

</details>

The November 11, 2026 benchmark used a release extension on an Intel Core
i7-10875H with Linux x86-64, CPython 3.12.14, and Rust 1.99.1. All 24
measurements emitted pyperf instability warnings under reduced sampling. The
figures describe this local batch-splitting run. Speedups for short queries,
parsing, and formatting require their own measurements.

The benchmarked build predates the published `0.2.0rc1` wheel. The RC notes also
document higher peak memory in a separate split comparison. The subsequent
incremental splitter reduced median peak process memory by **27.5–50.5%** across
three large scripts compared with its pre-change build. That improvement landed
after the RC tag, and timing differences were inconclusive.

[Full results and reproduction commands](https://github.com/etnalubma/fast-sqlparse/blob/master/BENCHMARKS.md#milestone-2-final-release-split-measurement--2026-11-11) ·
[RC release notes](https://github.com/etnalubma/fast-sqlparse/releases/tag/v0.2.0rc1) ·
[Later memory measurements](https://github.com/etnalubma/fast-sqlparse/blob/master/BENCHMARKS.md#issue-7-incremental-native-split--2026-12-08) ·
[Historical raw data access](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/evidence-access.md#historical-source-reports)

## Compatibility and status

The behavioral reference is **`sqlparse 0.6.1`**. The recorded Linux x86-64
acceptance builds and downstream checks provide these results.

| Check | Observed result |
| --- | --- |
| Adapted upstream suite | 540 cases on each of CPython 3.10–3.14. On each interpreter, 537 passed, 2 were expected failures and 1 was an unexpected pass. |
| Frozen benchmark inputs | 12/12 batches matched split output and token streams exactly, with native split routing throughout. |
| Extended differential checks | 2,048 exact token comparisons and 4,096 exact native split comparisons. |
| Published RC wheels | Installed API, CLI, and file-effect checks passed on all five target interpreters with no upstream dependency. |
| Django script preparation | A post-RC source probe matched `prepare_sql_script()` output for three fixed scripts with Django 5.2.17. The probe used no database. |

Ordinary Unicode strings under the default lexer use native splitting, including
the tested comments and procedural SQL. Supported bytes and text streams,
strings containing lone surrogates, and custom lexer configurations use the
Python compatibility path. If you migrate code that works with tokens,
exceptions, filters, or lexer state, update those imports together.
`fast_sqlparse` and upstream maintain separate objects and configuration.

The verified release scope is standard CPython on Linux x86-64. macOS, Windows,
PyPy, and free-threaded CPython remain outside that scope. Concurrent lexer
mutation and arbitrary monkeypatching are also outside the compatibility
guarantee.

[Compatibility ledger](https://github.com/etnalubma/fast-sqlparse/blob/master/COMPATIBILITY.md) ·
[Supported APIs and extension contracts](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/sqlparse-successor-spec.md#compatibility-boundaries) ·
[Linux acceptance report](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/successor-s15-acceptance.md) ·
[Django probe](https://github.com/etnalubma/fast-sqlparse/blob/master/COMPATIBILITY.md#parsestream-continuation-and-cursor-routing--2026-12-11)

## Usage

### Available operations

| API | Use |
| --- | --- |
| `split()` | Get an ordered list of statement strings. |
| `parse()` | Get a tuple of grouped, editable `Statement` trees. |
| `parsestream()` | Iterate lazily over grouped statements from a string or text stream. |
| `format()` | Change keyword case, indentation, comments, or layout. |
| `fast_sqlparse.lexer.tokenize()` / `Lexer` | Iterate over lexical tokens or configure lexer rules. |
| `fast-sqlformat` / `python -m fast_sqlparse` | Format SQL from files or stdin. |

### Parse statements and format SQL

```python
import fast_sqlparse

statement = fast_sqlparse.parse("select id from users;")[0]
print(statement.get_type())
# SELECT

print(fast_sqlparse.format("select id from users;", keyword_case="upper"))
# SELECT id FROM users;
```

See the
[parsing and formatting implementation notes](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/milestone-3-rust-migration.md#reading-paths)
for native routing, including guarded grouping and the narrow flat-SELECT
formatter. The [changelog](https://github.com/etnalubma/fast-sqlparse/blob/master/CHANGELOG.md)
tracks changes made since the published RC.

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

### Build from source

Install Git and the Rust toolchain through [rustup](https://rustup.rs/), then build
the extension via Maturin.

```bash
git clone https://github.com/etnalubma/fast-sqlparse.git
cd fast-sqlparse
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
```

The Rust version is pinned in
[`rust-toolchain.toml`](https://github.com/etnalubma/fast-sqlparse/blob/master/rust-toolchain.toml).
See the [distribution procedure](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/distributions.md)
for building and auditing wheels and source archives.

### Local development checks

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

Full compatibility and release/performance evidence use the separate
[acceptance workflow](https://github.com/etnalubma/fast-sqlparse/blob/master/benchmarks/README.md). The local gate includes strict native
acceptance; performance and broader platform acceptance require separate evidence.

See the [contributor guide](https://github.com/etnalubma/fast-sqlparse/blob/master/CONTRIBUTING.md#orca-worktree-lifecycle)
for Orca worktree setup and cleanup, and
[repository safeguards](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/repository-safeguards.md)
for CI, local security hooks, dependency audits, and release checks.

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
