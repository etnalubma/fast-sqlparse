"""Time complete materialized tokenizer outputs on frozen 1,000-repeat cases."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import statistics
import subprocess
import sys
import time
from functools import partial
from pathlib import Path

import sqlparse

import fast_sqlparse
from benchmarks.acceptance import provenance
from benchmarks.corpus import DATA, digest, load_case, load_manifest


def canonical(tokens: list[tuple[object, str]]) -> list[tuple[str, str]]:
    return [(str(token_type), value) for token_type, value in tokens]


def reference_tokens(sql: str) -> list[tuple[object, str]]:
    return list(sqlparse.lexer.tokenize(sql))


def native_tokens(sql: str) -> list[tuple[object, str]]:
    return fast_sqlparse._tokenize_native(sql)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=5)
    args = parser.parse_args()
    if args.samples < 1:
        parser.error("--samples must be positive")
    if fast_sqlparse._native is None:
        raise SystemExit("native extension is required")

    evidence = provenance()
    rows = []
    for case in load_manifest()["cases"]:
        if case["repetitions"] != 1_000:
            continue
        sql, _ = load_case(case)
        operations = (
            ("reference", partial(reference_tokens, sql)),
            ("native", partial(native_tokens, sql)),
        )
        results = {}
        for backend, operation in operations:
            durations = []
            token_stream = None
            for _ in range(args.samples):
                started = time.perf_counter()
                tokens = operation()
                durations.append(time.perf_counter() - started)
                token_stream = canonical(tokens)
            results[backend] = {"seconds": durations, "tokens": token_stream}
        if results["reference"]["tokens"] != results["native"]["tokens"]:
            raise RuntimeError(f"token mismatch in {case['id']}")
        rows.append(
            {
                "id": case["id"],
                "input_bytes": case["bytes"],
                "input_sha256": case["input_sha256"],
                "token_count": len(results["reference"]["tokens"]),
                "reference_seconds": results["reference"]["seconds"],
                "native_seconds": results["native"]["seconds"],
                "reference_mean_seconds": statistics.mean(
                    results["reference"]["seconds"]
                ),
                "native_mean_seconds": statistics.mean(results["native"]["seconds"]),
                "exact_tokens": True,
            }
        )

    report = {
        "schema": 1,
        "reference": sqlparse.__version__,
        "measurement": (
            "complete materialized canonical token lists; sequential samples"
        ),
        "samples_per_backend_case": args.samples,
        "manifest_sha256": digest((DATA / "manifest.json").read_bytes()),
        "provenance": {
            **evidence,
            "platform": platform.platform(),
            "python": sys.version,
            "python_executable": sys.executable,
            "wrapper_sha256": hashlib.sha256(
                Path(fast_sqlparse.__file__).read_bytes()
            ).hexdigest(),
            "harness_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "source_revision": subprocess.run(
                ["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True
            ).stdout.strip(),
        },
        "cases": rows,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(
        json.dumps(
            {"cases": len(rows), "samples": args.samples, "output": str(args.output)}
        )
    )


if __name__ == "__main__":
    main()
