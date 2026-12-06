# Milestone 2 S11: installed formatting CLI

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

Disclosure note (2026-12-06): historical command renderings below replace the
machine-specific checkout location with `$CHECKOUT`, an absolute checkout path
supplied by the operator. Set it before leaving the checkout. Recorded versions,
artifact hashes and outcomes are unchanged; this is not a fresh execution receipt.

## Review follow-up: execution-origin guard

The strengthened subprocess probe uses `sys.setprofile` to record executed
function names and code-file origins, requiring the owned CLI `main`, public
`format`, formatter validation and stack construction, and filter-stack run when
formatting is performed. It also rejects upstream sqlparse function calls. The
report is removed before every run,
so a subprocess that skips the probe cannot reuse a prior successful report.
Both `python -m sqlparse` and an upstream-targeted subprocess that first imports
`fast_sqlparse` are independently rejected by the guard. Help/version probes
require execution of owned `main` without requiring a formatting call.

From the checkout, the following commands built and installed a fresh CPython
3.13 release wheel, then ran the installed tests from `/path/to/work`:

```bash
.venv/bin/maturin build --locked --release --interpreter .venv/bin/python --out /path/to/work/s11-reviewfix-wheels-20261109
uv venv --python .venv/bin/python /path/to/work/s11-reviewfix-installed-20261109
uv pip install --python /path/to/work/s11-reviewfix-installed-20261109/bin/python /path/to/work/s11-reviewfix-wheels-20261109/fast_sqlparse-0.2.0-cp313-cp313-manylinux_2_34_x86_64.whl pytest==9.2.0
/path/to/work/s11-reviewfix-installed-20261109/bin/python -m pytest "$CHECKOUT/tests/test_successor_cli.py" "$CHECKOUT/benchmarks/successor-reference-0.6.1/adapted/tests/test_cli.py" -q
```

The wheel SHA-256 was
`7f71d391531ffcff860ee2620802988201c26269402e05469736eac4a1c470ff`;
**31 tests passed**, including all 25 adapted CLI nodes and the execution-origin
and stale-report controls. `.venv/bin/python scripts/dev.py check` subsequently
passed the full gate: **842 Python tests**, 17 Rust tests, lint/build checks and
12/12 strict native batches. These are local Linux/CPython 3.13 results; the
broader stage gaps described below remain.

The successor supplies `fast-sqlformat`, `python -m fast_sqlparse`, and the
callable `fast_sqlparse.cli.create_parser()` and `main(args=None)`. Help and
usage identify `fast-sqlformat`; `--version` prints the installed distribution's
version alone. Formatting uses owned modules and the same option names, defaults,
parser exits, file handling and argument quirks as the pinned sqlparse 0.6.1
reference. In particular `--compact` and `--comma_first` retain `type=bool`:
the nonempty string `False` is true.

## Local artifact and provenance

On Linux x86-64 (glibc 2.43), CPython 3.13.15, pytest 9.2.0, Maturin 1.16.0,
Rust 1.99.1, reference sqlparse 0.6.1, at base commit `ab1ee77` plus the S8/S11
working-tree changes, the commands below built a release wheel and installed it
in a fresh virtual environment. The archive and adapted suite are pinned by
`benchmarks/successor-reference-0.6.1/source-adoption.json`; the owned source
hashes in that manifest identify the measured implementation.

```bash
uv sync --locked --no-install-project
.venv/bin/maturin build --locked --release --interpreter .venv/bin/python --out /path/to/work/s11-wheels-20261109
uv venv --python .venv/bin/python /path/to/work/s11-installed-20261109
uv pip install --python /path/to/work/s11-installed-20261109/bin/python /path/to/work/s11-wheels-20261109/fast_sqlparse-0.2.0-cp313-cp313-manylinux_2_34_x86_64.whl pytest==9.2.0
```

The CPython 3.13 wheel SHA-256 is
`d3aa63af5b78103059dbea804b2ff0652e2ae6a2a1fd48c6db36633027d45b9b`.
The installed interpreter and modules resolved under
`/path/to/work/s11-installed-20261109/`, with the package, `cli.py` and
`formatter.py` all in that environment's `lib/python3.13/site-packages/`.
The initial unconstrained build also produced a CPython 3.14 wheel, but it was
not tested and is not evidence of that interpreter's support. Reproduction
should use fresh output and environment paths.

## Observed tests and effects

From `/path/to/work`, with `$CHECKOUT` identifying the original repository checkout:

```bash
/path/to/work/s11-installed-20261109/bin/python -m pytest "$CHECKOUT/tests/test_successor_cli.py" "$CHECKOUT/benchmarks/successor-reference-0.6.1/adapted/tests/test_cli.py" -q
/path/to/work/s11-installed-20261109/bin/python -m pytest "$CHECKOUT/tests/test_successor_formatting.py" "$CHECKOUT/benchmarks/successor-reference-0.6.1/adapted/tests/test_format.py" "$CHECKOUT/benchmarks/successor-reference-0.6.1/adapted/tests/test_regressions.py" "$CHECKOUT/benchmarks/successor-reference-0.6.1/adapted/tests/test_dos_prevention.py" -q
```

The first command passed **30 tests**, including all 25 adapted upstream CLI
nodes and five direct/integration tests; none was skipped or xfailed. The second
passed **205**, with **two xfails and one xpass** retained from upstream. The
CLI tests use both the installed executable and installed interpreter's module
entry point from outside the checkout. A `sitecustomize` subprocess probe records
the loaded package, CLI and formatter paths and verifies the callable formatter
and module identities against the installed package root. An intentional
`python -m sqlparse` subprocess imports upstream and the same guard rejects its
report. This is an origin control, not a whole-package independence audit.

Observed effects include formatted stdin and stdout, CP1252 input and file output,
UTF-8 stdout, version and help identity, explicit and process argv, parser exits,
and the upstream bool parsing behavior. In-place multi-file processing returned
status 1 for a missing middle input while formatting both existing files. An
invalid option left the output unchanged. An input exceeding the grouping-token
limit returned status 1 and left both an existing output destination and the
in-place input unchanged, demonstrating formatting happens before truncation.
The adapted tests also exercise stdin/in-place rejection, multiple-file/output
conflicts, encodings including GBK and CP1251, and read/write error reporting.

From the checkout, `.venv/bin/python scripts/dev.py check` passed Ruff, rustfmt,
Clippy, 17 Rust tests, keyword-table drift, a native rebuild/routing check, **838
Python tests**, and strict frozen acceptance with **12/12** exact token and split
batches, all native. The combined focused checkout run passed **260**, with two
xfails and one xpass. `.venv/bin/python -m benchmarks.successor_tests check`
verified the archive, 21 source mappings and 540 baseline IDs.

The focused checkout run was:

```bash
.venv/bin/python -m pytest tests/test_successor_cli.py tests/test_successor_formatting.py tests/test_successor_engine.py benchmarks/successor-reference-0.6.1/adapted/tests/test_cli.py benchmarks/successor-reference-0.6.1/adapted/tests/test_format.py benchmarks/successor-reference-0.6.1/adapted/tests/test_regressions.py benchmarks/successor-reference-0.6.1/adapted/tests/test_dos_prevention.py -q
```

These are local S8/S11 results on one interpreter. The pre-commit hook, clean
operation without upstream, full Linux CPython matrix and final-release split
performance remain later-stage acceptance work. Formatting is Python-owned; no
native formatter performance claim is made.
