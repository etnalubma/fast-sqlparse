"""Frozen-corpus integrity, non-gating diagnostics, and strict native acceptance.

Run from the repository root with ``python -m benchmarks.acceptance --help``.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import platform
import subprocess
import sys
from pathlib import Path

import sqlparse

from benchmarks.corpus import (
    DATA,
    OPTIONS,
    REFERENCE,
    batch_ids,
    digest,
    freeze,
    load_case,
    load_manifest,
    require_reference,
)
from benchmarks.upstream import check as check_upstream
from benchmarks.verification import CASES_PER_SEED, SEEDS, verification_cases


def difference(actual: list, expected: list) -> dict | None:
    """Compare ordered elements, including unequal lengths; retain first evidence."""
    sentinel = object()
    count = 0
    first = None
    for index, (left, right) in enumerate(
        itertools.zip_longest(actual, expected, fillvalue=sentinel)
    ):
        if left != right:
            count += 1
            if first is None:
                first = {
                    "index": index,
                    "actual": None if left is sentinel else left,
                    "expected": None if right is sentinel else right,
                }
    if first is None:
        return None
    return {
        "different_positions": count,
        "first": first,
        "actual_count": len(actual),
        "expected_count": len(expected),
    }


def error_details(error: Exception) -> dict:
    return {"type": type(error).__name__, "message": str(error)}


def inspect_case(case_id: str, sql: str, strip: bool, expected: list[str]) -> dict:
    import fast_sqlparse

    encoded_sql = sql.encode("utf-8", errors="surrogatepass")
    result = {
        "id": case_id,
        "strip_semicolon": strip,
        "input_sha256": digest(encoded_sql),
        "bytes": len(encoded_sql),
        "backend": None,
        "split_equal": False,
        "split_difference": None,
        "split_error": None,
        "tokens_equal": None,
        "token_difference": None,
        "token_error": None,
    }
    try:
        actual = fast_sqlparse.split(sql, encoding=None, strip_semicolon=strip)
        routed, backend = fast_sqlparse._split_with_backend(sql, None, strip)
        result["backend"] = backend
        result["split_difference"] = difference(actual, expected)
        result["split_equal"] = actual == expected and routed == actual
        if routed != actual:
            result["split_error"] = {
                "type": "RoutingDisagreement",
                "message": "diagnostic/public differ",
            }
    except Exception as error:
        result["split_error"] = error_details(error)
    try:
        actual_tokens = fast_sqlparse._tokenize_native(sql)
        expected_tokens = list(sqlparse.lexer.tokenize(sql))
        # Token families are independent; compare full paths and text explicitly.
        actual_tokens = [(tuple(kind), value) for kind, value in actual_tokens]
        expected_tokens = [(tuple(kind), value) for kind, value in expected_tokens]
        result["tokens_equal"] = actual_tokens == expected_tokens
        delta = difference(actual_tokens, expected_tokens)
        if delta:
            for side in ("actual", "expected"):
                token = delta["first"][side]
                if token is not None:
                    delta["first"][side] = (str(token[0]), token[1])
        result["token_difference"] = delta
        result["token_count"] = len(expected_tokens)
    except Exception as error:
        result["token_error"] = error_details(error)
    return result


def strict_failures(results: list[dict]) -> list[str]:
    failures = []
    for result in results:
        reasons = []
        if result["backend"] != "native":
            reasons.append(f"backend={result['backend']}")
        if not result["split_equal"]:
            reasons.append("split mismatch/error")
        if result["tokens_equal"] is not True:
            reasons.append("token mismatch/unavailable")
        if reasons:
            failures.append(f"{result['id']}: {', '.join(reasons)}")
    return failures


def aggregate_ratios(ratios: dict[str, float]) -> float:
    if set(ratios) != set(batch_ids()):
        raise ValueError("aggregate requires exactly the 12 frozen batch ratios")
    if any(not math.isfinite(value) or value <= 0 for value in ratios.values()):
        raise ValueError("ratios must be finite and positive")
    return math.exp(sum(math.log(ratios[key]) for key in batch_ids()) / 12)


def check_reference() -> None:
    require_reference()
    check_upstream()
    for case in load_manifest()["cases"]:
        sql, expected = load_case(case)
        if sqlparse.split(sql, **OPTIONS) != expected:
            raise ValueError(f"reference output drift: {case['id']}")


def summary(results: list[dict]) -> dict:
    return {
        "cases": len(results),
        "split_equal": sum(result["split_equal"] for result in results),
        "split_mismatches": sum(not result["split_equal"] for result in results),
        "token_equal": sum(result["tokens_equal"] is True for result in results),
        "token_mismatches": sum(result["tokens_equal"] is False for result in results),
        "token_unavailable": sum(result["tokens_equal"] is None for result in results),
        "native": sum(result["backend"] == "native" for result in results),
        "fallback": sum(result["backend"] == "owned" for result in results),
        "routing_errors": sum(result["backend"] is None for result in results),
    }


def _command(*args: str) -> str:
    return subprocess.check_output(args, text=True).strip()


def provenance() -> dict:
    import fast_sqlparse

    extension = fast_sqlparse._native
    return {
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "rustc": _command("rustc", "--version"),
        "source_revision": _command("git", "rev-parse", "HEAD"),
        "working_tree_dirty": bool(_command("git", "status", "--porcelain")),
        "native_source_sha256": digest(Path("src/lib.rs").read_bytes()),
        "extension_sha256": digest(Path(extension.__file__).read_bytes())
        if extension
        else None,
        "extension_available": extension is not None,
        "extension_build_profile": os.environ.get(
            "FAST_SQLPARSE_BUILD_PROFILE", "unknown"
        ),
        "sqlparse": sqlparse.__version__,
        "manifest_sha256": digest((DATA / "manifest.json").read_bytes()),
    }


def baseline(*, batches_only: bool = False) -> dict:
    require_reference()
    check_upstream()
    batches = []
    for case in load_manifest()["cases"]:
        sql, expected = load_case(case)
        # Validate frozen reference outputs before inspecting the implementation.
        if sqlparse.split(sql, **OPTIONS) != expected:
            raise ValueError(f"reference output drift: {case['id']}")
        batches.append(inspect_case(case["id"], sql, False, expected))
    verification = []
    if not batches_only:
        for case in verification_cases():
            for strip in (False, True):
                result = inspect_case(
                    f"{case.id}/strip={strip}",
                    case.sql,
                    strip,
                    sqlparse.split(case.sql, strip_semicolon=strip),
                )
                result["source"] = case.source
                # Retain complete small inputs for reproducible investigation.
                result["sql"] = case.sql
                verification.append(result)
    return {
        "schema": 2,
        "gating": False,
        "provenance": provenance(),
        "generator": {
            "algorithm": "Python random.Random (MT19937), verification.py v1",
            "seeds": SEEDS,
            "cases_per_seed": CASES_PER_SEED,
            "stripping_modes": [False, True],
        },
        "batch_summary": summary(batches),
        "verification_summary": summary(verification),
        "native_acceptance": "failed" if strict_failures(batches) else "passed",
        "batch_failures": strict_failures(batches),
        "batches": batches,
        "verification": verification,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    freeze_parser = subparsers.add_parser(
        "freeze", help="initial freeze; never overwrites artifacts"
    )
    freeze_parser.add_argument("--destination", type=Path, required=True)
    subparsers.add_parser(
        "check", help="verify hashes, upstream sources, and all reference outputs"
    )
    aggregate = subparsers.add_parser(
        "aggregate", help="report all 12 pyperf ratios and geometric mean"
    )
    aggregate.add_argument("timings", type=Path)
    aggregate.add_argument(
        "--reference",
        choices=("0.6.0", REFERENCE),
        default=REFERENCE,
        help=(
            "explicitly select historical 0.6.0 aggregation; "
            "default is the adopted reference"
        ),
    )
    for name in ("baseline", "strict"):
        child = subparsers.add_parser(name)
        child.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.command == "freeze":
        freeze(args.destination)
        return
    if args.command == "check":
        check_reference()
        print(
            "Verified 12 frozen batch inputs, exact reference outputs, "
            "and pinned upstream sources."
        )
        return
    if args.command == "aggregate":
        from benchmarks.acceptance_timing import timing_report

        print(
            json.dumps(timing_report(args.timings, reference=args.reference), indent=2)
        )
        return
    report = baseline(batches_only=args.command == "strict")
    report["gating"] = args.command == "strict"
    if args.output:
        # Diagnostic inputs include lone surrogates. Escape them without changing
        # the frozen corpus's historical JSON serialization.
        args.output.write_text(
            json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8"
        )
    print(
        json.dumps(
            {
                key: report[key]
                for key in (
                    "gating",
                    "batch_summary",
                    "verification_summary",
                    "native_acceptance",
                    "batch_failures",
                )
            },
            indent=2,
        )
    )
    if args.command == "strict" and report["batch_failures"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
