"""Measure complete parse calls through the resumable M3-A token cursor."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

import sqlparse

import fast_sqlparse as fast
from benchmarks.evidence_capture import new_output_path
from benchmarks.issue77_profile import CASES, ROOT, sha, tree

TIMING_CYCLES = 3
SAMPLES_PER_WORKER = 7
WARMUPS_PER_WORKER = 2
MEMORY_SQL = (
    "SELECT "
    + ", ".join(f"'value_{column}' AS c{column}" for column in range(400))
    + " FROM tab;\n"
) * 600


def rss_kib() -> int:
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1])
    raise RuntimeError("Linux VmHWM is unavailable")


def trees(statements):
    return [tree(statement) for statement in statements]


def run_parse(text: str, mode: str):
    fast._NATIVE_PARSE_ENABLED = mode == "candidate"
    return fast.parse(text)


def parse_worker(case: str, mode: str) -> dict:
    text = CASES[case]
    route = None
    if mode == "candidate":
        _, route = fast._parse_complete_with_route(text, native_tokens=True)
        if route["tokens"]["native"] == 0 or route["tokens"]["owned"] != 0:
            raise SystemExit(f"candidate did not scan natively for {case}: {route}")

    for _ in range(WARMUPS_PER_WORKER):
        result = run_parse(text, mode)
    samples = []
    for _ in range(SAMPLES_PER_WORKER):
        start = time.perf_counter_ns()
        result = run_parse(text, mode)
        samples.append(time.perf_counter_ns() - start)
    return {
        "samples_ns": samples,
        "median_ns": statistics.median(samples),
        "tree_sha256": hashlib.sha256(
            json.dumps(trees(result), ensure_ascii=True).encode()
        ).hexdigest(),
        "route": route,
    }


def memory_worker(mode: str) -> dict:
    before = rss_kib()
    statements, route = fast._parse_complete_with_route(
        MEMORY_SQL, native_tokens=mode == "candidate"
    )
    peak = rss_kib()
    if mode == "candidate" and (
        route["tokens"]["native"] == 0 or route["tokens"]["owned"] != 0
    ):
        raise SystemExit(f"memory candidate did not scan natively: {route}")
    return {
        "input_bytes": len(MEMORY_SQL.encode()),
        "input_sha256": hashlib.sha256(MEMORY_SQL.encode()).hexdigest(),
        "statements": len(statements),
        "before_peak_rss_kib": before,
        "peak_rss_kib": peak,
        "peak_growth_kib": max(0, peak - before),
        "tree_sha256": hashlib.sha256(
            json.dumps(trees(statements), ensure_ascii=True).encode()
        ).hexdigest(),
        "route": route,
    }


def preflight() -> dict:
    routes = {}
    for name, text in CASES.items():
        expected = trees(sqlparse.parse(text))
        owned, owned_route = fast._parse_complete_with_route(
            text, native_tokens=False
        )
        candidate, candidate_route = fast._parse_complete_with_route(
            text, native_tokens=True
        )
        if trees(owned) != expected or trees(candidate) != expected:
            raise SystemExit(f"reference tree mismatch: {name}")
        if candidate_route["tokens"]["native"] == 0:
            raise SystemExit(f"candidate route missing native scanning: {name}")
        if candidate_route["tokens"]["owned"] != 0:
            raise SystemExit(f"unexpected owned continuation in {name}")
        routes[name] = {
            "input_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "input_bytes": len(text.encode()),
            "statements": len(candidate),
            "owned_route": owned_route,
            "candidate_route": candidate_route,
            "reference_equal": True,
        }
    return routes


def invoke_worker(arguments: list[str]) -> dict:
    command = [sys.executable, "-m", "benchmarks.m3_a_token_delivery", *arguments]
    return json.loads(
        subprocess.check_output(
            command, cwd=ROOT, text=True, timeout=900, env=os.environ.copy()
        )
    )


def source_fingerprints() -> dict[str, str]:
    python_files = Path(fast.__file__).resolve().parent.rglob("*.py")
    rust_files = ROOT.joinpath("src").rglob("*.rs")
    paths = sorted([*python_files, *rust_files])
    return {str(path.relative_to(ROOT)): sha(path) for path in paths}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--run-id")
    parser.add_argument("--worker", nargs=2, metavar=("CASE", "MODE"))
    parser.add_argument("--memory-worker", choices=("owned", "candidate"))
    parser.add_argument("--memory-repeats", type=int, default=3)
    args = parser.parse_args()

    if args.worker:
        print(json.dumps(parse_worker(*args.worker)))
        return
    if args.memory_worker:
        print(json.dumps(memory_worker(args.memory_worker)))
        return
    args.output = args.output or new_output_path("m3-a-token-delivery", ".json")
    if args.output.exists() or not args.run_id:
        raise SystemExit("specify --run-id and a fresh --output path")

    routes = preflight()
    report = {
        "command": sys.argv,
        "run_id": args.run_id,
        "python": sys.version,
        "platform": platform.platform(),
        "cpu": next(
            (
                line.strip()
                for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")
            ),
            "unavailable",
        ),
        "reference_version": sqlparse.__version__,
        "revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "working_tree_diff_sha256": hashlib.sha256(
            subprocess.check_output(["git", "diff", "--binary"], cwd=ROOT)
        ).hexdigest(),
        "package": str(Path(fast.__file__).resolve().parent),
        "extension": str(Path(fast._native.__file__).resolve()),
        "extension_sha256": sha(Path(fast._native.__file__)),
        "build_profile": os.environ.get("FAST_SQLPARSE_BUILD_PROFILE", "unknown"),
        "rustc": subprocess.check_output(["rustc", "--version"], text=True).strip(),
        "maturin": subprocess.check_output(
            [str(Path(sys.executable).parent / "maturin"), "--version"], text=True
        ).strip(),
        "source_sha256": source_fingerprints(),
        "harness_sha256": sha(Path(__file__)),
        "workloads": routes,
        "timing_protocol": {
            "cycles": TIMING_CYCLES,
            "workers_per_mode_per_case": TIMING_CYCLES,
            "warmups_per_worker": WARMUPS_PER_WORKER,
            "samples_per_worker": SAMPLES_PER_WORKER,
            "modes": ["owned", "candidate", "owned-control"],
            "complete_operation": (
                "fast_sqlparse.parse(), including dispatch and Python tree construction"
            ),
        },
        "timings": {},
        "memory": {},
    }

    for case in CASES:
        records = []
        for cycle in range(TIMING_CYCLES):
            modes = (
                ("owned", "candidate", "owned-control")
                if cycle % 2 == 0
                else ("owned-control", "candidate", "owned")
            )
            for mode in modes:
                worker_mode = "owned" if mode == "owned-control" else mode
                record = invoke_worker(["--worker", case, worker_mode])
                record.update({"cycle": cycle, "mode": mode})
                records.append(record)
        if len({record["tree_sha256"] for record in records}) != 1:
            raise SystemExit(f"timed tree mismatch: {case}")
        medians = {
            mode: statistics.median(
                record["median_ns"] for record in records if record["mode"] == mode
            )
            for mode in ("owned", "candidate", "owned-control")
        }
        ratios = {
            "candidate_over_owned": medians["candidate"] / medians["owned"],
            "control_over_owned": medians["owned-control"] / medians["owned"],
        }
        report["timings"][case] = {
            "records": records,
            "median_ns": medians,
            "ratios": ratios,
        }
        print(
            f"{case}: candidate/owned {ratios['candidate_over_owned']:.3f}; "
            f"control/owned {ratios['control_over_owned']:.3f}"
        )

    memory_records = {mode: [] for mode in ("owned", "candidate")}
    for mode, records in memory_records.items():
        for repetition in range(args.memory_repeats):
            record = invoke_worker(["--memory-worker", mode])
            record["repetition"] = repetition
            records.append(record)
    if len(
        {
            record["tree_sha256"]
            for records in memory_records.values()
            for record in records
        }
    ) != 1:
        raise SystemExit("large-input memory tree mismatch")
    report["memory"] = {
        "input_bytes": len(MEMORY_SQL.encode()),
        "input_sha256": hashlib.sha256(MEMORY_SQL.encode()).hexdigest(),
        "repeats_per_mode": args.memory_repeats,
        "records": memory_records,
        "median_peak_rss_kib": {
            mode: statistics.median(record["peak_rss_kib"] for record in records)
            for mode, records in memory_records.items()
        },
        "median_peak_growth_kib": {
            mode: statistics.median(record["peak_growth_kib"] for record in records)
            for mode, records in memory_records.items()
        },
    }
    report["memory"]["candidate_over_owned_peak_rss"] = (
        report["memory"]["median_peak_rss_kib"]["candidate"]
        / report["memory"]["median_peak_rss_kib"]["owned"]
    )

    with args.output.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, ensure_ascii=True)
        output.write("\n")
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
