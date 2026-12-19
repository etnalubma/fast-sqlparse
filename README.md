# fast-sqlparse

**Fast SQL statement splitting for Python, powered by Rust.**

[![PyPI](https://img.shields.io/pypi/v/fast-sqlparse)](https://pypi.org/project/fast-sqlparse/)
[![Reference: sqlparse 0.6.1](https://img.shields.io/badge/reference-sqlparse%200.6.1-blue)](https://github.com/etnalubma/fast-sqlparse/blob/master/COMPATIBILITY.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](https://github.com/etnalubma/fast-sqlparse/blob/master/LICENSE)

`fast-sqlparse` is a Python alternative to `sqlparse` for splitting large SQL
scripts, such as database migrations. Rust scans and splits eligible inputs
without building Python token objects for the intermediate tokens. The library
also provides a SQL tokenizer, editable statement trees, and SQL formatting from
Python or the command line. Parsing and formatting use a mix of Rust and the
library's own Python implementation; upstream `sqlparse` is not a runtime dependency.

**27.27× geometric-mean speedup for end-to-end batch `split()`** versus
`sqlparse 0.6.1` across 12 workloads on one pre-0.2.0 Linux release build. This
is a historical batch result, not a measurement of the published wheel or of
`parse()` or `format()`. See [benchmarks](#benchmarks) for methodology and limits.

[Installation](#installation) · [Quick start](#quick-start) ·
[Benchmarks](#benchmarks) · [Compatibility](#compatibility-and-status) ·
[Documentation](#documentation)

## Installation

Install the stable release from [PyPI](https://pypi.org/project/fast-sqlparse/):

```bash
pip install fast-sqlparse
```

Or add it to a project managed with uv:

```bash
uv add fast-sqlparse
```

**Prebuilt wheels:** standard CPython 3.10–3.14 on Linux x86-64 with glibc 2.28
or newer (`manylinux_2_28`). No Rust toolchain is needed for a wheel install.
The [0.2.0 release verification](https://github.com/etnalubma/fast-sqlparse/actions/runs/49124605896)
also rebuilt the PyPI source distribution on Linux x86-64 with CPython 3.14.

**Without a matching wheel:** the installer attempts to build from the source
distribution, which requires Rust, a system linker, and Maturin (the build
backend). See [build from source](#build-from-source). Other platforms and
interpreters, including macOS, Windows, musl Linux, other CPU architectures, PyPy,
and free-threaded CPython, are outside the verified support scope.

## Quick start

```python
from fast_sqlparse import split

sql = "SELECT 'hello; world'; SELECT 'café';"
print(split(sql))
# ["SELECT 'hello; world';", "SELECT 'café';"]

print(split(sql, strip_semicolon=True))
# ["SELECT 'hello; world'", "SELECT 'café'"]
```

### Parse statements and format SQL

```python
import fast_sqlparse

statement = fast_sqlparse.parse("select id from users;")[0]
print(statement.get_type())
# SELECT

print(fast_sqlparse.format("select id from users;", keyword_case="upper"))
# SELECT id FROM users;
```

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

## Migration from sqlparse

For code that only splits statements, change `from sqlparse import split` to
`from fast_sqlparse import split`. The signature remains
`split(sql, encoding=None, strip_semicolon=False)`, and it returns an ordered
`list[str]`. Pass `encoding` when specifying how to decode byte input.

If you work with token types, exceptions, filters, or custom lexer rules, migrate
those imports together. The two packages can coexist but do not share classes
or configuration. For example, configure `fast_sqlparse.lexer.Lexer`, not
`sqlparse.lexer.Lexer`. See the
[migration guide](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/successor-s10-split-transition.md).

## Compatibility and status

The behavioral reference is **`sqlparse 0.6.1`**. Compatibility covers the
documented APIs and extension points; it is not a universal drop-in replacement.

### Available operations

| Surface | Implementation and scope |
| --- | --- |
| `split()` | Rust scanning and statement splitting for eligible Unicode strings under the default lexer. |
| `parse()` / `parsestream()` | Hybrid: Rust token scanning and guarded grouping passes for eligible calls. Python handles statement segmentation, builds mutable trees, and runs the remaining grouping passes. `parse()` returns a tuple; `parsestream()` yields statements lazily. |
| `format()` | Python formatting for most supported inputs and options. Rust handles a restricted flat ASCII `SELECT` grammar with `reindent=True`, `keyword_case="upper"`, and compatible defaults. |
| `fast_sqlparse.lexer.tokenize()` | Python lexer yields `(token_type, text)` pairs. The Rust scanners used internally are not the public tokenizer. |
| `fast_sqlparse.sql` / `fast_sqlparse.tokens` | Python-owned token classes and token types. Upstream objects are not interchangeable. |
| Lexer customization | Configure the package's own `Lexer`; custom rules select Python scanning rather than the Rust scanner. Concurrent lexer mutation and arbitrary monkeypatching are outside the compatibility contract. |
| `fast-sqlformat` / `python -m fast_sqlparse` | Package-specific CLI names for formatting from files or stdin. The Python CLI calls the same formatter and supports `--in-place`; it does not replace the upstream executable. |

Supported byte inputs, text streams, lone surrogates, and custom lexer settings
can use Python paths instead of native scanning or splitting. Those paths are
implemented within `fast-sqlparse`; they do not delegate to upstream. Native
`split()` holds the GIL and has no built-in input or work budget. Apply a caller-side
input limit when processing untrusted SQL.

[Compatibility evidence](https://github.com/etnalubma/fast-sqlparse/blob/master/COMPATIBILITY.md) ·
[Supported APIs and extension contracts](https://github.com/etnalubma/fast-sqlparse/blob/master/docs/sqlparse-successor-spec.md#compatibility-boundaries)

## Benchmarks

![Horizontal bar chart of batch split speedups across six SQL families and two script sizes. Speedups range from 18.40× to 34.30×, with a 27.27× overall geometric mean.](https://raw.githubusercontent.com/etnalubma/fast-sqlparse/v0.2.0/docs/assets/split-benchmark.png)

The 2026-11-11 Linux x86-64 run (CPython 3.12.14, Intel Core i7-10875H) timed
complete public `split()` calls, including Python dispatch and Rust binding
overhead. These are not Rust-only microbenchmarks. Six SQL families were measured
at 1,000 and 10,000 script repetitions; a repetition can emit multiple statements.
All batches matched `sqlparse 0.6.1` token and split output and used the native
split route in preflight checks. All 24 measurements emitted pyperf instability
warnings under reduced sampling, so the ratios are not high-precision estimates.

Separately, the incremental splitter shipped in 0.2.0 reduced median peak process
memory by **27.5–50.5%** on three large scripts versus its own pre-change build,
not versus `sqlparse`. Timing differences were inconclusive.

[Full batch results and reproduction commands](https://github.com/etnalubma/fast-sqlparse/blob/master/BENCHMARKS.md#milestone-2-final-release-split-measurement--2026-11-11) ·
[Memory comparison](https://github.com/etnalubma/fast-sqlparse/blob/master/BENCHMARKS.md#issue-7-incremental-native-split--2026-12-08) ·
[Benchmark workflows](https://github.com/etnalubma/fast-sqlparse/blob/master/benchmarks/README.md#choose-a-workflow)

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

Install Git, a system linker (for example, the C toolchain on Linux), and Rust
through [rustup](https://rustup.rs/). For the PyPI source distribution, use
`python -m pip install --no-binary fast-sqlparse fast-sqlparse`. To build from a
checkout, use the steps below; pip installs the Maturin build backend in an
isolated build environment.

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
