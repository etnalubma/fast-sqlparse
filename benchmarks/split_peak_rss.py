"""Measure one public split per fresh Linux process on large synthetic scripts."""

from __future__ import annotations

import argparse
import hashlib
import json
import resource
import subprocess
import sys
import time
from pathlib import Path

CASES = ("migration", "insert-script", "bulk-insert")


def make_input(name: str) -> str:
    if name == "migration":
        return (
            "-- migrate café\nCREATE TABLE t (id INT, label TEXT);\n"
            "INSERT INTO t VALUES (1, 'one; two'); -- seed\n"
            "CREATE PROCEDURE p AS BEGIN IF x THEN SELECT 1; END IF; END;\n"
            "SELECT $tag$quoted; body$tag$;\n"
        ) * 15_000
    if name == "insert-script":
        return "INSERT INTO events VALUES (1, 'created', 42);\n" * 80_000
    return (
        "INSERT INTO events VALUES "
        + "(1, 'created', 42)," * 199_999
        + "(1, 'created', 42);\n"
    )


def check(name: str, sql: str) -> dict:
    import sqlparse

    import fast_sqlparse
    from benchmarks.acceptance import require_reference

    require_reference()
    for strip in (False, True):
        expected = sqlparse.split(sql, strip_semicolon=strip)
        actual, route = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
        if route != "native" or actual != expected:
            raise SystemExit(f"{name}, strip_semicolon={strip}: mismatch or {route=}")
    data = sql.encode()
    return {
        "statements": len(actual),
        "input_bytes": len(data),
        "input_sha256": hashlib.sha256(data).hexdigest(),
    }


def measure(sql: str) -> dict:
    import fast_sqlparse

    before_kib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    start = time.perf_counter()
    output = fast_sqlparse.split(sql)
    elapsed_seconds = time.perf_counter() - start
    peak_kib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {
        "before_kib": before_kib,
        "peak_kib": peak_kib,
        "elapsed_seconds": elapsed_seconds,
        "statements": len(output),
    }


def run_child(mode: str, name: str, timeout: int) -> dict:
    return json.loads(
        subprocess.check_output(
            [sys.executable, "-m", "benchmarks.split_peak_rss", mode, name],
            timeout=timeout,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat", type=int, default=9)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--measure", choices=CASES, help=argparse.SUPPRESS)
    parser.add_argument("--check", choices=CASES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if sys.platform != "linux":
        parser.error("Linux is required for ru_maxrss in KiB")
    if args.measure:
        print(json.dumps(measure(make_input(args.measure))))
        return
    if args.check:
        print(json.dumps(check(args.check, make_input(args.check))))
        return
    if args.repeat < 1 or args.output is None or args.output.exists():
        parser.error("provide a positive repeat count and a new output path")
    cases = {name: {**run_child("--check", name, 120), "samples": []} for name in CASES}
    for _ in range(args.repeat):
        for name, result in cases.items():
            sample = run_child("--measure", name, 30)
            if sample["statements"] != result["statements"]:
                raise SystemExit(f"{name}: measured split returned unexpected count")
            result["samples"].append(sample)
    from benchmarks.acceptance import provenance

    report = {"provenance": provenance(), "cases": cases}
    with args.output.open("x") as file:
        json.dump(report, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main()
