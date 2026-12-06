"""Isolated-process scaling and peak-RSS probes for split/tokenize workloads.

Run ``python -m benchmarks.scaling_memory --help`` from the repository root.
Each measurement is a fresh child process; RSS is the child's lifetime peak.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import resource
import subprocess
import sys
import time
from pathlib import Path

import sqlparse

from benchmarks.acceptance import provenance

SIZES = (1_000, 2_000, 4_000, 8_000)


def _text(value: str | bytes | None) -> str | None:
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def make_input(family: str, size: int) -> str:
    if family == "statement":
        return "SELECT " + ",".join(f"column_{i}" for i in range(size))
    if family == "nesting":
        return "SELECT " + "(" * size + "1" + ")" * size
    if family == "delimiters":
        return "SELECT " + "/*" * size + ";"
    if family == "quote-opener":
        return "SELECT " + "'" + "x" * size
    if family == "comment-opener":
        return "SELECT " + "/*" + "x" * size
    if family == "dollar-opener":
        return "SELECT " + "$tag$" + "x" * size
    if family == "tuples":
        return "SELECT " + ",".join(f"({i},{i + 1})" for i in range(size))
    if family == "upstream-tuples":
        prefix = (
            '\n        SELECT "composite_pk_comment"."tenant_id", '
            '"composite_pk_comment"."comment_id"\n'
            '        FROM "composite_pk_comment"\n'
            '        WHERE ("composite_pk_comment"."tenant_id", '
            '"composite_pk_comment"."comment_id") IN ('
        )
        values = ", ".join(f"(1, {index})" for index in range(1, size + 1))
        return prefix + values + ")"
    raise ValueError(f"unknown family: {family}")


def child(args: argparse.Namespace) -> dict:
    if args.backend == "native":
        import fast_sqlparse

        module = fast_sqlparse
    else:
        module = sqlparse

    baseline_kib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    sql = make_input(args.family, args.size)
    if args.operation == "tokens":
        tokens = (
            list(sqlparse.lexer.tokenize(sql))
            if args.backend == "reference"
            else module._tokenize_native(sql)
        )
        canonical = [(str(token_type), value) for token_type, value in tokens]
        return {
            "operation": "tokens",
            "backend_requested": args.backend,
            "backend_observed": args.backend,
            "family": args.family,
            "size": args.size,
            "input_bytes": len(sql.encode("utf-8")),
            "input_sha256": hashlib.sha256(sql.encode("utf-8")).hexdigest(),
            "token_count": len(canonical),
            "token_sha256": hashlib.sha256(
                json.dumps(canonical, ensure_ascii=False).encode()
            ).hexdigest(),
        }

    if args.backend == "reference":

        def operation():
            return sqlparse.split(sql)

    else:

        def operation():
            return module.split(sql)

    started = time.perf_counter()
    output = operation()
    elapsed = time.perf_counter() - started
    output_count = len(output)
    output_sha256 = hashlib.sha256(
        json.dumps(output, ensure_ascii=False).encode()
    ).hexdigest()
    del output
    _, route = (
        module._split_with_backend(sql, None, False)
        if args.backend == "native"
        else (None, "reference")
    )
    # Linux reports KiB; macOS reports bytes. Keep raw and normalized values.
    raw_peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    peak_bytes = raw_peak if sys.platform == "darwin" else raw_peak * 1024
    return {
        "backend_requested": args.backend,
        "backend_observed": route,
        "family": args.family,
        "size": args.size,
        "input_bytes": len(sql.encode("utf-8")),
        "input_sha256": hashlib.sha256(sql.encode()).hexdigest(),
        "output_count": output_count,
        "output_sha256": output_sha256,
        "elapsed_seconds": elapsed,
        "peak_rss_bytes": peak_bytes,
        "rss_baseline_bytes": baseline_kib
        if sys.platform == "darwin"
        else baseline_kib * 1024,
        "python": sys.version,
        "platform": platform.platform(),
        "pid": os.getpid(),
    }


def run(args: argparse.Namespace, repetition: int, operation: str = "split") -> dict:
    command = [
        sys.executable,
        "-m",
        "benchmarks.scaling_memory",
        "--child",
        "--family",
        args.family,
        "--size",
        str(args.size),
        "--backend",
        args.backend,
        "--operation",
        operation,
    ]
    try:
        result = subprocess.run(
            command,
            text=True,
            capture_output=True,
            timeout=args.timeout,
        )
    except subprocess.TimeoutExpired as error:
        sql = make_input(args.family, args.size)
        return {
            "family": args.family,
            "size": args.size,
            "backend_requested": args.backend,
            "operation": operation,
            "repetition": repetition,
            "input_bytes": len(sql.encode("utf-8")),
            "input_sha256": hashlib.sha256(sql.encode("utf-8")).hexdigest(),
            "timeout_seconds": args.timeout,
            "failure": "timeout",
            "stdout": _text(error.stdout),
            "stderr": _text(error.stderr),
        }
    if result.returncode:
        sql = make_input(args.family, args.size)
        return {
            "family": args.family,
            "size": args.size,
            "backend_requested": args.backend,
            "operation": operation,
            "repetition": repetition,
            "input_bytes": len(sql.encode("utf-8")),
            "input_sha256": hashlib.sha256(sql.encode("utf-8")).hexdigest(),
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }
    record = json.loads(result.stdout)
    record["repetition"] = repetition
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--family",
        choices=(
            "all",
            "statement",
            "nesting",
            "delimiters",
            "quote-opener",
            "comment-opener",
            "dollar-opener",
            "tuples",
            "upstream-tuples",
        ),
        default="all",
    )
    parser.add_argument("--sizes", type=int, nargs="+", default=SIZES)
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument(
        "--backend", choices=("reference", "native", "both"), default="native"
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument("--quiet", action="store_true")
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--size", type=int, default=1_000, help=argparse.SUPPRESS)
    parser.add_argument(
        "--operation",
        choices=("split", "tokens"),
        default="split",
        help=argparse.SUPPRESS,
    )
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat must be at least 1")
    if args.child:
        print(json.dumps(child(args), sort_keys=True))
        return
    families = (
        (
            "statement",
            "nesting",
            "delimiters",
            "quote-opener",
            "comment-opener",
            "dollar-opener",
            "tuples",
            "upstream-tuples",
        )
        if args.family == "all"
        else (args.family,)
    )
    backends = ("reference", "native") if args.backend == "both" else (args.backend,)
    records = [
        run(
            argparse.Namespace(
                family=family,
                size=size,
                backend=backend,
                timeout=args.timeout,
            ),
            repetition,
        )
        for family in families
        for size in args.sizes
        for repetition in range(args.repeat)
        for backend in backends
    ]
    token_records = [
        run(
            argparse.Namespace(
                family=family,
                size=size,
                backend=backend,
                timeout=args.timeout,
            ),
            0,
            operation="tokens",
        )
        for family in families
        for size in args.sizes
        for backend in backends
    ]
    comparisons = {}
    if args.backend == "both":
        indexed = {
            (
                record.get("family"),
                record.get("size"),
                record.get("repetition"),
                record.get("backend_requested"),
            ): record
            for record in records
        }
        for family in families:
            for size in args.sizes:
                for repetition in range(args.repeat):
                    reference = indexed[(family, size, repetition, "reference")]
                    native = indexed[(family, size, repetition, "native")]
                    compatible = (
                        "output_sha256" in reference
                        and "output_sha256" in native
                        and reference["output_count"] == native["output_count"]
                        and reference["output_sha256"] == native["output_sha256"]
                    )
                    key = f"{family}/{size}/repeat={repetition}"
                    comparisons[key] = {
                        "compatible": compatible,
                        "native_route_verified": native.get("backend_observed")
                        == "native",
                        "reference_output_count": reference.get("output_count"),
                        "native_output_count": native.get("output_count"),
                        "reference_output_sha256": reference.get("output_sha256"),
                        "native_output_sha256": native.get("output_sha256"),
                    }
                    reference["output_compatible"] = compatible
                    native["output_compatible"] = compatible
    token_comparisons = {}
    if args.backend == "both":
        token_index = {
            (
                record.get("family"),
                record.get("size"),
                record.get("backend_requested"),
            ): record
            for record in token_records
        }
        for family in families:
            for size in args.sizes:
                reference = token_index[(family, size, "reference")]
                native = token_index[(family, size, "native")]
                exact = (
                    "token_sha256" in reference
                    and "token_sha256" in native
                    and reference["token_count"] == native["token_count"]
                    and reference["token_sha256"] == native["token_sha256"]
                )
                key = f"{family}/{size}"
                token_comparisons[key] = {
                    "exact": exact,
                    "reference_token_count": reference.get("token_count"),
                    "native_token_count": native.get("token_count"),
                    "reference_token_sha256": reference.get("token_sha256"),
                    "native_token_sha256": native.get("token_sha256"),
                }
                reference["exact"] = exact
                native["exact"] = exact
    report = {
        "schema": 1,
        "measurement": "fresh subprocess per case; getrusage lifetime peak RSS",
        "reference_version": sqlparse.__version__,
        "provenance": provenance(),
        "harness_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "command": [sys.executable, "-m", "benchmarks.scaling_memory", *sys.argv[1:]],
        "comparisons": comparisons,
        "token_comparisons": token_comparisons,
        "records": records,
        "token_records": token_records,
    }
    encoded = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(encoded)
    if args.quiet and args.output:
        print(
            json.dumps(
                {
                    "records": len(records),
                    "compatible": sum(
                        comparison["compatible"] for comparison in comparisons.values()
                    ),
                    "comparisons": len(comparisons),
                    "native_routes": sum(
                        comparison["native_route_verified"]
                        for comparison in comparisons.values()
                    ),
                    "output": str(args.output),
                    "token_comparisons": len(token_comparisons),
                    "exact_token_comparisons": sum(
                        comparison["exact"] for comparison in token_comparisons.values()
                    ),
                },
                indent=2,
            )
        )
    else:
        print(encoded, end="")
    if comparisons and not all(
        item["compatible"] and item["native_route_verified"]
        for item in comparisons.values()
    ):
        raise SystemExit(1)
    if token_comparisons and not all(
        item["exact"] for item in token_comparisons.values()
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
