"""Retain deletion-minimal token mismatch witnesses from the diagnostic baseline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import sqlparse

import fast_sqlparse
from benchmarks.corpus import DATA, digest, json_bytes, require_reference


def token_mismatch(sql: str) -> bool:
    try:
        return [(tuple(t), v) for t, v in fast_sqlparse._tokenize_native(sql)] != [
            (tuple(t), v) for t, v in sqlparse.lexer.tokenize(sql)
        ]
    except Exception:
        # Token errors (e.g. missing extension) are availability gaps, not mismatches.
        return False


def minimize(sql: str) -> str:
    """Deterministic ddmin followed by single-character deletion to a fixed point.

    These are witnesses to a token mismatch, not necessarily the same root cause
    as the original input. Full inputs and first differences stay in baseline.json.
    """
    width = max(1, len(sql) // 2)
    while width:
        index = 0
        while index < len(sql):
            candidate = sql[:index] + sql[index + width :]
            if token_mismatch(candidate):
                sql = candidate
                index = 0
            else:
                index += width
        width //= 2
    return sql


def retain(baseline: Path, output: Path) -> None:
    require_reference()
    report = json.loads(baseline.read_bytes())
    witnesses = {}
    for case in report["verification"]:
        if case["tokens_equal"] is not False:
            continue
        # Both strip modes share the same token stream; minimize once per input.
        key = case["input_sha256"]
        if key not in witnesses:
            original = case["sql"]
            if not token_mismatch(original):
                raise ValueError(
                    f"baseline mismatch no longer reproduced: {case['id']}"
                )
            small = minimize(original)
            witnesses[key] = {
                "original_input_sha256": key,
                "case_ids": [],
                "sql": small,
                "sha256": digest(small.encode("utf-8")),
            }
        witnesses[key]["case_ids"].append(case["id"])
    output.write_bytes(
        json_bytes(
            {
                "schema": 1,
                "baseline_sha256": digest(baseline.read_bytes()),
                "algorithm": (
                    "deterministic chunk deletion, then single-character fixed point"
                ),
                "claim": (
                    "deletion-minimal witnesses; root-cause equivalence is not claimed"
                ),
                "witnesses": list(witnesses.values()),
            }
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=DATA / "baseline.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    retain(args.baseline, args.output)


if __name__ == "__main__":
    main()
