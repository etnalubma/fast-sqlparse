"""Profile and measure the frozen Milestone 3-C grouping candidate."""

from __future__ import annotations

import argparse
import cProfile
import gc
import hashlib
import json
import math
import os
import platform
import pstats
import resource
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

from benchmarks import m3_b_formatting
from benchmarks.evidence_capture import new_output_path
from benchmarks.tree_comparison import check_parent_links, tree_shape

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = Path(__file__).with_name(
    "m3-c-grouping-workloads-20261117.json"
)
SHARED_MANIFEST_PATH = Path(__file__).with_name(
    "m3-b-formatting-workloads-20261114.json"
)
SAMPLES = 7
MEMORY_REPEATS = 5
CANDIDATE_INTERFACE = "identifier-list"
GROUPING_PASSES = (
    "group_comments",
    "group_brackets",
    "group_parenthesis",
    "group_case",
    "group_if",
    "group_for",
    "group_begin",
    "group_over",
    "group_functions",
    "group_where",
    "group_period",
    "group_arrays",
    "group_identifier",
    "group_order",
    "group_typecasts",
    "group_tzcasts",
    "group_typed_literal",
    "group_operator",
    "group_comparison",
    "group_as",
    "group_aliased",
    "group_assignment",
    "align_comments",
    "group_identifier_list",
    "group_values",
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_inputs(
    requested_ids: set[str] | None = None,
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    manifest_raw = MANIFEST_PATH.read_bytes()
    manifest = json.loads(manifest_raw)
    if manifest.get("status") != "frozen before candidate performance evaluation":
        raise RuntimeError("M3-C workload manifest is not frozen")
    shared_manifest, _shared_raw = m3_b_formatting.read_manifest()
    shared_path = ROOT / manifest["shared_workload_manifest"]
    if shared_path != SHARED_MANIFEST_PATH:
        raise RuntimeError("shared M3-B workload manifest path changed")
    selected_ids = set(requested_ids or ())
    if requested_ids is None:
        selected_ids.update(manifest["profile_cases"])
        selected_ids.update(manifest["timing_cases"])
        selected_ids.update(manifest["memory_cases"])
    known_ids = {case["id"] for case in shared_manifest["cases"]}
    missing = selected_ids - known_ids
    if missing:
        raise RuntimeError(f"unknown frozen workload IDs: {sorted(missing)}")
    selected_manifest = dict(shared_manifest)
    selected_manifest["cases"] = [
        case for case in shared_manifest["cases"] if case["id"] in selected_ids
    ]
    all_cases = m3_b_formatting.build_cases(selected_manifest)
    return manifest, {case_id: all_cases[case_id] for case_id in sorted(selected_ids)}


def set_backend(fast_sqlparse: Any, backend: str) -> None:
    from fast_sqlparse.engine import grouping

    # M3-A may enable native token delivery by default after integration. Keep
    # C's candidate and owned controls on the same Python token/statement path.
    fast_sqlparse._NATIVE_PARSE_ENABLED = CANDIDATE_INTERFACE != "identifier-list"
    grouping._NATIVE_GROUP_IDENTIFIER_LIST_CANDIDATE_ENABLED = (
        backend == "candidate" and CANDIDATE_INTERFACE == "identifier-list"
    )
    grouping._NATIVE_GROUP_PLAN_ENABLED = (
        backend == "candidate" and CANDIDATE_INTERFACE == "pass-plan"
    )
    grouping._NATIVE_GROUP_CLUSTER_ENABLED = (
        backend == "candidate" and CANDIDATE_INTERFACE == "kernel"
    )


def candidate_route_probe(
    fast_sqlparse: Any, sql: str, backend: str
) -> tuple[tuple[Any, ...], dict[str, int]]:
    """Parse once and count actual native-candidate returns outside timing."""
    set_backend(fast_sqlparse, backend)
    counts = {"attempted": 0, "native": 0, "owned_fallback": 0}
    native = getattr(fast_sqlparse, "_native", None)
    binding = {"pass-plan": "grouping_plan", "kernel": "group_cluster_candidate"}.get(
        CANDIDATE_INTERFACE, "group_identifier_list_candidate"
    )
    original = getattr(native, binding, None)
    if backend == "candidate" and original is not None:
        def counted(*args: Any) -> Any:
            routed = original(*args)
            counts["attempted"] += 1
            native_used = routed is not None if binding == "grouping_plan" else routed
            counts["native" if native_used else "owned_fallback"] += 1
            return routed

        setattr(native, binding, counted)
    try:
        result = tuple(fast_sqlparse.parse(sql))
    finally:
        if original is not None and native is not None:
            setattr(native, binding, original)
    return tuple(tree_shape(item) for item in result), counts


def source_fingerprints(fast_sqlparse: Any) -> dict[str, Any]:
    package_root = Path(fast_sqlparse.__file__).resolve().parent
    extension = getattr(fast_sqlparse, "_native", None)
    extension_path = Path(extension.__file__).resolve() if extension else None
    python_sources = {
        str(path.relative_to(package_root)): digest(path.read_bytes())
        for path in sorted(package_root.rglob("*.py"))
    }
    rust_sources = {
        str(path.relative_to(ROOT)): digest(path.read_bytes())
        for path in sorted((ROOT / "src").rglob("*.rs"))
    }
    build_inputs = {
        name: digest((ROOT / name).read_bytes())
        for name in (
            "Cargo.toml",
            "Cargo.lock",
            "pyproject.toml",
            "rust-toolchain.toml",
        )
    }
    return {
        "candidate_interface": CANDIDATE_INTERFACE,
        "package": str(package_root),
        "extension": str(extension_path) if extension_path else None,
        "extension_sha256": (
            digest(extension_path.read_bytes()) if extension_path else None
        ),
        "python_source_sha256": python_sources,
        "rust_source_sha256": rust_sources,
        "build_input_sha256": build_inputs,
        "harness_sha256": digest(Path(__file__).read_bytes()),
        "workload_manifest_sha256": digest(MANIFEST_PATH.read_bytes()),
        "shared_workload_manifest_sha256": digest(SHARED_MANIFEST_PATH.read_bytes()),
        "source_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "build_profile": os.environ.get("FAST_SQLPARSE_BUILD_PROFILE", "unknown"),
        "rustc": subprocess.check_output(["rustc", "--version"], text=True).strip(),
        "maturin": subprocess.check_output(
            [str(ROOT / ".venv/bin/maturin"), "--version"], text=True
        ).strip(),
    }


def environment() -> dict[str, Any]:
    return {
        "python": sys.version,
        "executable": sys.executable,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_affinity": sorted(os.sched_getaffinity(0))
        if hasattr(os, "sched_getaffinity")
        else None,
        "load_average": os.getloadavg() if hasattr(os, "getloadavg") else None,
    }


def verify_case(
    fast_sqlparse: Any, sqlparse: Any, case: dict[str, Any], backend: str
) -> dict[str, Any]:
    actual_shape, routes = candidate_route_probe(fast_sqlparse, case["sql"], backend)
    expected = tuple(tree_shape(item) for item in sqlparse.parse(case["sql"]))
    if actual_shape != expected:
        raise AssertionError(f"recursive tree mismatch for {case['spec']['id']}")
    parsed = fast_sqlparse.parse(case["sql"])
    for statement in parsed:
        check_parent_links(statement)
    if backend == "candidate" and CANDIDATE_INTERFACE != "pass-plan" and (
        routes["native"] != len(parsed) or routes["owned_fallback"] != 0
    ):
        raise AssertionError(
            f"candidate route mismatch for {case['spec']['id']}: {routes}"
        )
    return {
        "case": case["spec"]["id"],
        "family": case["spec"]["family"],
        "input_bytes": case["input_bytes"],
        "input_sha256": case["input_sha256"],
        "statements": len(parsed),
        "tree_equal_to_reference": True,
        "parent_links_valid": True,
        "candidate_routes": routes,
    }


def profile_passes(
    fast_sqlparse: Any, sql: str, *, native_tokens: bool = False
) -> dict[str, Any]:
    from fast_sqlparse.engine import grouping

    set_backend(fast_sqlparse, "owned")
    fast_sqlparse._NATIVE_PARSE_ENABLED = native_tokens
    totals: dict[str, int] = defaultdict(int)
    calls: dict[str, int] = defaultdict(int)
    originals = {name: getattr(grouping, name) for name in GROUPING_PASSES}
    for name, original in originals.items():
        def measured(tlist: Any, _name: str = name, _original: Any = original) -> Any:
            started = time.perf_counter_ns()
            try:
                return _original(tlist)
            finally:
                totals[_name] += time.perf_counter_ns() - started
                calls[_name] += 1

        setattr(grouping, name, measured)
    try:
        fast_sqlparse.parse(sql)
    finally:
        for name, original in originals.items():
            setattr(grouping, name, original)
    return {
        "inclusive_wall_ns_by_pass": dict(totals),
        "calls_by_pass": dict(calls),
    }


def cprofile_parse(
    fast_sqlparse: Any, sql: str, *, native_tokens: bool = False
) -> dict[str, Any]:
    set_backend(fast_sqlparse, "owned")
    fast_sqlparse._NATIVE_PARSE_ENABLED = native_tokens
    profiler = cProfile.Profile()
    profiler.runcall(fast_sqlparse.parse, sql)
    stats = pstats.Stats(profiler)
    entries = sorted(
        (
            {
                "file": filename,
                "line": line,
                "function": function,
                "primitive_calls": primitive_calls,
                "calls": calls,
                "exclusive_seconds": exclusive,
                "cumulative_seconds": cumulative,
            }
            for (filename, line, function), (
                primitive_calls,
                calls,
                exclusive,
                cumulative,
                _callers,
            ) in stats.stats.items()
        ),
        key=lambda entry: entry["exclusive_seconds"],
        reverse=True,
    )
    return {"total_seconds": stats.total_tt, "top_exclusive": entries[:40]}


def profile_report(
    fast_sqlparse: Any,
    sqlparse: Any,
    manifest: dict[str, Any],
    cases: dict[str, dict[str, Any]],
    *, native_tokens: bool = False,
) -> dict[str, Any]:
    selected = {}
    for case_id in manifest["profile_cases"]:
        case = cases[case_id]
        verification = verify_case(fast_sqlparse, sqlparse, case, "owned")
        actual, route = fast_sqlparse._parse_complete_with_route(
            case["sql"], native_tokens=native_tokens
        )
        assert tuple(tree_shape(item) for item in actual) == tuple(
            tree_shape(item) for item in sqlparse.parse(case["sql"])
        )
        if native_tokens:
            assert route["tokens"]["native"] > 0 and route["tokens"]["owned"] == 0
        selected[case_id] = {
            "verification": verification,
            "token_route": route,
            "passes": profile_passes(
                fast_sqlparse, case["sql"], native_tokens=native_tokens
            ),
            "cprofile": cprofile_parse(
                fast_sqlparse, case["sql"], native_tokens=native_tokens
            ),
        }
    return {
        "schema": 1,
        "mode": "hybrid-profile" if native_tokens else "owned-profile",
        "command": sys.argv,
        "reference": sqlparse.__version__,
        "route": (
            "native token cursor; Python statement splitter and all 25 grouping passes"
            if native_tokens else
            "owned Python lexer, statement splitter, and all 25 Python grouping passes"
        ),
        "environment": environment(),
        "provenance": source_fingerprints(fast_sqlparse),
        "cases": selected,
    }


def timing_report(
    fast_sqlparse: Any,
    sqlparse: Any,
    manifest: dict[str, Any],
    cases: dict[str, dict[str, Any]],
    backend: str,
    run_id: str,
) -> dict[str, Any]:
    selected = {}
    for case_id in manifest["timing_cases"]:
        case = cases[case_id]
        verification = verify_case(fast_sqlparse, sqlparse, case, backend)
        set_backend(fast_sqlparse, backend)
        samples = []
        for _ in range(SAMPLES):
            gc.collect()
            started = time.perf_counter_ns()
            result = fast_sqlparse.parse(case["sql"])
            samples.append(time.perf_counter_ns() - started)
            del result
        selected[case_id] = {
            "family": case["spec"]["family"],
            "input_bytes": case["input_bytes"],
            "input_sha256": case["input_sha256"],
            "reference_tree_equal": verification["tree_equal_to_reference"],
            "route_preflight": verification["candidate_routes"],
            "samples_ns": samples,
            "median_ns": statistics.median(samples),
        }
    route = (
        "owned Python lexer and statement splitter; native group_identifier_list; "
        "remaining 24 grouping passes in Python; Python-owned result trees"
        if backend == "candidate"
        else (
            "owned Python lexer, statement splitter, all grouping passes, "
            "and Python-owned result trees"
        )
    )
    if CANDIDATE_INTERFACE != "identifier-list":
        candidate_stage = (
            "native 14-pass expression/identifier cluster; other grouping passes Python"
            if CANDIDATE_INTERFACE == "kernel" else
            "native absent-trigger planning for eligible flat statements"
        )
        route = ("native token cursor; Python segmentation and tree mutation; "
                 + (candidate_stage
                    if backend == "candidate" else "all 25 owned grouping passes"))
    return {
        "schema": 1,
        "mode": "timing",
        "backend": backend,
        "run_id": run_id,
        "command": sys.argv,
        "samples_per_case": SAMPLES,
        "reference": sqlparse.__version__,
        "route": route,
        "environment": environment(),
        "provenance": source_fingerprints(fast_sqlparse),
        "cases": selected,
    }


def current_peak_rss_bytes() -> int:
    if sys.platform != "linux":
        raise RuntimeError("the frozen M3-C memory protocol currently requires Linux")
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024


def memory_child(
    fast_sqlparse: Any,
    cases: dict[str, dict[str, Any]],
    backend: str,
    case_id: str,
) -> dict[str, Any]:
    set_backend(fast_sqlparse, backend)
    case = cases[case_id]
    warm = fast_sqlparse.parse("SELECT a, b FROM t;")
    del warm
    gc.collect()
    baseline = current_peak_rss_bytes()
    result = fast_sqlparse.parse(case["sql"])
    peak = current_peak_rss_bytes()
    return {
        "backend": backend,
        "case": case_id,
        "input_bytes": case["input_bytes"],
        "baseline_peak_rss_bytes": baseline,
        "peak_rss_bytes": peak,
        "call_raised_peak": peak > baseline,
        "retained_statements": len(result),
    }


def memory_report(
    fast_sqlparse: Any,
    sqlparse: Any,
    manifest: dict[str, Any],
    cases: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    measurements = {}
    for case_id in manifest["memory_cases"]:
        case_results = {}
        for backend in ("owned", "candidate"):
            samples = []
            for _ in range(MEMORY_REPEATS):
                command = [
                    sys.executable,
                    "-c",
                    "from benchmarks.m3_c_grouping import main; main()",
                    "--mode",
                    "memory-child",
                    "--backend",
                    backend,
                    "--case",
                    case_id,
                    "--candidate-interface",
                    CANDIDATE_INTERFACE,
                ]
                completed = subprocess.run(
                    command,
                    check=True,
                    capture_output=True,
                    cwd=ROOT,
                    text=True,
                )
                samples.append(json.loads(completed.stdout))
            case_results[backend] = {
                "samples": samples,
                "median_peak_rss_bytes": statistics.median(
                    sample["peak_rss_bytes"] for sample in samples
                ),
                "all_calls_raised_peak": all(
                    sample["call_raised_peak"] for sample in samples
                ),
            }
        owned_peak = case_results["owned"]["median_peak_rss_bytes"]
        candidate_peak = case_results["candidate"]["median_peak_rss_bytes"]
        case_results["candidate_over_owned_ratio"] = candidate_peak / owned_peak
        measurements[case_id] = case_results

    # Run memory workers before compatibility preflight. Linux inherits a
    # parent's high-water mark across fork/exec, so parsing the large cases in
    # this process first would contaminate every child's isolated peak.
    for case_id in manifest["memory_cases"]:
        measurements[case_id]["verification"] = {
            backend: verify_case(fast_sqlparse, sqlparse, cases[case_id], backend)
            for backend in ("owned", "candidate")
        }
    return {
        "schema": 1,
        "mode": "memory",
        "command": sys.argv,
        "memory_child_command": [
            sys.executable,
            "-c",
            "from benchmarks.m3_c_grouping import main; main()",
            "--mode",
            "memory-child",
            "--backend",
            "<owned|candidate>",
            "--case",
            "<frozen-case-id>",
        ],
        "reference": sqlparse.__version__,
        "repeats_per_backend_case": MEMORY_REPEATS,
        "protocol": manifest["summary_method"]["memory_protocol"],
        "environment": environment(),
        "provenance": source_fingerprints(fast_sqlparse),
        "cases": measurements,
    }


def family_ratio(
    family_cases: list[str], owned: dict[str, Any], candidate: dict[str, Any]
) -> float:
    ratios = [
        candidate["cases"][case_id]["median_ns"] / owned["cases"][case_id]["median_ns"]
        for case_id in family_cases
    ]
    return math.exp(sum(math.log(ratio) for ratio in ratios) / len(ratios))


def compare_reports(
    manifest: dict[str, Any],
    owned_runs: list[dict[str, Any]],
    candidate_runs: list[dict[str, Any]],
    memory: dict[str, Any],
) -> dict[str, Any]:
    for owned, candidate in zip(owned_runs, candidate_runs, strict=True):
        if owned["provenance"] != candidate["provenance"]:
            raise RuntimeError("owned/candidate timing provenance differs")
        interface = owned["provenance"].get("candidate_interface", "identifier-list")
        if interface != CANDIDATE_INTERFACE:
            raise RuntimeError("timing candidate interface differs from decision")
    if len({run["run_id"] for run in owned_runs + candidate_runs}) != 4:
        raise RuntimeError("timing run IDs must be unique across two separate pairs")
    family_results = {}
    all_case_ratios = []
    for family, case_ids in manifest["success_families"].items():
        family_results[family] = {
            f"run_{index + 1}_ratio": family_ratio(case_ids, owned, candidate)
            for index, (owned, candidate) in enumerate(
                zip(owned_runs, candidate_runs, strict=True)
            )
        }
        all_case_ratios.extend(
            candidate["cases"][case_id]["median_ns"]
            / owned["cases"][case_id]["median_ns"]
            for owned, candidate in zip(owned_runs, candidate_runs, strict=True)
            for case_id in case_ids
        )
    regression_results = {}
    for family in manifest["regression_families"]:
        family_cases = [
            case_id
            for case_id in manifest["timing_cases"]
            if next(
                item["family"]
                for item in manifest_case_specs(manifest)
                if item["id"] == case_id
            )
            == family
        ]
        # The manifest family tags come from the shared source workload.
        if not family_cases:
            continue
        regression_results[family] = {
            f"run_{index + 1}_ratio": family_ratio(family_cases, owned, candidate)
            for index, (owned, candidate) in enumerate(
                zip(owned_runs, candidate_runs, strict=True)
            )
        }
        all_case_ratios.extend(
            candidate["cases"][case_id]["median_ns"]
            / owned["cases"][case_id]["median_ns"]
            for owned, candidate in zip(owned_runs, candidate_runs, strict=True)
            for case_id in family_cases
        )
    performance_pass = (
        all(
            result[f"run_{index}_ratio"] <= 0.80
            for result in family_results.values()
            for index in (1, 2)
        )
        and all(
            result[f"run_{index}_ratio"] <= 1.10
            for result in regression_results.values()
            for index in (1, 2)
        )
        and all(ratio <= 1.10 for ratio in all_case_ratios)
    )
    memory_pass = all(
        data["candidate_over_owned_ratio"] <= 1.20
        and data["owned"]["all_calls_raised_peak"]
        and data["candidate"]["all_calls_raised_peak"]
        for data in memory["cases"].values()
    )
    compatibility_pass = all(
        run["cases"][case_id]["reference_tree_equal"]
        for run in candidate_runs
        for case_id in manifest["timing_cases"]
    )
    return {
        "schema": 1,
        "mode": "decision",
        "command": sys.argv,
        "compatibility_pass": compatibility_pass,
        "performance_pass": performance_pass,
        "memory_pass": memory_pass,
        "success_family_ratios": family_results,
        "regression_family_ratios": regression_results,
        "memory_case_ratios": {
            case_id: data["candidate_over_owned_ratio"]
            for case_id, data in memory["cases"].items()
        },
        "outcome": (
            "go"
            if compatibility_pass and performance_pass and memory_pass
            else "inconclusive"
            if not memory_pass
            else "no-go"
        ),
        "limitations": ([
            ("The expression/identifier cluster is native; other passes stay Python."
             if CANDIDATE_INTERFACE == "kernel" else
             "Only absent-trigger planning is native; tree mutation stays Python."),
            "Both controls use A's native cursor and Python statement segmentation.",
            "This local candidate is parked and has no installed-artifact acceptance.",
        ] if CANDIDATE_INTERFACE != "identifier-list" else [
            "The candidate covers one pass only; "
            "other 24 grouping passes remain Python.",
            (
                "Native scanning and statement segmentation remain Python-owned "
                "during parse()."
            ),
            (
                "The result is local Linux/CPython evidence and does not establish "
                "installed-artifact acceptance."
            ),
        ]),
    }


def manifest_case_specs(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    shared_manifest, _ = m3_b_formatting.read_manifest()
    return [
        item
        for item in shared_manifest["cases"]
        if item["id"] in manifest["timing_cases"]
    ]


def write_new(path: Path, report: dict[str, Any]) -> None:
    with path.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, ensure_ascii=True)
        output.write("\n")
    print(f"wrote {path}")


def main() -> None:
    global CANDIDATE_INTERFACE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode",
        choices=("profile", "check", "timing", "memory", "memory-child", "decision"),
        required=True,
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument("--backend", choices=("owned", "candidate"))
    parser.add_argument("--run-id")
    parser.add_argument("--case")
    parser.add_argument("--owned-run-one", type=Path)
    parser.add_argument("--candidate-run-one", type=Path)
    parser.add_argument("--owned-run-two", type=Path)
    parser.add_argument("--candidate-run-two", type=Path)
    parser.add_argument("--memory-report", type=Path)
    parser.add_argument("--profile-native-tokens", action="store_true")
    parser.add_argument(
        "--candidate-interface", choices=("identifier-list", "pass-plan", "kernel"),
        default="identifier-list"
    )
    args = parser.parse_args()
    CANDIDATE_INTERFACE = args.candidate_interface
    if args.profile_native_tokens and args.mode != "profile":
        parser.error("--profile-native-tokens is only valid in profile mode")
    if args.mode == "memory-child" and (args.backend is None or args.case is None):
        parser.error("memory-child requires --backend and --case")
    requested_ids = {args.case} if args.mode == "memory-child" else None
    manifest, cases = load_inputs(requested_ids)

    import sqlparse

    import fast_sqlparse

    if args.mode == "memory-child":
        print(json.dumps(memory_child(fast_sqlparse, cases, args.backend, args.case)))
        return
    args.output = args.output or new_output_path(f"m3-c-{args.mode}", ".json")

    if args.mode == "profile":
        report = profile_report(fast_sqlparse, sqlparse, manifest, cases,
                                native_tokens=args.profile_native_tokens)
    elif args.mode == "check":
        backend = args.backend or "candidate"
        case_ids = manifest["timing_cases"]
        report = {
            "schema": 1,
            "mode": "check",
            "backend": backend,
            "command": sys.argv,
            "reference": sqlparse.__version__,
            "provenance": source_fingerprints(fast_sqlparse),
            "cases": [
                verify_case(fast_sqlparse, sqlparse, cases[case_id], backend)
                for case_id in case_ids
            ],
        }
    elif args.mode == "timing":
        if args.backend is None or not args.run_id:
            parser.error("timing requires --backend and --run-id")
        report = timing_report(
            fast_sqlparse, sqlparse, manifest, cases, args.backend, args.run_id
        )
    elif args.mode == "memory":
        report = memory_report(fast_sqlparse, sqlparse, manifest, cases)
    else:
        required = (
            args.owned_run_one,
            args.candidate_run_one,
            args.owned_run_two,
            args.candidate_run_two,
            args.memory_report,
        )
        if any(path is None for path in required):
            parser.error("decision requires both timing pairs and --memory-report")
        loaded = [json.loads(path.read_text()) for path in required]
        report = compare_reports(
            manifest,
            [loaded[0], loaded[2]],
            [loaded[1], loaded[3]],
            loaded[4],
        )
    write_new(args.output, report)


if __name__ == "__main__":
    main()
