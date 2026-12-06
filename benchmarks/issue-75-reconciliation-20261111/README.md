# S14 per-node reconciliation evidence

> Publication projection: historical paths/links are presentation-normalized; restricted originals remain private. This is not a new execution or byte-identical capture.

This directory retains fresh successor-targeted JUnit reports and a final
reconciliation against the historical 540-node S1 ledger. The original ledger,
adapted tests, upstream source, and historical S14 observations are unchanged.
See [the S14 report](../../docs/successor-s14-linux-matrix.md#final-node-and-surface-reconciliation-follow-up)
for run conditions, surface classifications, and interpretation.

Each `cpython-<tag>.xml` contains 540 cases from the corresponding installed
wheel. The JUnit format records the two expected failures as skips with
`type="pytest.xfail"`; it represents a non-strict xpass as a pass. For each
interpreter, pytest's separate `-rX` output identified the xpass as
`tests/test_regressions.py::test_issue484_comments_and_newlines`. The 3.10 XML
was captured in an earlier identical rerun without `-rX`; a second 3.10 run
with `-rX` confirmed that same xpass. No per-node reference-run output is
implied by these successor reruns.

The reruns used `/path/to/work` as the working directory and the pre-existing
S14 environments. For example, the 3.11 invocation was:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 /path/to/work/m2-adapted-311/bin/python -c 'import sys,pathlib,pytest,fast_sqlparse as f,sqlparse; p=pathlib.Path(f.__file__).resolve(); assert p.is_relative_to(pathlib.Path(sys.prefix).resolve()),p; assert f._native is not None and pathlib.Path(f._native.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve()); print(f"successor={p} native={f._native.__file__} reference={sqlparse.__file__}",flush=True); raise SystemExit(pytest.main(["/path/to/private-location","-q","-rX","--junitxml=/path/to/private-location"]))'
```

The 3.12, 3.13 and 3.14 invocations replaced both `311` occurrences with their
matching tag; 3.10 used `310` without `-rX` for the saved XML and then ran the
same command with `-rX` and no `--junitxml` to identify its xpass. To repeat
without overwriting retained reports, select fresh XML destinations.

After the five reports are in place, regenerate a comparison at a new path:

```bash
.venv/bin/python -m benchmarks.successor_tests check
.venv/bin/python benchmarks/issue-75-reconciliation-20261111/reconcile.py --output /path/to/work/m2-reconciled-replay.json
cmp /path/to/work/m2-reconciled-replay.json benchmarks/issue-75-reconciliation-20261111/final-node-reconciliation.json
```

`reconcile.py` verifies a one-to-one JUnit/ledger mapping, rejects failures,
unexpected skips, duplicates and missing cases, and checks each outcome count.
It assigns the separately observed xpass above because JUnit does not encode it;
this is a recorded run observation rather than an inference from a passing test.
The JSON records each report's SHA-256 and the original S1 ledger hash. The
reference baseline's recorded aggregate results remain separate.
