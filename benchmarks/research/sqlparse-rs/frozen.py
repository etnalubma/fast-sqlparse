"""Bounded correctness checks of frozen batches, not latency measurements."""

import json
import subprocess

from common import arguments, runtime, save

args = arguments(__doc__, cases=True)
fast, sqlparse, _, corpus, provenance = runtime(args)
cases = corpus.load_manifest()["cases"]
if args.case:
    unknown = set(args.case) - {c["id"] for c in cases}
    if unknown:
        raise ValueError(f"unknown case IDs: {unknown}")
    cases = [c for c in cases if c["id"] in args.case]
rows = []
for case in cases:
    sql, expected = corpus.load_case(case)
    actual, route = fast._split_with_backend(sql)
    direct = fast._native.split(sql, False)
    try:
        proc = subprocess.run(
            [str(args.bin_dir / "sqlparse-reuse-harness")],
            input=json.dumps({"sql": sql}) + "\n",
            text=True,
            capture_output=True,
            check=True,
            timeout=15,
        )
        upstream = json.loads(proc.stdout)
    except subprocess.TimeoutExpired:
        upstream = {"timeout_seconds": 15}
    row = {
        "id": case["id"],
        "bytes": case["bytes"],
        "expected_statements": len(expected),
        "public_equal": actual == expected,
        "route": route,
        "direct_equal": direct == expected,
        "up_equal": "statements" in upstream
        and [s.strip() for s in upstream["statements"]] == expected,
        "up_panicked": bool(upstream.get("panic")),
        "up_timeout": upstream.get("timeout_seconds"),
        "up_statement_count": len(upstream.get("statements", [])),
    }
    rows.append(row)
    print(json.dumps(row), flush=True)
    # Preserve progress if an external process budget interrupts the full run.
    with args.output.open("a") as stream:
        stream.write(json.dumps(row) + "\n")
save(args.output.with_suffix(args.output.suffix + ".provenance.json"), provenance)
