"""Snapshot 0.6.0 and compare 0.6.1 without rewriting frozen expectations.

Snapshots are gzip JSON lines containing complete ordered results and canonical
tokens. Comparison retains exact old/new/native witnesses for every difference.
Run snapshot in an isolated 0.6.0 environment; compare in the rebuilt checkout.
"""

from __future__ import annotations

import argparse
import gzip
import io
import json
import platform
import sys
from pathlib import Path

import sqlparse

from benchmarks.corpus import digest, load_case, load_manifest
from benchmarks.upstream import ACTIVE_COMMIT, ACTIVE_ROOT, ROOT, UPSTREAM_COMMIT, check
from benchmarks.verification import (
    EXTENDED_CASES_PER_SEED,
    EXTENDED_SEEDS,
    generated_cases,
    verification_cases,
)

REFERENCE_SOURCE_FILES = ("lexer.py", "keywords.py", "engine/statement_splitter.py")


def cases():
    for case in load_manifest()["cases"]:
        sql, _ = load_case(case)
        yield case["id"], sql, "text"
    for case in verification_cases() + generated_cases(
        EXTENDED_SEEDS, EXTENDED_CASES_PER_SEED
    ):
        yield case.id, case.sql, case.input_mode


def outcome(call):
    try:
        return {"result": call()}
    except Exception as error:
        return {"error": {"type": type(error).__name__, "message": str(error)}}


def input_value(sql: str, mode: str):
    return io.StringIO(sql) if mode == "stream" else sql


def observe(sql: str, mode: str) -> dict:
    return {
        "splits": [
            outcome(
                lambda strip=strip: sqlparse.split(
                    input_value(sql, mode), strip_semicolon=strip
                )
            )
            for strip in (False, True)
        ],
        "tokens": outcome(
            lambda: [(str(kind), text) for kind, text in sqlparse.lexer.tokenize(sql)]
        ),
    }


def pinned_reference_sources(root: Path) -> dict[str, str]:
    """Read source identities from an inventory already validated by check()."""
    inventory = json.loads((root / "provenance.json").read_bytes())
    files = {entry["path"]: entry["sha256"] for entry in inventory["files"]}
    return {name: files[f"sqlparse/{name}"] for name in REFERENCE_SOURCE_FILES}


def reference_sources() -> dict:
    root = ROOT if sqlparse.__version__ == "0.6.0" else ACTIVE_ROOT
    installed = Path(sqlparse.__file__).parent
    files = {}
    for name in REFERENCE_SOURCE_FILES:
        raw = (installed / name).read_bytes()
        if raw != (root / "sqlparse" / name).read_bytes():
            raise ValueError(
                f"installed reference source differs from pinned source: {name}"
            )
        files[name] = digest(raw)
    return files


def snapshot(path: Path) -> None:
    if sqlparse.__version__ != "0.6.0":
        raise RuntimeError("snapshot requires isolated sqlparse 0.6.0")
    check()
    with gzip.open(path, "xt", encoding="utf-8") as stream:
        stream.write(
            json.dumps(
                {
                    "reference": sqlparse.__version__,
                    "python": sys.version,
                    "upstream_commit": UPSTREAM_COMMIT,
                    "reference_files": reference_sources(),
                }
            )
            + "\n"
        )
        for case_id, sql, mode in cases():
            record = {"id": case_id, "sql": sql, "mode": mode, **observe(sql, mode)}
            stream.write(json.dumps(record) + "\n")


def compare(snapshot_path: Path, output: Path) -> None:
    import fast_sqlparse
    from benchmarks.acceptance import provenance
    from benchmarks.corpus import require_reference

    require_reference()
    check()
    rows = []
    witnesses = []
    with gzip.open(snapshot_path, "rt", encoding="utf-8") as stream:
        old_provenance = json.loads(next(stream))
        if not isinstance(old_provenance, dict):
            raise ValueError("snapshot provenance must be an object")
        expected_provenance = {
            "reference": "0.6.0",
            "upstream_commit": UPSTREAM_COMMIT,
            "reference_files": pinned_reference_sources(ROOT),
        }
        for field, expected in expected_provenance.items():
            if old_provenance.get(field) != expected:
                raise ValueError(f"snapshot {field} provenance drift")
        if (
            not isinstance(old_provenance.get("python"), str)
            or not old_provenance["python"]
        ):
            raise ValueError("snapshot python provenance is missing")
        for case_id, sql, mode in cases():
            old = json.loads(next(stream))
            if (old["id"], old["sql"], old["mode"]) != (case_id, sql, mode):
                raise ValueError(f"snapshot workload drift: {case_id}")
            new = observe(sql, mode)
            # JSON normalizes canonical token pairs to arrays in both observations.
            new = json.loads(json.dumps(new))
            native = [
                outcome(
                    lambda strip=strip, sql=sql, mode=mode: (
                        fast_sqlparse._split_with_backend(
                            input_value(sql, mode), strip_semicolon=strip
                        )
                    )
                )
                for strip in (False, True)
            ]
            public = [
                outcome(
                    lambda strip=strip, sql=sql, mode=mode: fast_sqlparse.split(
                        input_value(sql, mode), strip_semicolon=strip
                    )
                )
                for strip in (False, True)
            ]
            splits_equal = (
                all(
                    ("result" in actual and expected == {"result": actual["result"][0]})
                    or actual == expected
                    for actual, expected in zip(native, new["splits"], strict=True)
                )
                and public == new["splits"]
            )
            native_tokens = None
            if all(item.get("result", (None, None))[1] == "native" for item in native):
                native_tokens = outcome(
                    lambda sql=sql: [
                        [str(kind), text]
                        for kind, text in fast_sqlparse._tokenize_native(sql)
                    ]
                )
            reference_equal = all(old[key] == new[key] for key in ("splits", "tokens"))
            tokens_equal = (
                native_tokens == new["tokens"] if native_tokens is not None else None
            )
            row = {
                "id": case_id,
                "mode": mode,
                "input_sha256": digest(sql.encode("utf-8", errors="surrogatepass")),
                "old_new_equal": reference_equal,
                "public_equal": splits_equal,
                "native_tokens_equal": tokens_equal,
                "routes": [item.get("result", (None, None))[1] for item in native],
            }
            rows.append(row)
            if not reference_equal or not splits_equal or tokens_equal is False:
                witnesses.append(
                    {
                        "sql": sql,
                        "strip_modes": [False, True],
                        "old": old,
                        "new": new,
                        "accelerated": native,
                        "public": public,
                        "native_tokens": native_tokens,
                        **row,
                    }
                )
        if stream.read():
            raise ValueError("snapshot contains unexpected extra cases")
    report = {
        "old_provenance": old_provenance,
        "new_provenance": provenance(),
        "snapshot_sha256": digest(snapshot_path.read_bytes()),
        "new_upstream_commit": ACTIVE_COMMIT,
        "platform": platform.platform(),
        "new_reference_files": reference_sources(),
        "cases": len(rows),
        "split_comparisons": len(rows) * 2,
        "old_new_differences": sum(not row["old_new_equal"] for row in rows),
        "public_differences": sum(not row["public_equal"] for row in rows),
        "native_token_differences": sum(
            row["native_tokens_equal"] is False for row in rows
        ),
        "native_split_routes": sum(row["routes"].count("native") for row in rows),
        "fallback_split_routes": sum(row["routes"].count("owned") for row in rows),
        "native_token_comparisons": sum(
            row["native_tokens_equal"] is not None for row in rows
        ),
        "fallback_token_exclusions": sum(
            row["native_tokens_equal"] is None for row in rows
        ),
        "rows": rows,
        "witnesses": witnesses,
    }
    with output.open("xb") as stream:
        stream.write(
            (json.dumps(report, ensure_ascii=True, indent=2) + "\n").encode("utf-8")
        )
    counts = {
        key: value for key, value in report.items() if key not in ("rows", "witnesses")
    }
    print(json.dumps(counts, indent=2))
    if witnesses:
        raise SystemExit("migration differences retained; investigate before adoption")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("snapshot", "compare"))
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.command == "snapshot":
        snapshot(args.snapshot)
    else:
        if args.output is None:
            parser.error("compare requires --output")
        compare(args.snapshot, args.output)


if __name__ == "__main__":
    main()
