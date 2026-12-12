"""Compare Django's SQL-script preparation with sqlparse and fast_sqlparse."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import sys
import time
from pathlib import Path
from typing import Any

DJANGO_VERSION = "5.2.17"
REFERENCE_VERSION = "0.6.1"
SAMPLES = 7
WARMUPS = 2

SQL_INPUTS = {
    "schema_and_index": (
        "-- Django-style schema setup\n"
        'CREATE TABLE "inventory_item" (\n'
        '    "id" integer NOT NULL PRIMARY KEY,\n'
        "    \"label\" varchar(80) DEFAULT 'semi;colon' NOT NULL\n"
        ");\n"
        'CREATE INDEX "inventory_item_label_idx" '
        'ON "inventory_item" ("label");\n'
        "-- trailing backend note\n"
    ),
    "quoted_unicode_values": (
        'INSERT INTO "inventory_item" ("label") VALUES '
        "('O''Reilly; catalogue'), ('雪と珈琲');\n"
        'UPDATE "inventory_item" SET "label" = \'done\' WHERE "id" = 1;'
    ),
    "transaction_script": (
        "BEGIN;\n"
        "-- comments are removed by Django's script preparation\n"
        'DELETE FROM "inventory_item" WHERE "id" < 0;\n'
        "COMMIT;\n"
    ),
}


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _timed_calls(
    operation: Any,
    arguments: tuple[Any, ...],
    expected: Any,
) -> list[int]:
    for _ in range(WARMUPS):
        if operation(*arguments) != expected:
            raise AssertionError("warmup output differs from the reference")
    samples = []
    for _ in range(SAMPLES):
        started = time.perf_counter_ns()
        actual = operation(*arguments)
        elapsed = time.perf_counter_ns() - started
        if actual != expected:
            raise AssertionError("timed output differs from the reference")
        samples.append(elapsed)
    return samples


def _prepare(operations: Any, sql: str) -> list[str]:
    return operations.BaseDatabaseOperations(connection=None).prepare_sql_script(sql)


def _capture_candidate(
    operations: Any, candidate: Any
) -> tuple[dict[str, list[str]], list[dict[str, Any]], list[str]]:
    split_calls: list[dict[str, Any]] = []
    format_routes: list[str] = []
    format_events: list[list[str]] = []
    original_sqlparse = operations.sqlparse
    original_split_backend = candidate._split_with_backend
    original_format = candidate.format
    original_format_owned = candidate._format_owned
    original_native_format = candidate._native.format_simple_select

    def track_split_backend(*args, **kwargs):
        result = original_split_backend(*args, **kwargs)
        split_calls.append(
            {
                "input_sha256": _sha256(args[0].encode("utf-8")),
                "statements": result[0],
                "backend": result[1],
            }
        )
        return result

    def track_owned_format(*args, **kwargs):
        if format_events:
            format_events[-1].append("owned")
        return original_format_owned(*args, **kwargs)

    def track_native_format(*args, **kwargs):
        result = original_native_format(*args, **kwargs)
        if format_events:
            format_events[-1].append("native" if result[0] is not None else "rejected")
        return result

    def track_public_format(*args, **kwargs):
        events: list[str] = []
        format_events.append(events)
        try:
            return original_format(*args, **kwargs)
        finally:
            if "native" in events:
                route = "native"
            elif "rejected" in events and "owned" in events:
                route = "hybrid"
            elif "owned" in events:
                route = "owned"
            else:
                route = "unknown"
            format_routes.append(route)

    candidate._split_with_backend = track_split_backend
    candidate.format = track_public_format
    candidate._format_owned = track_owned_format
    candidate._native.format_simple_select = track_native_format
    operations.sqlparse = candidate
    try:
        prepared = {name: _prepare(operations, sql) for name, sql in SQL_INPUTS.items()}
    finally:
        operations.sqlparse = original_sqlparse
        candidate._split_with_backend = original_split_backend
        candidate.format = original_format
        candidate._format_owned = original_format_owned
        candidate._native.format_simple_select = original_native_format

    return prepared, split_calls, format_routes


def run_probe() -> dict[str, Any]:
    import django
    import sqlparse
    from django.conf import settings

    import fast_sqlparse

    if not settings.configured:
        settings.configure(
            SECRET_KEY="fast-sqlparse-downstream-probe",
            DATABASES={
                "default": {
                    "ENGINE": "django.db.backends.sqlite3",
                    "NAME": ":memory:",
                }
            },
            INSTALLED_APPS=[],
        )
    django.setup()
    from django.db.backends.base import operations

    django_version = importlib.metadata.version("Django")
    if django_version != DJANGO_VERSION:
        raise RuntimeError(
            f"expected Django=={DJANGO_VERSION}, got Django=={django_version}"
        )
    if sqlparse.__version__ != REFERENCE_VERSION:
        raise RuntimeError(
            f"expected sqlparse=={REFERENCE_VERSION}, got {sqlparse.__version__}"
        )
    if fast_sqlparse._native is None:
        raise RuntimeError("the fast_sqlparse native extension is not loaded")
    if operations.sqlparse is not sqlparse:
        raise RuntimeError(
            "Django's operations module did not import upstream sqlparse"
        )

    reference_prepared = {
        name: _prepare(operations, sql) for name, sql in SQL_INPUTS.items()
    }
    reference_splits = {name: sqlparse.split(sql) for name, sql in SQL_INPUTS.items()}
    candidate_prepared, split_calls, format_routes = _capture_candidate(
        operations, fast_sqlparse
    )
    if len(split_calls) != len(SQL_INPUTS):
        raise AssertionError(
            f"expected {len(SQL_INPUTS)} candidate split calls, got {len(split_calls)}"
        )
    candidate_splits = {
        name: [
            call["statements"]
            for call in split_calls
            if call["input_sha256"] == _sha256(sql.encode("utf-8"))
        ][0]
        for name, sql in SQL_INPUTS.items()
    }

    if candidate_splits != reference_splits:
        raise AssertionError("Django candidate split results differ from upstream")
    if candidate_prepared != reference_prepared:
        raise AssertionError("Django prepared SQL differs from upstream")
    if any(call["backend"] != "native" for call in split_calls):
        raise AssertionError(
            f"Django did not reach native candidate split: {split_calls}"
        )
    expected_format_calls = sum(map(len, reference_splits.values()))
    if len(format_routes) != expected_format_calls or "unknown" in format_routes:
        raise AssertionError(
            f"Django did not reach candidate format calls: {format_routes}"
        )

    reference_operation = operations.sqlparse
    reference_timings = {
        name: {
            "prepare_sql_script_ns": _timed_calls(
                lambda sql: _prepare(operations, sql), (sql,), reference_prepared[name]
            ),
            "split_ns": _timed_calls(
                reference_operation.split,
                (sql,),
                reference_splits[name],
            ),
        }
        for name, sql in SQL_INPUTS.items()
    }

    operations.sqlparse = fast_sqlparse
    try:
        candidate_timings = {
            name: {
                "prepare_sql_script_ns": _timed_calls(
                    lambda sql: _prepare(operations, sql),
                    (sql,),
                    candidate_prepared[name],
                ),
                "split_ns": _timed_calls(
                    fast_sqlparse.split,
                    (sql,),
                    candidate_splits[name],
                ),
            }
            for name, sql in SQL_INPUTS.items()
        }
    finally:
        operations.sqlparse = reference_operation

    return {
        "django_version": django_version,
        "reference_version": sqlparse.__version__,
        "fast_sqlparse_version": fast_sqlparse.__version__,
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "build_profile": os.environ.get("FAST_SQLPARSE_BUILD_PROFILE"),
        "extension_sha256": _sha256(Path(fast_sqlparse._native.__file__).read_bytes()),
        "cases": {
            name: {
                "sql": sql,
                "input_sha256": _sha256(sql.encode("utf-8")),
                "reference_split": reference_splits[name],
                "candidate_split": candidate_splits[name],
                "reference_prepared": reference_prepared[name],
                "candidate_prepared": candidate_prepared[name],
                "exact_match": True,
                "reference_timing": reference_timings[name],
                "candidate_timing": candidate_timings[name],
            }
            for name, sql in SQL_INPUTS.items()
        },
        "candidate_calls": {
            "split": len(split_calls),
            "split_routes": [call["backend"] for call in split_calls],
            "format": len(format_routes),
            "format_routes": format_routes,
        },
        "timing_protocol": {"warmups": WARMUPS, "samples": SAMPLES},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    report = run_probe()
    encoded = json.dumps(report, indent=2, ensure_ascii=True) + "\n"
    if args.output is None:
        sys.stdout.write(encoded)
        return 0
    if args.output.exists():
        raise SystemExit(f"refusing to overwrite report: {args.output}")
    args.output.write_text(encoded, encoding="utf-8")
    print(f"wrote {args.output}")
    print(
        "Django prepared SQL matches sqlparse==0.6.1; "
        f"candidate calls: {report['candidate_calls']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
