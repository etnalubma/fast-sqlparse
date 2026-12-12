"""Capture a compact, exact-output benchmark from an installed release wheel."""

from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.metadata
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from benchmarks.evidence_capture import (
    new_output_path,
    package_origins,
    wheel_provenance,
    write_json,
)
from benchmarks.tree_comparison import check_parent_links, tree_shape

WARMUPS = 2
SAMPLES = 7
SHORT_SPLIT_SQL = "SELECT 1;"
BATCH_SPLIT_SQL = "select 1;\n" * 100
PARSE_SQL = "select 1;\n" * 10_000


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _cpu_model() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            name, separator, value = line.partition(":")
            if separator and name.strip() in {"model name", "Hardware"}:
                return value.strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def _shape_digest(shapes: Any) -> str:
    encoded = json.dumps(shapes, ensure_ascii=True, separators=(",", ":")).encode()
    return _sha256(encoded)


def _tree_digest(statements: Any) -> str:
    shapes = []
    for statement in statements:
        if statement.parent is not None:
            raise AssertionError("statement root unexpectedly has a parent")
        check_parent_links(statement)
        shapes.append(tree_shape(statement))
    return _shape_digest(shapes)


def _capture_route(
    operation: Callable[[], Any], fast: Any
) -> tuple[Any, dict[str, Any]]:
    sources = []
    original_factory = fast._native_token_stream

    def capture_source(sql: Any, encoding: str | None):
        source = original_factory(sql, encoding)
        sources.append(source)
        return source

    fast._native_token_stream = capture_source
    try:
        result = operation()
    finally:
        fast._native_token_stream = original_factory
    if len(sources) != 1:
        raise AssertionError(
            f"expected one parse token source, observed {len(sources)}"
        )
    return result, sources[0].route_report()


def _first_yield(package: Any, sql: str):
    stream = package.parsestream(sql)
    try:
        return next(stream)
    finally:
        stream.close()


def _assert_native_parse_route(route: dict[str, Any], operation: str) -> None:
    tokens = route.get("tokens")
    if not tokens or tokens["native"] <= 0 or tokens["owned"] != 0:
        raise AssertionError(f"{operation} did not use only native scanning: {route}")


def _sample_operation(
    operation: Callable[[], Any],
    expected: Any,
    observe: Callable[[Any], Any],
) -> list[int]:
    for _ in range(WARMUPS):
        if observe(operation()) != expected:
            raise AssertionError("warmup output differs from the reference")
    samples = []
    for _ in range(SAMPLES):
        started = time.perf_counter_ns()
        actual = operation()
        elapsed = time.perf_counter_ns() - started
        if observe(actual) != expected:
            raise AssertionError("timed output differs from the reference")
        samples.append(elapsed)
    return samples


def _sample_first_yield(package: Any, sql: str, expected_shape: Any) -> list[int]:
    def run_once(timed: bool) -> int:
        started = time.perf_counter_ns() if timed else 0
        stream = package.parsestream(sql)
        statement = next(stream)
        elapsed = time.perf_counter_ns() - started if timed else 0
        stream.close()
        if tree_shape(statement) != expected_shape:
            raise AssertionError("first statement differs from the reference")
        return elapsed

    for _ in range(WARMUPS):
        run_once(False)
    return [run_once(True) for _ in range(SAMPLES)]


def _summary(samples: list[int]) -> dict[str, Any]:
    return {"samples_ns": samples, "median_ns": statistics.median(samples)}


def run_benchmark(wheel: Path) -> dict[str, Any]:
    import sqlparse

    import fast_sqlparse as fast

    if fast._native is None:
        raise RuntimeError("the release wheel did not load its native extension")
    if sqlparse.__version__ != "0.6.1":
        raise RuntimeError(f"expected sqlparse==0.6.1, got {sqlparse.__version__}")
    artifact = wheel_provenance(wheel, package_origins())

    split_cases = {
        "short_split": SHORT_SPLIT_SQL,
        "batch_split": BATCH_SPLIT_SQL,
    }
    split_expected = {name: sqlparse.split(sql) for name, sql in split_cases.items()}
    split_routes = {}
    for name, sql in split_cases.items():
        result, route = fast._split_with_backend(sql)
        if result != split_expected[name] or route != "native":
            raise AssertionError(f"split preflight failed for {name}: {route}")
        split_routes[name] = route

    expected_parse = tuple(sqlparse.parse(PARSE_SQL))
    expected_shapes = [tree_shape(statement) for statement in expected_parse]
    first_expected = expected_shapes[0]
    parse_cases = {
        "parsestream_first": lambda package: _first_yield(package, PARSE_SQL),
        "parsestream_full": lambda package: tuple(package.parsestream(PARSE_SQL)),
        "parse_full": lambda package: package.parse(PARSE_SQL),
    }
    parse_routes = {}
    for name, factory in parse_cases.items():
        actual, route = _capture_route(lambda factory=factory: factory(fast), fast)
        if name == "parsestream_first":
            if tree_shape(actual) != first_expected:
                raise AssertionError("first-yield preflight differs from reference")
        elif [tree_shape(statement) for statement in actual] != expected_shapes:
            raise AssertionError(f"parse preflight differs from reference: {name}")
        _assert_native_parse_route(route, name)
        parse_routes[name] = route

    rows: dict[str, Any] = {}
    for name, sql in split_cases.items():

        def candidate(sql: str = sql) -> list[str]:
            return fast.split(sql)

        def reference(sql: str = sql) -> list[str]:
            return sqlparse.split(sql)

        rows[name] = {
            "input": sql,
            "input_sha256": _sha256(sql.encode("utf-8")),
            "output_sha256": _sha256(
                json.dumps(split_expected[name], ensure_ascii=True).encode()
            ),
            "exact_match": True,
            "route": split_routes[name],
            "reference": _summary(
                _sample_operation(reference, split_expected[name], lambda x: x)
            ),
            "candidate": _summary(
                _sample_operation(candidate, split_expected[name], lambda x: x)
            ),
        }

    rows["parsestream_first"] = {
        "input": PARSE_SQL,
        "input_sha256": _sha256(PARSE_SQL.encode("utf-8")),
        "first_statement_sha256": _sha256(
            json.dumps(first_expected, ensure_ascii=True).encode()
        ),
        "exact_match": True,
        "route": parse_routes["parsestream_first"],
        "reference": _summary(_sample_first_yield(sqlparse, PARSE_SQL, first_expected)),
        "candidate": _summary(_sample_first_yield(fast, PARSE_SQL, first_expected)),
    }

    for name, operation in (
        ("parsestream_full", lambda package: tuple(package.parsestream(PARSE_SQL))),
        ("parse_full", lambda package: package.parse(PARSE_SQL)),
    ):
        expected_tree_digest = _shape_digest(expected_shapes)
        rows[name] = {
            "input": PARSE_SQL,
            "input_sha256": _sha256(PARSE_SQL.encode("utf-8")),
            "statement_count": len(expected_parse),
            "tree_sha256": expected_tree_digest,
            "exact_match": True,
            "route": parse_routes[name],
            "reference": _summary(
                _sample_operation(
                    lambda operation=operation: operation(sqlparse),
                    expected_tree_digest,
                    _tree_digest,
                )
            ),
            "candidate": _summary(
                _sample_operation(
                    lambda operation=operation: operation(fast),
                    expected_tree_digest,
                    _tree_digest,
                )
            ),
        }

    root = Path(__file__).resolve().parents[1]
    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        text=True,
        capture_output=True,
        check=False,
    )
    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=root,
        text=True,
        capture_output=True,
        check=False,
    )
    return {
        "schema": 1,
        "captured_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source_revision": (
            revision.stdout.strip() if revision.returncode == 0 else None
        ),
        "source_tree_clean": status.returncode == 0 and not status.stdout,
        "fast_sqlparse_version": importlib.metadata.version("fast-sqlparse"),
        "reference_version": sqlparse.__version__,
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_model": _cpu_model(),
        "cpu_count": os.cpu_count(),
        "build_profile": os.environ.get("FAST_SQLPARSE_BUILD_PROFILE"),
        "harness_sha256": _sha256(Path(__file__).read_bytes()),
        "extension_sha256": _sha256(Path(fast._native.__file__).read_bytes()),
        "wheel": {
            "filename": wheel.name,
            "sha256": artifact["sha256"],
            "checked_files": artifact["checked_files"],
        },
        "timing_protocol": {"warmups": WARMUPS, "samples": SAMPLES},
        "rows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if (
        sys.platform != "linux"
        or platform.machine() not in {"x86_64", "AMD64"}
        or sys.version_info[:2] != (3, 12)
    ):
        raise SystemExit("release benchmark requires Linux x86-64 and CPython 3.12")
    output = args.output or new_output_path("release-benchmark", ".json")
    if output.exists():
        raise SystemExit(f"refusing to overwrite report: {output}")
    report = run_benchmark(args.wheel)
    write_json(output, report)
    print(f"wrote {output}")
    print(f"wheel sha256={report['wheel']['sha256']}; rows={', '.join(report['rows'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
