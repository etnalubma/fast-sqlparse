# Milestone 2 S13: whole-package runtime independence

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Disclosure note (2026-12-06): `$CHECKOUT` below replaces the original
machine-specific absolute checkout location. Supply that absolute path before
running from outside the checkout. This presentation change preserves recorded
source versions, artifact hashes and results; no historical probe was rerun here.

The successor distribution now has no runtime requirements. The pinned
`sqlparse==0.6.1` remains in the locked development group as the behavioral
oracle. The package exports its installed distribution version as `__version__`,
ships `py.typed`, and retains the approved ten-name `__all__`. Parse and stream
annotations resolve to the successor's `sql.Statement`.

## Audit and artifact provenance

The owned Python sources contain no imports of the upstream namespace; the
only remaining occurrences there are documentation and attribution references.
This includes the deferred grouping import, CLI, exception paths and extension
submodules. The installed probe imports every discovered submodule except
`__main__`, which is exercised as a separate process. It installs a rejecting
import finder and checks that upstream is absent from both the environment and
`sys.modules`. This is a bounded exercise, not proof of all possible extensions.

On Linux x86-64, base commit `55e28e5` plus the S13 working-tree changes,
Maturin 1.16.0 and Rust 1.99.1 built CPython 3.14.4 artifacts. The checkout's
development environment used CPython 3.13.15. The built files are local, not
published:

| Artifact under `/path/to/work/s13-final-artifacts/` | SHA-256 |
| --- | --- |
| `fast_sqlparse-0.2.0-cp314-cp314-manylinux_2_34_x86_64.whl` | `d6ad7c7a47e9fa4139eb0a984fa0726b41b5f9c7720aabe5766a551d4fb68f9c` |
| `fast_sqlparse-0.2.0.tar.gz` | `393ab604bb50202ce618096265b2e2ea3c1070b1d1c3e9f4d29445904358a2d6` |

The commands below built and audited both distributions. The audit compares
each of 21 adopted source files to its recorded SHA-256 and checks its copyright
and BSD header, the complete source-adoption manifest, unmodified upstream
`LICENSE` and `AUTHORS`, project MIT and BSD notices, `py.typed`, identity and
absence of `Requires-Dist` against the actual archives. The previously missing
upstream header was restored to the adopted package initializer and its living
manifest hash updated. The lock file records sqlparse only in the dev group.

```bash
uv sync --locked --no-install-project
uv lock --check
.venv/bin/maturin build --release --locked --out /path/to/work/s13-final-artifacts
.venv/bin/maturin sdist --out /path/to/work/s13-final-artifacts
.venv/bin/python scripts/audit_distributions.py /path/to/work/s13-final-artifacts/fast_sqlparse-0.2.0-cp314-cp314-manylinux_2_34_x86_64.whl /path/to/work/s13-final-artifacts/fast_sqlparse-0.2.0.tar.gz
.venv/bin/python -m benchmarks.successor_tests check
```

All passed. The sdist build emitted Cargo's existing advisory that the crate
manifest has no documentation, homepage or repository metadata. The source
check verified 21 mappings and 540 baseline IDs; it does not execute the
adapted suite.

## Clean installation and coexistence

Three separate empty environments were created with `uv venv --python 3.14`:
`/path/to/work/s13-artifacts/wheel-env`, `sdist-env`, and `coexist-env`.
From outside the checkout, `uv pip install --python <env>/bin/python <artifact>`
installed the wheel and sdist respectively; each resolved and installed exactly
one package. The sdist installation built a new wheel from that archive in an
isolated build environment; build dependencies are not runtime dependencies.
The separate coexistence environment installed the wheel and `sqlparse==0.6.1`.
For the final artifacts the same environments were reinstalled using
`uv pip install --reinstall --python <env>/bin/python <final-artifact>`.
uv reported its hardlink-to-copy fallback; installations succeeded.

From `/path/to/work`, using the absolute checkout path to each script:

```bash
/path/to/work/s13-artifacts/wheel-env/bin/python "$CHECKOUT/scripts/probe_no_upstream.py"
/path/to/work/s13-artifacts/sdist-env/bin/python "$CHECKOUT/scripts/probe_no_upstream.py"
/path/to/work/s13-artifacts/coexist-env/bin/python "$CHECKOUT/scripts/wheel_smoke.py"
```

All passed. Each no-oracle probe checked installed origins, annotations and
exports; all 20 discovered importable submodules; native default split; owned
stream, bytes, lone-surrogate, missing/failed-native and custom-lexer paths;
restored native routing; tokenization; mutable parsing and streaming; formatting,
validation, helper and filter extension behavior; expected exceptions; and both
installed CLI entry points with actual stdin formatting. The coexistence probe
checks distinct statement classes, token types and exceptions, and uses a
`BEGIN` keyword mutation in each direction to witness changed splitting in one
family while the other stays unchanged. Neither check is a complete interpreter
matrix or an exhaustive compatibility suite.

### Review follow-up: direct installed APIs

The same two installed-artifact probe commands above were rerun from
`/path/to/work` after extending `scripts/probe_no_upstream.py` and adding
`scripts/probe_no_upstream_direct.py`. Both passed without upstream installed.
The added witnesses call `group` and each of the 25 direct grouping passes:
each pass must alter its sample's tree (including comment reparenting for
`align_comments`) while preserving SQL text. They also read the approved
grouping tuples and class match attributes, exercise the token limit, check
engine/filter submodule identities, navigation, the supported utility calls,
pretty-printing, formatter stack construction, reindent helpers, and both
reindent modes. A subclass of `OutputFilter` verifies lazy `_process` execution,
state and variable naming across statements, plus a deferred error witness.
Representative formatting exercises lexical, grouped, output and semicolon
filters. Both installed CLI entry points additionally format Latin-1 files
in place; callable parser/main checks include an output destination and a
missing-file error. These are finite execution witnesses, not exhaustive
behavioral or compatibility coverage of every input and option combination.

The hook command below was also rerun with the extended probe in the hook's
clean Python 3.14 environment. It passed, including default/custom formatting,
non-SQL selection and the installed Git hook's staged-file effects.

The following command used the actual wheel and the checkout's hook definition
in a new consumer repository and pre-commit environment:

```bash
.venv/bin/python scripts/probe_independent_hook.py /path/to/work/s13-final-artifacts/fast_sqlparse-0.2.0-cp314-cp314-manylinux_2_34_x86_64.whl --python python3.14
```

Pre-commit 4.7.0/pre-commit-uv 4.4.2 installed the wheel, and the no-upstream
probe passed inside the hook environment. Default and uppercase-custom runs
both modified the SQL file and exited 1, then passed unchanged with exit 0;
a non-SQL file was skipped and unchanged. Invoking the installed Git hook on
staged input likewise returned 1 after formatting and 0 after staging the result.
This is an installed **local** hook using the current manifest and wheel. The previous S12 report separately records
repository-hook installation at an earlier committed revision.

Initial probe attempts intentionally left here for reproducibility: the hook's
default Python was 3.13 and could not install the 3.14 wheel, so the final
command explicitly selects 3.14. An early probe expected the `right_margin=5`
processing error but validation correctly raised `SQLParseError` first; the
corrected probe checks both invalid and valid-margin failure paths. An initial
focused command named nonexistent `tests/test_successor_split.py` and collected
no tests; the corrected command below uses the actual fallback test file.

## Local development gate and remaining work

```bash
.venv/bin/python scripts/dev.py native-test tests/test_successor_cli.py tests/test_successor_split_fallback.py tests/test_split_transition.py -q
.venv/bin/python scripts/dev.py check
```

The focused run passed 42 tests. The full gate passed Ruff, rustfmt, Clippy,
17 Rust tests, keyword drift, a fresh native development build and routing
smoke, and 843 Python tests on CPython 3.13.15. Strict frozen native acceptance
passed all 12 batches with exact split and token outputs and no fallback.

These are local observations on the named interpreters. They do not establish
the complete Linux CPython 3.10–3.14 matrix, final-release split performance,
cross-platform support, or full successor acceptance. Those remain S14/S15 and
the separately deferred platform work.
