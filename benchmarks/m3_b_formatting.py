"""Profile and measure the frozen Milestone 3-B formatting workload set."""

from __future__ import annotations

import argparse
import cProfile
import hashlib
import importlib
import json
import math
import os
import platform
import pstats
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from benchmarks.evidence_capture import new_output_path, verify_installed_wheel

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = Path(__file__).with_name("m3-b-formatting-workloads-20261114.json")
CORPUS_ROOT = ROOT / "benchmarks/reference-0.6.1/upstream"
PROFILE_CASES = (
    "short_query",
    "nested_40",
    "real_function_psql",
    "real_unicode_and_comments",
    "real_mysql_handler_8",
    "multi_synthetic_100",
    "real_huge_select",
    "wide_synthetic_900",
)
MEMORY_CASES = (
    "multi_memory_1200_long_names",
    "wide_memory_600_long_names",
)
SAMPLES = 7


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_manifest() -> tuple[dict[str, Any], bytes]:
    raw = MANIFEST_PATH.read_bytes()
    manifest = json.loads(raw)
    if manifest.get("status") != "frozen before candidate performance evaluation":
        raise RuntimeError("workload manifest is not frozen")
    return manifest, raw


def make_input(case: dict[str, Any], manifest: dict[str, Any]) -> str:
    kind = case["kind"]
    if kind == "synthetic":
        case_id = case["id"]
        if case_id == "short_query":
            return "select id from items where id=1;"
        if case_id.startswith("nested_"):
            depth = int(case_id.removeprefix("nested_"))
            return (
                "SELECT " + "(" * depth + "id" + ")" * depth + " FROM items WHERE id=1;"
            )
        if case_id.startswith("multi_synthetic_"):
            count = case["statements"]
            return "\n".join(
                f"SELECT id, value FROM items WHERE id={index};"
                for index in range(count)
            )
        if case_id.startswith("multi_memory_"):
            count = case["statements"]
            name = "id_" + "x" * case["identifier_chars"]
            return "\n".join(
                f"SELECT {name} FROM items WHERE id={index};" for index in range(count)
            )
        if case_id.startswith("wide_synthetic_"):
            count = case["columns"]
            columns = ", ".join(
                f"t.c{index}+{index} AS value_{index}" for index in range(count)
            )
            return f"SELECT {columns} FROM orders t WHERE t.id=1;"
        if case_id.startswith("wide_memory_"):
            count = case["columns"]
            suffix = "x" * case["identifier_chars"]
            columns = ", ".join(
                f"t.c{index}_{suffix}+{index} AS value_{index}"
                for index in range(count)
            )
            return f"SELECT {columns} FROM orders t WHERE t.id=1;"
        raise ValueError(f"unknown synthetic case: {case_id}")

    sources = case.get("sources")
    if sources is None:
        sources = [case]
    values = []
    for source in sources:
        path = CORPUS_ROOT / source["source_path"]
        raw = path.read_bytes()
        if len(raw) != source["source_bytes"] or digest(raw) != source["source_sha256"]:
            raise RuntimeError(f"provenance mismatch for {path}")
        values.append(raw.decode("utf-8"))
    sql = case["join_with"].join(values) if len(values) > 1 else values[0]
    return sql * case.get("repeat", 1)


def build_cases(manifest: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result = {}
    for spec in manifest["cases"]:
        sql = make_input(spec, manifest)
        encoded = sql.encode("utf-8")
        result[spec["id"]] = {
            "spec": spec,
            "sql": sql,
            "input_bytes": len(encoded),
            "input_sha256": digest(encoded),
        }
    return result


def observed(call: Any, sql: str, options: dict[str, Any]) -> dict[str, Any]:
    try:
        output = call(sql, **options)
    except Exception as error:  # retain the exact public exception contract
        return {"exception": type(error).__name__, "message": str(error)}
    if not isinstance(output, str):
        return {
            "exception": "TypeError",
            "message": f"format returned {type(output)!r}",
        }
    encoded = output.encode("utf-8")
    return {"output_bytes": len(encoded), "output_sha256": digest(encoded)}


def route_details(
    fast_sqlparse: Any, sql: str, options: dict[str, Any]
) -> dict[str, Any]:
    route = getattr(fast_sqlparse, "_format_route", None)
    if route is None:
        raise RuntimeError("_format_route is required for M3-B route evidence")
    details = route(sql, None, **options)
    if not isinstance(details, dict) or "operation" not in details:
        raise RuntimeError("_format_route returned an invalid route record")
    return details


def source_fingerprints(
    fast_sqlparse: Any,
    sqlparse: Any,
    audited_wheel: dict[str, Any] | None = None,
) -> dict[str, Any]:
    package_paths = {
        "fast_sqlparse": Path(fast_sqlparse.__file__).resolve(),
        "sqlparse": Path(sqlparse.__file__).resolve(),
    }
    files = {}
    for label, package_file in package_paths.items():
        root = package_file.parent
        files[label] = {
            str(path.relative_to(root)): digest(path.read_bytes())
            for path in sorted(root.rglob("*.py"))
        }
    extension = getattr(fast_sqlparse, "_native", None)
    extension_path = Path(extension.__file__).resolve() if extension else None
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
    result = {
        "fast_sqlparse_package": str(package_paths["fast_sqlparse"]),
        "sqlparse_package": str(package_paths["sqlparse"]),
        "python_source_sha256": files,
        "native_extension": str(extension_path) if extension_path else None,
        "native_extension_sha256": digest(extension_path.read_bytes())
        if extension_path
        else None,
        "rust_source_sha256": rust_sources,
        "build_input_sha256": build_inputs,
        "harness_sha256": digest(Path(__file__).read_bytes()),
        "manifest_sha256": digest(MANIFEST_PATH.read_bytes()),
        "source_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "build_profile": os.environ.get("FAST_SQLPARSE_BUILD_PROFILE", "unknown"),
        "rustc": subprocess.check_output(["rustc", "--version"], text=True).strip(),
        "maturin": subprocess.check_output(
            [str(ROOT / ".venv/bin/maturin"), "--version"], text=True
        ).strip(),
    }
    if audited_wheel is not None:
        result["audited_wheel"] = audited_wheel
    return result


def environment() -> dict[str, Any]:
    data = {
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
    return data


def compare_set(
    fast_sqlparse: Any,
    sqlparse: Any,
    cases: dict[str, dict[str, Any]],
    manifest: dict[str, Any],
) -> list[dict[str, Any]]:
    comparisons = []
    for bundle_name, bundle in manifest["bundles"].items():
        options = bundle["options"]
        for case_id in bundle["cases"]:
            case = cases[case_id]
            public_result = observed(fast_sqlparse.format, case["sql"], options)
            reference = observed(sqlparse.format, case["sql"], options)
            route = route_details(fast_sqlparse, case["sql"], options)
            comparisons.append(
                {
                    "bundle": bundle_name,
                    "case": case_id,
                    "input_bytes": case["input_bytes"],
                    "input_sha256": case["input_sha256"],
                    "options": options,
                    "fast_sqlparse_public_call": public_result,
                    "reference_public_call": reference,
                    "equal": public_result == reference,
                    "route": route,
                }
            )
    return comparisons


def category(filename: str) -> str:
    path = filename.replace("\\", "/")
    if path.endswith("/lexer.py"):
        return "scanning"
    if path.endswith("/engine/grouping.py"):
        return "grouping"
    if path.endswith("/engine/statement_splitter.py"):
        return "statement_segmentation"
    if path.endswith("/sql.py") or path.endswith("/tokens.py"):
        return "object_work"
    if "/filters/" in path:
        return "filters"
    if path.endswith("/formatter.py") or path.endswith("/filter_stack.py"):
        return "dispatch_and_stack"
    return "other"


def profile_cases(
    fast_sqlparse: Any,
    sqlparse: Any,
    cases: dict[str, dict[str, Any]],
    manifest: dict[str, Any],
) -> list[dict[str, Any]]:
    options = manifest["primary_options"]
    profiles = []
    for case_id in PROFILE_CASES:
        profiler = cProfile.Profile()
        profiler.runcall(fast_sqlparse.format, cases[case_id]["sql"], **options)
        stats = pstats.Stats(profiler)
        totals: dict[str, dict[str, float]] = {}
        functions = []
        for (filename, line, name), (
            primitive_calls,
            calls,
            self_time,
            cumulative,
            _callers,
        ) in stats.stats.items():
            category_name = category(filename)
            totals.setdefault(category_name, {"exclusive_seconds": 0.0, "calls": 0.0})
            totals[category_name]["exclusive_seconds"] += self_time
            totals[category_name]["calls"] += calls
            functions.append(
                {
                    "file": filename,
                    "line": line,
                    "function": name,
                    "primitive_calls": primitive_calls,
                    "calls": calls,
                    "exclusive_seconds": self_time,
                    "cumulative_seconds": cumulative,
                    "category": category_name,
                }
            )
        functions.sort(key=lambda entry: entry["cumulative_seconds"], reverse=True)
        case = cases[case_id]
        reference = observed(sqlparse.format, case["sql"], options)
        owned = observed(fast_sqlparse.format, case["sql"], options)
        profiles.append(
            {
                "case": case_id,
                "input_bytes": case["input_bytes"],
                "input_sha256": case["input_sha256"],
                "options": options,
                "owned_matches_reference": owned == reference,
                "route": route_details(fast_sqlparse, case["sql"], options),
                "exclusive_category_totals": totals,
                "top_functions_by_cumulative_time": functions[:25],
                "note": (
                    "cProfile perturbs runtime; Python frames are measured, while C "
                    "builtin/regex costs may be charged to callers or other."
                ),
            }
        )
    return profiles


def timing_cases(
    fast_sqlparse: Any,
    sqlparse: Any,
    cases: dict[str, dict[str, Any]],
    manifest: dict[str, Any],
    backend: str,
) -> list[dict[str, Any]]:
    fast_sqlparse._NATIVE_FORMAT_ENABLED = backend == "candidate"
    bundle = manifest["bundles"]["primary_reindent_upper"]
    options = bundle["options"]
    measurements = []
    for case_id in bundle["cases"]:
        case = cases[case_id]
        expected = observed(sqlparse.format, case["sql"], options)
        preflight = observed(fast_sqlparse.format, case["sql"], options)
        route = route_details(fast_sqlparse, case["sql"], options)
        if preflight != expected:
            raise RuntimeError(
                f"compatibility preflight failed: {case_id}: "
                f"{preflight!r} != {expected!r}"
            )
        if backend == "owned" and route.get("backend") != "owned":
            raise RuntimeError(
                f"owned baseline requested but actual route is {route!r}"
            )
        if backend == "candidate" and route.get("backend") not in {
            "native",
            "owned",
            "hybrid",
        }:
            raise RuntimeError(f"candidate route was not identified: {route!r}")
        samples = []
        output_hash = None
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            output = fast_sqlparse.format(case["sql"], **options)
            elapsed = (time.perf_counter_ns() - start) / 1_000_000_000
            encoded_output = output.encode("utf-8")
            observed_output = {
                "output_bytes": len(encoded_output),
                "output_sha256": digest(encoded_output),
            }
            if observed_output != expected:
                raise RuntimeError(f"timed output mismatch: {case_id}")
            output_hash = observed_output.get("output_sha256")
            samples.append(elapsed)
        measurements.append(
            {
                "case": case_id,
                "family": case["spec"]["family"],
                "input_bytes": case["input_bytes"],
                "input_sha256": case["input_sha256"],
                "options": options,
                "route": route,
                "output_sha256": output_hash,
                "samples_seconds": samples,
                "median_seconds": statistics.median(samples),
                "minimum_seconds": min(samples),
                "maximum_seconds": max(samples),
            }
        )
    return measurements


def rss_kib() -> int:
    if not sys.platform.startswith("linux"):
        raise RuntimeError(
            "the frozen isolated RSS protocol currently requires Linux VmHWM"
        )
    for line in Path("/proc/self/status").read_text(encoding="ascii").splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1])
    raise RuntimeError("/proc/self/status has no VmHWM")


def memory_worker(
    fast_sqlparse: Any,
    manifest: dict[str, Any],
    case_id: str,
    backend: str,
    expected_output_sha256: str,
    wheel: Path | None = None,
    wheel_sha256: str | None = None,
) -> dict[str, Any]:
    artifact = (
        verify_installed_wheel(wheel, wheel_sha256) if wheel is not None else None
    )
    fast_sqlparse._NATIVE_FORMAT_ENABLED = backend == "candidate"
    case_spec = next(case for case in manifest["cases"] if case["id"] == case_id)
    options = manifest["primary_options"]
    fast_sqlparse.format("select 1", keyword_case="upper")
    warmed_peak = rss_kib()
    sql = make_input(case_spec, manifest)
    input_peak = rss_kib()
    output = fast_sqlparse.format(sql, **options)
    actual = observed(lambda _sql, **_options: output, sql, {})
    if actual.get("output_sha256") != expected_output_sha256:
        raise RuntimeError(f"memory-case output mismatch: {case_id}")
    peak = rss_kib()
    route = route_details(fast_sqlparse, sql, options)
    expected_route = "native" if backend == "candidate" else "owned"
    if route.get("backend") != expected_route:
        raise RuntimeError(f"memory-worker route differs from request: {route!r}")
    if wheel is not None and verify_installed_wheel(wheel, wheel_sha256) != artifact:
        raise RuntimeError("RSS worker runtime changed from the audited release wheel")
    return {
        "case": case_id,
        "input_bytes": len(sql.encode("utf-8")),
        "input_sha256": digest(sql.encode("utf-8")),
        "requested_backend": backend,
        "route": route,
        "environment": environment(),
        "extension_sha256": digest(Path(fast_sqlparse._native.__file__).read_bytes()),
        "warmed_peak_rss_kib": warmed_peak,
        "input_built_peak_rss_kib": input_peak,
        "peak_rss_kib": peak,
        "input_incremental_peak_rss_kib": max(0, input_peak - warmed_peak),
        "call_incremental_peak_rss_kib": max(0, peak - input_peak),
        "large_call_raised_high_water": peak > input_peak,
        "output_sha256": actual["output_sha256"],
        "expected_output_sha256": expected_output_sha256,
        "audited_wheel": artifact,
    }


def _write_json_exclusive(path: Path, value: Any) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True)
        stream.write("\n")


def _run_memory_worker(
    command: list[str], worker_dir: Path | None, index: int
) -> str:
    if worker_dir is None:
        process = subprocess.run(
            command, cwd=ROOT, check=True, capture_output=True, text=True, timeout=300
        )
        return process.stdout

    worker_dir.mkdir(parents=True, exist_ok=True)
    stem = worker_dir / f"memory-worker-{index:02d}"
    _write_json_exclusive(stem.with_suffix(".launch.json"), {"command": command})
    stdout_path = stem.with_suffix(".stdout.txt")
    stderr_path = stem.with_suffix(".stderr.txt")
    with stdout_path.open("x", encoding="utf-8") as stdout, stderr_path.open(
        "x", encoding="utf-8"
    ) as stderr:
        process = subprocess.Popen(
            command, cwd=ROOT, stdout=stdout, stderr=stderr, text=True
        )
        try:
            exit_code = process.wait(timeout=300)
        except BaseException as error:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
            _write_json_exclusive(stem.with_suffix(".failure.json"), {
                "error": str(error),
                "returncode": process.returncode,
            })
            raise
    if exit_code:
        _write_json_exclusive(
            stem.with_suffix(".failure.json"), {"returncode": exit_code}
        )
        raise subprocess.CalledProcessError(exit_code, command)
    return stdout_path.read_text(encoding="utf-8")


def memory_cases(
    fast_sqlparse: Any,
    sqlparse: Any,
    cases: dict[str, dict[str, Any]],
    manifest: dict[str, Any],
    backend: str,
    repeats: int,
    wheel: Path | None = None,
    wheel_sha256: str | None = None,
    worker_dir: Path | None = None,
) -> list[dict[str, Any]]:
    fast_sqlparse._NATIVE_FORMAT_ENABLED = backend == "candidate"
    results = []
    for case_id in MEMORY_CASES:
        runs = []
        options = manifest["primary_options"]
        expected = observed(sqlparse.format, cases[case_id]["sql"], options)
        expected_hash = expected.get("output_sha256")
        if expected_hash is None:
            raise RuntimeError(
                f"reference failed memory preflight for {case_id}: {expected!r}"
            )
        route = route_details(fast_sqlparse, cases[case_id]["sql"], options)
        if backend == "owned" and route.get("backend") != "owned":
            raise RuntimeError(
                f"owned memory route requested but actual route is {route!r}"
            )
        if backend == "candidate" and route.get("backend") != "native":
            raise RuntimeError(
                f"candidate memory route requested but actual route is {route!r}"
            )
        for index in range(repeats):
            command = [
                sys.executable,
                str(Path(__file__).resolve()),
                "--memory-worker",
                backend,
                case_id,
                expected_hash,
            ]
            if wheel is not None:
                command.extend(["--wheel", str(wheel)])
                if wheel_sha256 is not None:
                    command.extend(["--wheel-sha256", wheel_sha256])
            worker_index = len(results) * repeats + index + 1
            runs.append(
                json.loads(_run_memory_worker(command, worker_dir, worker_index))
            )
            if wheel is not None:
                worker_wheel = verify_installed_wheel(wheel, wheel_sha256)
                if runs[-1]["audited_wheel"] != worker_wheel:
                    raise RuntimeError(
                        "RSS worker did not use the audited release wheel"
            )
            expected_route = "native" if backend == "candidate" else "owned"
            if runs[-1].get("route", {}).get("backend") != expected_route:
                raise RuntimeError(
                    "RSS worker route differs from its requested backend"
                )
            if (
                wheel is not None
                and runs[-1].get("environment", {}).get("cpu_affinity") != [2]
            ):
                raise RuntimeError(
                    "RSS worker affinity differs from the controlled protocol"
                )
        results.append(
            {
                "case": case_id,
                "expected_output_sha256": expected_hash,
                "route": route,
                "runs": runs,
                "median_peak_rss_kib": statistics.median(
                    run["peak_rss_kib"] for run in runs
                ),
                "median_incremental_peak_rss_kib": statistics.median(
                    run["call_incremental_peak_rss_kib"] for run in runs
                ),
                "meaningful_incremental_peak_observed": all(
                    run["large_call_raised_high_water"] for run in runs
                ),
            }
        )
    return results


def write_report(path: Path, report: dict[str, Any]) -> None:
    if path.exists():
        raise SystemExit(f"refusing to overwrite evidence: {path}")
    path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def timing_decision(paths: list[Path], manifest: dict[str, Any]) -> dict[str, Any]:
    """Evaluate two frozen-workload timing sequences, retaining drift controls."""
    reports = [json.loads(path.read_text()) for path in paths]
    expected_ids = manifest["bundles"]["primary_reindent_upper"]["cases"]
    expected_backends = ("owned", "candidate", "owned", "owned", "candidate", "owned")
    runs = []
    for report, backend in zip(reports, expected_backends, strict=True):
        if report["mode"] != "timing" or report["backend"] != backend:
            raise ValueError(
                "expected owned/candidate/control, control/candidate/owned"
            )
        if report["fingerprints"] != reports[0]["fingerprints"]:
            raise ValueError("timing source/build/workload provenance differs")
        if report["fingerprints"]["build_profile"] != "release":
            raise ValueError("timing decision requires release builds")
        if report["manifest_sha256"] != digest(MANIFEST_PATH.read_bytes()):
            raise ValueError("timing manifest fingerprint differs")
        if (report["environment"]["cpu_affinity"]
                != reports[0]["environment"]["cpu_affinity"]):
            raise ValueError("timing CPU affinity differs")
        measurements = report["measurements"]
        if [item["case"] for item in measurements] != expected_ids:
            raise ValueError("timing reports must contain every frozen case in order")
        if any(len(item["samples_seconds"]) != SAMPLES for item in measurements):
            raise ValueError("timing sample count differs from the frozen protocol")
        if any(not math.isfinite(sample) or sample <= 0
               for item in measurements for sample in item["samples_seconds"]):
            raise ValueError("timing samples must be finite and positive")
        allowed_routes = {"owned"} if backend == "owned" else {
            "native", "owned", "hybrid"
        }
        if any(item["route"]["backend"] not in allowed_routes for item in measurements):
            raise ValueError("timing route does not match the requested backend")
        if backend == "candidate":
            for family in ("multi_statement", "wide_statement"):
                if not any(item["family"] == family
                           and item["route"]["backend"] == "native"
                           for item in measurements):
                    raise ValueError(
                        f"candidate provides no native processing: {family}"
                    )
        runs.append({item["case"]: item for item in measurements})
    if len({report["run_id"] for report in reports}) != 6:
        raise ValueError("timing sequence run IDs must be unique")
    families = {}
    cases = {}
    for case_id in expected_ids:
        owned1, candidate1, control1, control2, candidate2, owned2 = (
            run[case_id] for run in runs
        )
        observations = [run[case_id] for run in runs]
        for key in ("input_sha256", "options", "family", "output_sha256"):
            if any(item[key] != owned1[key] for item in observations):
                raise ValueError(f"timing case differs: {case_id}: {key}")
        medians = [statistics.median(item["samples_seconds"]) for item in observations]
        if any(value <= 0 or not math.isfinite(value) for value in medians):
            raise ValueError("timing medians must be finite and positive")
        ratios = {
            "candidate_over_owned": [medians[1] / medians[0], medians[4] / medians[5]],
            "control_over_owned": [medians[2] / medians[0], medians[3] / medians[5]],
            "candidate_routes": [candidate1["route"], candidate2["route"]],
        }
        cases[case_id] = ratios
        families.setdefault(owned1["family"], []).append(ratios)
    family_ratios = {
        family: {
            metric: [statistics.geometric_mean(item[metric][index] for item in items)
                     for index in (0, 1)]
            for metric in ("candidate_over_owned", "control_over_owned")
        }
        for family, items in families.items()
    }
    controls_stable = all(1 / 1.10 <= ratio <= 1.10
                          for case in cases.values()
                          for ratio in case["control_over_owned"])
    gains_pass = all(ratio <= 0.80
                     for family in ("multi_statement", "wide_statement")
                     for ratio in family_ratios[family]["candidate_over_owned"])
    regressions_pass = all(ratio <= 1.10
                           for data in family_ratios.values()
                           for ratio in data["candidate_over_owned"])
    return {
        "command": sys.argv,
        "reports": {str(path): digest(path.read_bytes()) for path in paths},
        "family_ratios": family_ratios,
        "case_ratios": cases,
        "controls_stable": controls_stable,
        "gain_gate_pass": gains_pass,
        "regression_gate_pass": regressions_pass,
        "timing_outcome": ("inconclusive" if not controls_stable else
                           "go" if gains_pass and regressions_pass else "no-go"),
        "limitation": (
            "Timing only; GO additionally requires compatibility, RSS and artifacts."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode", choices=("check", "profile", "timing", "memory", "decision")
    )
    parser.add_argument("--backend", choices=("owned", "candidate"))
    parser.add_argument("--run-id")
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--wheel", type=Path)
    parser.add_argument("--wheel-sha256")
    parser.add_argument("--worker-dir", type=Path)
    parser.add_argument("--timing-reports", nargs=6, type=Path)
    parser.add_argument(
        "--memory-worker", nargs=3, metavar=("BACKEND", "CASE", "EXPECTED_SHA256")
    )
    args = parser.parse_args()

    if args.memory_worker is None and args.mode is None:
        parser.error("--mode is required")
    if args.memory_worker is None and args.output is None:
        args.output = new_output_path(f"m3-b-{args.mode}", ".json")

    manifest, _raw_manifest = read_manifest()
    if args.mode == "decision":
        if args.timing_reports is None:
            parser.error("decision requires six --timing-reports in execution order")
        write_report(args.output, timing_decision(args.timing_reports, manifest))
        return
    fast_sqlparse = importlib.import_module("fast_sqlparse")
    audited_wheel = (
        verify_installed_wheel(args.wheel, args.wheel_sha256)
        if args.wheel is not None
        else None
    )
    if args.wheel_sha256 is not None and args.wheel is None:
        parser.error("--wheel-sha256 requires --wheel")

    if args.memory_worker:
        backend, case_id, expected_hash = args.memory_worker
        print(
            json.dumps(
                memory_worker(
                    fast_sqlparse,
                    manifest,
                    case_id,
                    backend,
                    expected_hash,
                    args.wheel,
                    audited_wheel["wheel"]["sha256"] if audited_wheel else None,
                )
            )
        )
        return

    if args.backend in ("owned", "candidate"):
        fast_sqlparse._NATIVE_FORMAT_ENABLED = args.backend == "candidate"
    elif args.mode == "check":
        fast_sqlparse._NATIVE_FORMAT_ENABLED = True

    cases = build_cases(manifest)
    sqlparse = importlib.import_module("sqlparse")
    fingerprints = source_fingerprints(fast_sqlparse, sqlparse, audited_wheel)

    report: dict[str, Any] = {
        "schema": 1,
        "command": sys.argv,
        "cwd": str(ROOT),
        "mode": args.mode,
        "backend": args.backend,
        "run_id": args.run_id,
        "backend_control": (
            "public format dispatcher with _NATIVE_FORMAT_ENABLED=False"
            if args.backend == "owned"
            else (
                "public format dispatcher with private candidate "
                "enabled by benchmark harness"
            )
            if args.backend == "candidate"
            else None
        ),
        "manifest": str(MANIFEST_PATH.relative_to(ROOT)),
        "manifest_sha256": fingerprints["manifest_sha256"],
        "environment": environment(),
        "fingerprints": fingerprints,
        "audited_wheel": audited_wheel,
    }
    if args.mode == "check":
        report["comparisons"] = compare_set(fast_sqlparse, sqlparse, cases, manifest)
        report["all_equal"] = all(item["equal"] for item in report["comparisons"])
    elif args.mode == "profile":
        preflight = compare_set(fast_sqlparse, sqlparse, cases, manifest)
        report["preflight_equal"] = all(item["equal"] for item in preflight)
        report["preflight_comparison_count"] = len(preflight)
        if not report["preflight_equal"]:
            report["preflight_mismatches"] = [
                item for item in preflight if not item["equal"]
            ]
        report["profiles"] = profile_cases(fast_sqlparse, sqlparse, cases, manifest)
    elif args.mode == "timing":
        if args.backend not in ("owned", "candidate") or not args.run_id:
            parser.error("--mode timing requires --backend and --run-id")
        report["samples_per_case"] = SAMPLES
        report["measurements"] = timing_cases(
            fast_sqlparse, sqlparse, cases, manifest, args.backend
        )
    elif args.mode == "memory":
        if args.backend not in ("owned", "candidate") or args.repeat < 1:
            parser.error("--mode memory requires --backend and positive --repeat")
        report["repeat"] = args.repeat
        report["measurements"] = memory_cases(
            fast_sqlparse,
            sqlparse,
            cases,
            manifest,
            args.backend,
            args.repeat,
            args.wheel,
            audited_wheel["wheel"]["sha256"] if audited_wheel else None,
            args.worker_dir,
        )

    if audited_wheel is not None and verify_installed_wheel(
        args.wheel, audited_wheel["wheel"]["sha256"]
    ) != audited_wheel:
        raise RuntimeError(
            "installed runtime changed during the artifact-bound capture"
        )
    assert args.output is not None
    write_report(args.output, report)
    print(f"wrote {args.mode} evidence: {args.output}")


if __name__ == "__main__":
    main()
