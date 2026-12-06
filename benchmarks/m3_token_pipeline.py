"""Issue #113 complete-operation profiles for the shared token pipeline."""

from __future__ import annotations

import argparse
import cProfile
import gc
import json
import pstats
import statistics
import subprocess
import sys
from pathlib import Path

import sqlparse

import fast_sqlparse as fast
from benchmarks import m3_c_grouping as workloads, m3_controlled_timing as controlled
from benchmarks.evidence_capture import digest, new_output_path, write_json
from benchmarks.tree_comparison import check_parent_links, tree_shape


def stage(filename, function):
    if "next_token" in function or "TokenCursor" in function:
        return "native scan and binding materialization (inseparable in cProfile)"
    if filename.endswith("lexer.py") or filename == "~" and "re.Pattern" in function:
        return "owned scanning"
    if filename.endswith("statement_splitter.py"):
        return "owned segmentation"
    if filename.endswith("__init__.py") and function == "__next__":
        return "native delivery and token mapping"
    if filename.endswith("sql.py") and function == "__init__":
        return "public object construction"
    if filename.endswith(("grouping.py", "sql.py", "utils.py")):
        return "grouping and navigation"
    return "dispatch, configuration and other builtins"


def profile_report():
    manifest, cases = workloads.load_inputs()
    report = {
        "command": [
            sys.executable,
            "-m",
            "benchmarks.m3_token_pipeline",
            *sys.argv[1:],
        ],
        "environment": workloads.environment(),
        "provenance": workloads.source_fingerprints(fast),
        "profile_harness_sha256": digest(Path(__file__)),
        "profile_calls": 5,
        "notes": "Exclusive categories are attribution, not uninstrumented timings. "
        "Native scanning and binding allocations share a cProfile frame.",
        "cases": {},
    }
    for case_id in manifest["profile_cases"]:
        text = cases[case_id]["sql"]
        records = {}
        for operation in ("tokenize", "parse", "parsestream"):
            modes = (
                ("owned", "pipeline")
                if operation == "tokenize"
                else ("owned", "cursor", "pipeline")
            )
            for mode in modes:
                fast._NATIVE_PARSE_ENABLED = mode != "owned"
                fast._NATIVE_SEGMENTATION_ENABLED = mode == "pipeline"
                fast.lexer._NATIVE_TOKENIZE_ENABLED = (
                    operation == "tokenize" and mode == "pipeline"
                )

                def call(operation=operation, text=text):
                    if operation == "tokenize":
                        return list(fast.lexer.tokenize(text))
                    return tuple(getattr(fast, operation)(text))

                actual = call()
                if operation == "tokenize":
                    assert [(tuple(k), v) for k, v in actual] == [
                        (tuple(k), v) for k, v in sqlparse.lexer.tokenize(text)
                    ]
                else:
                    assert [tree_shape(s) for s in actual] == [
                        tree_shape(s) for s in sqlparse.parse(text)
                    ]
                    for statement in actual:
                        check_parent_links(statement)
                profiler = cProfile.Profile()
                profiler.enable()
                for _ in range(5):
                    call()
                profiler.disable()
                stats = pstats.Stats(profiler)
                entries = []
                totals = {}
                for (filename, line, function), (
                    cc,
                    nc,
                    tt,
                    ct,
                    _,
                ) in stats.stats.items():
                    label = stage(filename, function)
                    totals[label] = totals.get(label, 0) + tt
                    entries.append(
                        {
                            "file": filename,
                            "line": line,
                            "function": function,
                            "primitive_calls": cc,
                            "calls": nc,
                            "exclusive_seconds": tt,
                            "inclusive_seconds": ct,
                        }
                    )
                records[f"{operation}/{mode}"] = {
                    "reference_equal": True,
                    "total_seconds": stats.total_tt,
                    "exclusive_seconds_by_stage": totals,
                    "functions": sorted(entries, key=lambda e: -e["exclusive_seconds"]),
                }
        report["cases"][case_id] = records
    return report


def memory_worker(case_id, backend):
    _, cases = workloads.load_inputs({case_id})
    controlled.configure(fast, "pipeline", backend)
    package = sqlparse if backend == "reference" else fast
    package.parse("SELECT a, b FROM t;")
    gc.collect()
    baseline = workloads.current_peak_rss_bytes()
    if backend == "reference":
        result, route = package.parse(cases[case_id]["sql"]), None
    else:
        result, route = fast._parse_complete_with_route(
            cases[case_id]["sql"], native_tokens=backend == "candidate"
        )
    peak = workloads.current_peak_rss_bytes()
    if backend == "candidate" and route["statements"]["native_segmented"] != len(
        result
    ):
        raise RuntimeError("memory worker did not use native segmentation")
    return {
        "case": case_id,
        "backend": backend,
        "input_sha256": cases[case_id]["input_sha256"],
        "input_bytes": cases[case_id]["input_bytes"],
        "baseline_peak_rss_bytes": baseline,
        "peak_rss_bytes": peak,
        "call_raised_peak": peak > baseline,
        "result_sha256": controlled.signature(result, "parse"),
        "route": route,
    }


def memory_report():
    # Keep the parent small until every fresh-exec worker has completed.
    manifest, _ = workloads.load_inputs(set())
    report = {
        "command": [
            sys.executable,
            "-m",
            "benchmarks.m3_token_pipeline",
            *sys.argv[1:],
        ],
        "provenance": workloads.source_fingerprints(fast),
        "harness_sha256": digest(Path(__file__)),
        "environment": workloads.environment(),
        "repeats": 5,
        "cases": {},
    }
    for case in manifest["memory_cases"]:
        records = {backend: [] for backend in ("owned", "candidate", "reference")}
        for _ in range(5):
            for backend in records:
                if backend == "reference" and records[backend]:
                    continue
                command = [
                    sys.executable,
                    "-m",
                    "benchmarks.m3_token_pipeline",
                    "--memory-worker",
                    case,
                    backend,
                ]
                completed = subprocess.run(
                    command, capture_output=True, text=True, timeout=900
                )
                write_json(
                    new_output_path("issue-113-memory-worker", ".json"),
                    {
                        "command": command,
                        "returncode": completed.returncode,
                        "stdout": completed.stdout,
                        "stderr": completed.stderr,
                    },
                )
                completed.check_returncode()
                records[backend].append(json.loads(completed.stdout))
        if len({r["result_sha256"] for rows in records.values() for r in rows}) != 1:
            raise RuntimeError("isolated memory trees differ")
        medians = {
            mode: statistics.median(r["peak_rss_bytes"] for r in rows)
            for mode, rows in records.items()
        }
        report["cases"][case] = {
            "records": records,
            "median_peak_rss_bytes": medians,
            "candidate_over_owned": medians["candidate"] / medians["owned"],
            "all_calls_raised_peak": all(
                r["call_raised_peak"] for rows in records.values() for r in rows
            ),
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--mode", choices=("profile", "memory"), default="profile")
    parser.add_argument("--memory-worker", nargs=2, metavar=("CASE", "BACKEND"))
    args = parser.parse_args()
    if args.memory_worker:
        print(json.dumps(memory_worker(*args.memory_worker)))
        return
    output = args.output or new_output_path(f"issue-113-{args.mode}", ".json")
    write_json(output, memory_report() if args.mode == "memory" else profile_report())
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
