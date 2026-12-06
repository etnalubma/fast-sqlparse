"""Bounded owned-parse diagnostics for issue #130 (not acceptance timing)."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

from benchmarks import m3_controlled_timing as timing
from benchmarks.evidence_capture import new_output_path, write_json

ROOT = Path(__file__).resolve().parents[1]
CASES = ("real_casewhen_procedure_4", "nested_12")
ROUNDS = 2
WORKERS_PER_ROUND = 2
PHASES = ("baseline", "instrumented")
MAX_SECONDS = 30 * 60
EVENTS = (
    "instructions,cycles,ref-cycles,cache-misses,context-switches,cpu-migrations"
)
PROTOCOL = 2
SUPERVISOR_MAX_SECONDS = MAX_SECONDS + 150
STOP_TIMEOUT_SECONDS = 20
ISOLATION_UNITS = ("user.slice", "system.slice", "init.scope")


def preflight():
    if sys.platform != "linux":
        raise RuntimeError("issue #130 diagnostic requires Linux host telemetry")
    if sorted(os.sched_getaffinity(0)) != [2]:
        raise RuntimeError("run from the manually isolated CPU-2 worker context")
    manifest, cases = timing.grouping.load_inputs(set(CASES))
    if set(cases) != set(CASES):
        raise RuntimeError("diagnostic workload set differs from frozen selection")
    siblings = Path("/sys/devices/system/cpu/cpu2/topology/thread_siblings_list")
    if siblings.read_text().strip() != "2,10":
        raise RuntimeError("CPU 2/10 topology differs from the declared protocol")
    from benchmarks.perf_counters import CounterSet

    try:
        with CounterSet() as counters:
            counters.start()
            time.sleep(0.05)
            observed = counters.stop()
    except (OSError, RuntimeError) as error:
        raise RuntimeError(
            f"required perf counters unavailable; stop before timing: {error}"
        ) from error
    unavailable = [
        event for event, sample in observed.items()
        if sample.get("time_running_ns", 0) <= 0 or sample.get("scaled_count") is None
    ]
    if unavailable:
        raise RuntimeError(
            f"required perf counters did not run: {sorted(unavailable)}"
        )
    return manifest, cases, shutil.which("perf")


def _worker_command(case_id, expected, instrumented):
    command = [
        sys.executable, "-m", "benchmarks.m3_controlled_timing", "--worker",
        "--case", case_id, "--candidate", "kernel", "--backend", "owned",
        "--expected", expected, "--host-quality",
    ]
    if instrumented:
        command.extend(("--gc-duration", "--perf-counters"))
    return command


def worker_stem(phase, case_id, round_index, worker_index):
    return f"{phase}-{case_id}-r{round_index}-w{worker_index}"


def run_worker(output, stem, command, timeout_seconds=120):
    launch = output / f"{stem}.launch.json"
    stdout_path = output / f"{stem}.stdout.txt"
    stderr_path = output / f"{stem}.stderr.txt"
    wrapped = command
    write_json(launch, {"command": wrapped, "timeout_seconds": timeout_seconds})
    started = time.monotonic()
    try:
        process = subprocess.Popen(
            wrapped, cwd=ROOT, env=os.environ.copy(), stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True,
        )
        try:
            stdout_text, stderr_text = process.communicate(timeout=timeout_seconds)
        except subprocess.TimeoutExpired:
            process.kill()
            stdout_text, stderr_text = process.communicate()
            stdout_path.write_text(stdout_text, encoding="utf-8")
            stderr_path.write_text(stderr_text, encoding="utf-8")
            raise TimeoutError(f"worker timed out: {stem}") from None
        stdout_path.write_text(stdout_text, encoding="utf-8")
        stderr_path.write_text(stderr_text, encoding="utf-8")
        write_json(output / f"{stem}.result.json", {
            "returncode": process.returncode,
            "elapsed_seconds": time.monotonic() - started,
        })
        if process.returncode:
            raise RuntimeError(f"worker failed; inspect {stem}.stderr.txt")
        return json.loads(stdout_text), stderr_text
    except BaseException as error:
        write_json(output / f"{stem}.failure.json", {
            "error": str(error), "elapsed_seconds": time.monotonic() - started,
        })
        raise


def run_stack_sample(output, case_id, expected, perf, timeout_seconds):
    """Collect at most one mixed Python/native perf call graph for one case."""
    stem = f"stack-sample-{case_id}"
    if perf is None:
        write_json(output / f"{stem}.result.json", {
            "completed": False, "unavailable": "perf recording tool not found",
        })
        return
    data_path = output / f"{stem}.data"
    command = [
        perf, "record", "-g", "--call-graph", "dwarf", "-o", str(data_path),
        "--", *_worker_command(case_id, expected, True),
    ]
    stdout_path = output / f"{stem}.stdout.txt"
    stderr_path = output / f"{stem}.stderr.txt"
    write_json(output / f"{stem}.launch.json", {
        "command": command, "timeout_seconds": timeout_seconds,
        "classification": "sampled diagnostic; not an acceptance timing",
    })
    process = subprocess.Popen(
        command, cwd=ROOT, env=os.environ.copy(), stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True,
    )
    try:
        stdout_text, stderr_text = process.communicate(timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        process.kill()
        stdout_text, stderr_text = process.communicate()
        stdout_path.write_text(stdout_text, encoding="utf-8")
        stderr_path.write_text(stderr_text, encoding="utf-8")
        write_json(output / f"{stem}.result.json", {
            "completed": False, "error": "stack sampling timed out",
        })
        return
    stdout_path.write_text(stdout_text, encoding="utf-8")
    stderr_path.write_text(stderr_text, encoding="utf-8")
    write_json(output / f"{stem}.result.json", {
        "completed": process.returncode == 0,
        "returncode": process.returncode,
        "perf_data_bytes": data_path.stat().st_size if data_path.exists() else 0,
    })


def parse_perf(text):
    """Parse perf's CSV event rows while preserving unsupported/multiplexed data."""
    records = {}
    for line in text.splitlines():
        fields = [field.strip() for field in line.split(",")]
        event = next((field for field in fields if field in EVENTS.split(",")), None)
        if len(fields) < 3 or event is None:
            continue
        raw = fields[0]
        try:
            count = int(raw.replace(" ", ""))
        except ValueError:
            records[event] = {"raw": raw, "unavailable": True}
            continue
        records[event] = {
            "count": count,
            "runtime_percent": next(
                (field for field in fields if field.endswith("%")), None
            ),
            "raw": line,
        }
    return {"events": records, "raw_output": text}


def _metadata():
    import sqlparse

    import fast_sqlparse

    package = fast_sqlparse
    reference = sqlparse
    timing.configure(package, "kernel", "owned")
    dependency, dependency_bytes = timing.read_dependency_manifest()
    hashes = timing.repository_fingerprints(dependency)
    fingerprints = timing.fingerprints(
        package, reference, dependency, dependency_bytes, hashes
    )
    if fingerprints["build_profile"] != "release":
        raise RuntimeError("explicitly build the release extension before diagnosis")
    from fast_sqlparse.engine import grouping as grouping_passes

    if grouping_passes._NATIVE_GROUP_CLUSTER_ENABLED:
        raise RuntimeError("kernel dispatch must remain disabled for issue #130")
    return {
        "source_revision": fingerprints["source_revision"],
        "fingerprints": fingerprints,
        "dependency_manifest": dependency,
        "dependency_manifest_sha256": timing.digest_bytes(dependency_bytes),
        "environment": timing.formatting.environment(),
        "reference_version": reference.__version__,
        "native_extension_sha256": fingerprints["native_extension_sha256"],
    }


def capture(output):
    started = time.monotonic()
    output.mkdir(parents=True)
    try:
        _manifest, cases, perf = preflight()
        metadata = _metadata()
    except BaseException as error:
        write_json(output / "result.json", {
            "completed": False, "outcome": "capability-blocked",
            "elapsed_seconds": time.monotonic() - started,
            "workers_completed": 0, "error": str(error),
        })
        raise
    dependency_manifest, dependency_bytes = timing.read_dependency_manifest()
    snapshots, repository_hashes = timing.snapshot_dependencies(
        output, dependency_manifest, dependency_bytes
    )
    if repository_hashes != metadata["fingerprints"]["repository_sha256"]:
        raise ValueError("source inventory changed during diagnostic preparation")
    protocol = {
        "protocol_version": PROTOCOL,
        "issue": 130,
        "cases": list(CASES),
        "rounds": ROUNDS,
        "workers_per_round": WORKERS_PER_ROUND,
        "workers_per_case_phase": ROUNDS * WORKERS_PER_ROUND,
        "phases": list(PHASES),
        "total_worker_budget": (
            len(CASES) * ROUNDS * WORKERS_PER_ROUND * len(PHASES)
        ),
        "time_budget_seconds": MAX_SECONDS,
        "perf_events": EVENTS.split(","),
        "source_snapshots": snapshots,
        "kernel_candidate": "disabled; owned grouping in every worker",
        **metadata,
    }
    write_json(output / "protocol.json", protocol)
    records = []
    expected_by_case = {}
    try:
        import sqlparse

        shared, _ = timing.formatting.read_manifest()
        for phase in PHASES:
            for case_id in CASES:
                case = cases[case_id]
                expected = timing.signature(
                    timing.public_call(sqlparse, "parse", case["sql"],
                                       shared["primary_options"]), "parse"
                )
                expected_by_case[case_id] = expected
                for round_index in range(1, ROUNDS + 1):
                    for worker_index in range(1, WORKERS_PER_ROUND + 1):
                        if time.monotonic() - started > MAX_SECONDS:
                            raise TimeoutError("30-minute diagnostic budget exhausted")
                        instrumented = phase == "instrumented"
                        stem = worker_stem(
                            phase, case_id, round_index, worker_index
                        )
                        remaining = MAX_SECONDS - (time.monotonic() - started)
                        if remaining <= 0:
                            raise TimeoutError("30-minute diagnostic budget exhausted")
                        data, _stderr = run_worker(
                            output, stem,
                            _worker_command(case_id, expected, instrumented),
                            timeout_seconds=min(120, max(1, int(remaining))),
                        )
                        if (data.get("backend") != "owned"
                                or data.get("candidate") != "kernel"):
                            raise ValueError(
                                "worker did not use fixed owned/kernel-off route"
                            )
                        if data.get("reference_output_sha256") != expected:
                            raise ValueError("worker reference-result identity differs")
                        if (data.get("environment", {}).get("cpu_affinity") != [2]
                                or not data.get("gc_enabled")):
                            raise ValueError(
                                "worker affinity or GC differs from protocol"
                            )
                        if (data.get("extension_sha256")
                                != metadata["native_extension_sha256"]):
                            raise ValueError(
                                "worker native artifact differs from frozen build"
                            )
                        route = data.get("route", {})
                        if (route.get("tokens", {}).get("native", 0) < 1
                                or route.get("grouping_kernel_calls", {}).get(
                                    "native", 0
                                )):
                            raise ValueError(
                                "worker did not retain native scanning and "
                                "owned grouping"
                            )
                        if instrumented and not data.get("gc_duration_observed"):
                            raise ValueError(
                                "instrumented worker omitted GC pause durations"
                            )
                        records.append({
                            "phase": phase, "case": case_id,
                            "round": round_index, "worker": worker_index,
                            "worker_report": data,
                            "perf": ([sample.get("perf_counters")
                                      for sample in data.get("samples", [])]
                                     if instrumented else None),
                        })
            if phase == "baseline":
                for case_id in CASES:
                    drifted = False
                    for round_index in range(1, ROUNDS + 1):
                        pair = [
                            row["worker_report"]["median_seconds"]
                            for row in records
                            if row["phase"] == "baseline"
                            and row["case"] == case_id
                            and row["round"] == round_index
                        ]
                        ratio = max(pair) / min(pair)
                        drifted |= not 1 / 1.10 <= ratio <= 1.10
                    if drifted:
                        remaining = MAX_SECONDS - (time.monotonic() - started)
                        if remaining <= 0:
                            raise TimeoutError(
                                "30-minute diagnostic budget exhausted"
                            )
                        run_stack_sample(
                            output, case_id, expected_by_case[case_id], perf,
                            min(120, max(1, int(remaining))),
                        )
        if time.monotonic() - started > MAX_SECONDS:
            raise TimeoutError("30-minute diagnostic budget exhausted")
        if _metadata()["fingerprints"] != metadata["fingerprints"]:
            raise ValueError("source/build identity changed during diagnostic capture")
        result = analyze_records(records)
        result["stack_samples"] = stack_sample_records(output)
        write_json(output / "analysis.json", result)
        write_json(output / "result.json", {
            "completed": True, "elapsed_seconds": time.monotonic() - started,
            "workers_completed": len(records), "analysis": "analysis.json",
        })
    except BaseException as error:
        write_json(output / "result.json", {
            "completed": False, "elapsed_seconds": time.monotonic() - started,
            "workers_completed": len(records), "error": str(error),
        })
        raise


def analyze_records(records):
    by_phase_case = {}
    for phase in PHASES:
        for case_id in CASES:
            items = sorted(
                (row for row in records
                 if row["phase"] == phase and row["case"] == case_id),
                key=lambda row: (row["round"], row["worker"]),
            )
            expected_count = ROUNDS * WORKERS_PER_ROUND
            if len(items) != expected_count:
                raise ValueError(f"incomplete workers: {phase}/{case_id}")
            round_pairs = []
            for round_index in range(1, ROUNDS + 1):
                round_items = [row for row in items if row["round"] == round_index]
                if (len(round_items) != WORKERS_PER_ROUND
                        or {row["worker"] for row in round_items}
                        != set(range(1, WORKERS_PER_ROUND + 1))):
                    raise ValueError(
                        f"round allocation mismatch: {phase}/{case_id}/r{round_index}"
                    )
                medians = [
                    row["worker_report"]["median_seconds"] for row in round_items
                ]
                ratio = max(medians) / min(medians)
                round_pairs.append({
                    "round": round_index,
                    "worker_medians_seconds": medians,
                    "max_over_min": ratio,
                    "control_pair_stable": 1 / 1.10 <= ratio <= 1.10,
                })
            all_medians = [row["worker_report"]["median_seconds"] for row in items]
            by_phase_case[f"{phase}/{case_id}"] = {
                "round_pairs": round_pairs,
                "all_worker_max_over_min": max(all_medians) / min(all_medians),
                "control_pair_stable": all(
                    pair["control_pair_stable"] for pair in round_pairs
                ),
                "workers": [_worker_diagnostics(row) for row in items],
            }
    baseline_stable = all(
        by_phase_case[f"baseline/{case}"]["control_pair_stable"] for case in CASES
    )
    instrumented_stable = all(
        by_phase_case[f"instrumented/{case}"]["control_pair_stable"] for case in CASES
    )
    return {
        "protocol_version": PROTOCOL,
        "outcome": (
            "not-reproduced" if baseline_stable
            else "cause-narrowed" if instrumented_stable
            else "inconclusive"
        ),
        "baseline_controls_stable": baseline_stable,
        "instrumented_controls_stable": instrumented_stable,
        "control_pairs": by_phase_case,
        "limitations": [
            "instrumented callbacks and counters perturb diagnostic timing",
            "observations support association, not proof of causality",
            "diagnostic timing is not acceptance timing and cannot satisfy #114",
        ],
    }


def _worker_diagnostics(row):
    report = row["worker_report"]
    samples = report.get("samples", [])
    pauses = [
        pause
        for sample in samples
        for pause in sample.get("gc_pause_seconds", [])
    ]
    event_samples = {}
    for sample in samples:
        for event, observation in sample.get("perf_counters", {}).items():
            event_samples.setdefault(event, []).append(observation)
    counters = {}
    for event, observations in event_samples.items():
        counts = [value["count"] for value in observations]
        fractions = [
            value["running_fraction"] for value in observations
            if value.get("running_fraction") is not None
        ]
        counters[event] = {
            "batch_count_total": sum(counts),
            "batch_count_min": min(counts),
            "batch_count_max": max(counts),
            "minimum_running_fraction": min(fractions) if fractions else None,
        }

    def host_values(field, moment):
        values = []
        for sample in samples:
            host = sample.get(moment, {})
            value = host.get(field)
            try:
                values.append(float(value))
            except (TypeError, ValueError):
                continue
        return values

    sibling = [
        value for sample in samples
        if isinstance((value := sample.get("sibling_busy")), (int, float))
    ]
    frequency_before = host_values("frequency_khz", "host_before")
    frequency_after = host_values("frequency_khz", "host_after")
    throttle_before = host_values("core_throttle_count", "host_before")
    throttle_after = host_values("core_throttle_count", "host_after")
    return {
        "round": row["round"],
        "worker": row["worker"],
        "median_seconds": report["median_seconds"],
        "median_cpu_over_wall": report["median_cpu_over_wall"],
        "gc_pause": {
            "observed": bool(report.get("gc_duration_observed")),
            "pause_count": len(pauses),
            "total_seconds": sum(pauses),
            "maximum_seconds": max(pauses) if pauses else None,
        },
        "perf_counters": counters,
        "sibling_activity": {
            "median_fraction": sum(sibling) / len(sibling) if sibling else None,
            "maximum_fraction": max(sibling) if sibling else None,
        },
        "frequency_khz": {
            "before_min": min(frequency_before) if frequency_before else None,
            "before_max": max(frequency_before) if frequency_before else None,
            "after_min": min(frequency_after) if frequency_after else None,
            "after_max": max(frequency_after) if frequency_after else None,
        },
        "core_throttle_count": {
            "before_min": min(throttle_before) if throttle_before else None,
            "before_max": max(throttle_before) if throttle_before else None,
            "after_min": min(throttle_after) if throttle_after else None,
            "after_max": max(throttle_after) if throttle_after else None,
        },
    }


def analyze(directory, output):
    protocol = json.loads((directory / "protocol.json").read_text())
    if (protocol.get("protocol_version") != PROTOCOL
            or protocol.get("rounds") != ROUNDS
            or protocol.get("workers_per_round") != WORKERS_PER_ROUND
            or protocol.get("total_worker_budget")
            != len(CASES) * ROUNDS * WORKERS_PER_ROUND * len(PHASES)):
        raise ValueError("unsupported issue #130 protocol")
    records = []
    for phase in PHASES:
        for case_id in CASES:
            for round_index in range(1, ROUNDS + 1):
                for worker_index in range(1, WORKERS_PER_ROUND + 1):
                    stem = worker_stem(
                        phase, case_id, round_index, worker_index
                    )
                    data = json.loads(
                        (directory / f"{stem}.stdout.txt").read_text()
                    )
                    records.append({
                        "phase": phase, "case": case_id,
                        "round": round_index, "worker": worker_index,
                        "worker_report": data,
                    })
    result = analyze_records(records)
    result["stack_samples"] = stack_sample_records(directory)
    write_json(output, result)


def stack_sample_records(directory):
    results = {}
    for case_id in CASES:
        path = directory / f"stack-sample-{case_id}.result.json"
        if path.exists():
            results[case_id] = json.loads(path.read_text())
    return results


def _systemd_state(unit):
    from benchmarks.m3_artifact_acceptance import systemd_unit_state

    return systemd_unit_state(unit)


def restore_host_state(state_path, receipt_path):
    from benchmarks.m3_artifact_acceptance import restore_cpu_state

    return restore_cpu_state(state_path, receipt_path)


def _set_unit_cpus(unit, cpus):
    subprocess.run(
        ["systemctl", "set-property", "--runtime", unit, f"AllowedCPUs={cpus}"],
        check=True, capture_output=True, text=True, timeout=20,
    )


def restricted_cpu_sets(originals, reserved):
    from benchmarks.m3_artifact_acceptance import parse_cpu_set

    return {
        unit: parse_cpu_set(state.get("EffectiveCPUs", "")) - set(reserved)
        for unit, state in originals.items()
    }


def _service_worker_command(
    output, service_slice, username, groupname, unit, worker_path
):
    command = [
        "systemd-run", f"--unit={unit}", f"--slice={service_slice}",
        "--wait", "--pipe", "--collect",
        f"--property=RuntimeMaxSec={MAX_SECONDS + 30}",
        f"--property=TimeoutStopSec={STOP_TIMEOUT_SECONDS}",
        "--property=KillMode=control-group",
        f"--property=User={username}", f"--property=Group={groupname}",
        "--property=AmbientCapabilities=CAP_PERFMON",
        "--property=CapabilityBoundingSet=CAP_PERFMON",
        "--property=NoNewPrivileges=yes", "--property=AllowedCPUs=2",
        "--property=CPUAffinity=2", f"--property=WorkingDirectory={ROOT}",
        f"--setenv=PYTHONPATH={ROOT}",
        f"--setenv=PATH={worker_path}",
        "--setenv=FAST_SQLPARSE_BUILD_PROFILE=release",
        sys.executable, "-m", "benchmarks.m3_control_drift", "capture",
        "--output-dir", str(output / "capture"),
    ]
    return command


def supervisor_service(args):
    if os.geteuid() != 0:
        raise PermissionError("isolation supervisor service must run as root")
    from benchmarks import m3_artifact_acceptance as acceptance

    output = args.output_dir.resolve(strict=True)
    if f"/{args.service_slice}/" not in Path("/proc/self/cgroup").read_text():
        raise RuntimeError("isolation supervisor is outside its dedicated slice")
    if os.sched_getaffinity(0) != {0}:
        os.sched_setaffinity(0, {0})
    populated = acceptance.top_level_populated_groups({args.service_slice})
    if populated != sorted(ISOLATION_UNITS):
        raise RuntimeError(
            "unexpected populated top-level cgroups; refusing isolation: "
            f"{populated}"
        )
    siblings = Path("/sys/devices/system/cpu/cpu2/topology/thread_siblings_list")
    if acceptance.parse_cpu_set(siblings.read_text().strip()) != {2, 10}:
        raise RuntimeError("CPU 2/10 topology differs from the prepared protocol")
    online = acceptance.parse_cpu_set(
        Path("/sys/devices/system/cpu/online").read_text().strip()
    )
    reserved = {2, 10}
    if not reserved <= online:
        raise RuntimeError("one or both reserved CPUs are offline")
    originals = {unit: _systemd_state(unit) for unit in ISOLATION_UNITS}
    original_effective = {
        unit: acceptance.parse_cpu_set(record.get("EffectiveCPUs", ""))
        for unit, record in originals.items()
    }
    if any(not reserved <= cpus for cpus in original_effective.values()):
        raise RuntimeError(
            "reserved core is not available to every workload slice"
        )

    state = Path(args.state_path)
    acceptance.write_cpu_state(state, originals)
    state_copied = False
    try:
        desired_by_unit = restricted_cpu_sets(originals, reserved)
        for unit in ISOLATION_UNITS:
            _set_unit_cpus(unit, acceptance.format_cpu_set(desired_by_unit[unit]))
        isolated = {unit: _systemd_state(unit) for unit in ISOLATION_UNITS}
        if any(
            acceptance.parse_cpu_set(isolated[unit].get("EffectiveCPUs", ""))
            != desired_by_unit[unit]
            for unit in ISOLATION_UNITS
        ):
            raise RuntimeError("systemd did not apply both-SMT-sibling reservation")
        acceptance.write_json_exclusive(output / "isolated-units.json", isolated)
        (output / "isolation-state.json").write_text(
            state.read_text(encoding="utf-8"), encoding="utf-8"
        )
        state_copied = True

        worker = _service_worker_command(
            output, args.service_slice, args.worker_user, args.worker_group,
            args.worker_unit, args.worker_path,
        )
        launch = {
            "command": worker, "unit": args.worker_unit,
            "worker_user": args.worker_user,
            "ambient_capability": "CAP_PERFMON",
            "worker_affinity": [2], "reserved_cpus": [2, 10],
        }
        acceptance.write_json_exclusive(output / "worker-launch.json", launch)
        completed = subprocess.run(
            worker, cwd=ROOT, capture_output=True, text=True,
            timeout=MAX_SECONDS + 45,
        )
        (output / "worker-supervisor.stdout.txt").write_text(
            completed.stdout, encoding="utf-8"
        )
        (output / "worker-supervisor.stderr.txt").write_text(
            completed.stderr, encoding="utf-8"
        )
        acceptance.write_json_exclusive(output / "worker-supervisor-result.json", {
            "returncode": completed.returncode,
        })
        returncode = completed.returncode
    finally:
        receipt_path = output / "restoration-finally.json"
        emergency_cleanup(state, receipt_path, args.worker_unit)
        state_copied = state_copied or (output / "isolation-state.json").exists()
    if not state_copied:
        raise RuntimeError("isolation failed before original-state evidence was saved")
    if returncode:
        raise subprocess.CalledProcessError(returncode, worker)


def _supervisor_command(output, state_path, service_slice, service_unit,
                        worker_unit, username, groupname, worker_path,
                        online_cpus=None):
    restore = [
        sys.executable, "-m", "benchmarks.m3_control_drift", "cleanup",
        "--state-path", str(state_path), "--receipt",
        str(output / "restoration-stop-post.json"),
        "--worker-unit", worker_unit,
    ]
    service = [
        sys.executable, "-m", "benchmarks.m3_control_drift", "service",
        "--output-dir", str(output), "--state-path", str(state_path),
        "--service-slice", service_slice, "--worker-user", username,
        "--worker-group", groupname,
        "--worker-unit", worker_unit,
        "--worker-path", worker_path,
    ]
    online = online_cpus or Path(
        "/sys/devices/system/cpu/online"
    ).read_text().strip()
    return [
        "sudo", "systemd-run", f"--unit={service_unit}",
        f"--slice={service_slice}", "--wait", "--pipe", "--collect",
        f"--property=RuntimeMaxSec={SUPERVISOR_MAX_SECONDS}",
        f"--property=TimeoutStopSec={STOP_TIMEOUT_SECONDS}",
        "--property=KillMode=control-group", f"--property=AllowedCPUs={online}",
        "--property=CPUAffinity=0", f"--property=WorkingDirectory={ROOT}",
        f"--setenv=PYTHONPATH={ROOT}",
        f"--property=ExecStopPost={shlex.join(restore)}",
        *service,
    ]


def supervise(args):
    import grp
    import pwd

    current = pwd.getpwuid(os.getuid())
    if current.pw_uid == 0:
        raise ValueError(
            "invoke supervise as the normal user; sudo is prompted internally"
        )
    output = (ROOT / args.output_dir).resolve() if not args.output_dir.is_absolute() \
        else args.output_dir.resolve()
    evidence_root = (ROOT / "reports/evidence").resolve()
    if not output.is_relative_to(evidence_root) or output == evidence_root:
        raise ValueError(
            "supervisor output must be a fresh path under reports/evidence"
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir()
    run_id = uuid.uuid4().hex[:12]
    # A hyphen in a slice name creates a hierarchy and changes its top-level
    # cgroup name. Use a unique single-component slice so isolation accounting
    # can exclude exactly this service and reject every other populated group.
    service_slice = f"i130{run_id}.slice"
    service_unit = f"fastsqlparse-issue130-{run_id}"
    worker_unit = f"fastsqlparse-issue130-worker-{run_id}"
    state_path = Path(f"/run/fastsqlparse-issue130-{run_id}.json")
    command = _supervisor_command(
        output, state_path, service_slice, service_unit, worker_unit,
        current.pw_name, grp.getgrgid(current.pw_gid).gr_name,
        os.environ.get("PATH", "/usr/bin:/bin"),
    )
    write_json(output / "supervisor-launch.json", {
        "command": command, "service_unit": service_unit,
        "service_slice": service_slice, "worker_user": current.pw_name,
        "worker_unit": worker_unit,
        "state_path": str(state_path),
    })
    try:
        completed = subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True,
            timeout=SUPERVISOR_MAX_SECONDS + STOP_TIMEOUT_SECONDS + 30,
        )
    except BaseException:
        subprocess.run(
            ["sudo", "systemctl", "stop", f"{service_unit}.service"],
            check=False, capture_output=True, text=True, timeout=STOP_TIMEOUT_SECONDS,
        )
        raise
    (output / "supervisor.stdout.txt").write_text(completed.stdout, encoding="utf-8")
    (output / "supervisor.stderr.txt").write_text(completed.stderr, encoding="utf-8")
    write_json(output / "supervisor-result.json", {
        "returncode": completed.returncode,
        "state_path": str(state_path),
        "finally_restored": json.loads(
            (output / "restoration-finally.json").read_text()
        )["restored"] if (output / "restoration-finally.json").exists() else False,
        "stop_post_restored": json.loads(
            (output / "restoration-stop-post.json").read_text()
        )["restored"] if (output / "restoration-stop-post.json").exists() else False,
    })
    print(f"Evidence: {output}")
    print(completed.stdout, end="")
    if completed.stderr:
        print(completed.stderr, file=sys.stderr, end="")
    result = json.loads((output / "supervisor-result.json").read_text())
    if not result["finally_restored"] or not result["stop_post_restored"]:
        raise RuntimeError("CPU restoration is not verified; inspect both receipts")
    if completed.returncode:
        raise subprocess.CalledProcessError(completed.returncode, command)


def restore_cli(args):
    restore_host_state(args.state_path, args.receipt)


def emergency_cleanup(state_path, receipt_path, worker_unit):
    stopped = subprocess.run(
        ["systemctl", "stop", f"{worker_unit}.service"],
        check=False, capture_output=True, text=True, timeout=STOP_TIMEOUT_SECONDS,
    )
    receipt = restore_host_state(state_path, receipt_path)
    return {**receipt, "worker_unit_stop_returncode": stopped.returncode}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    run = modes.add_parser("capture", help="run the frozen 16-worker diagnosis")
    run.add_argument("--output-dir", type=Path)
    operator = modes.add_parser(
        "supervise", help="run capture with temporary privileged CPU isolation"
    )
    operator.add_argument("--output-dir", type=Path, required=True)
    service = modes.add_parser("service", help=argparse.SUPPRESS)
    service.add_argument("--output-dir", type=Path, required=True)
    service.add_argument("--state-path", type=Path, required=True)
    service.add_argument("--service-slice", required=True)
    service.add_argument("--worker-unit", required=True)
    service.add_argument("--worker-user", required=True)
    service.add_argument("--worker-group", required=True)
    service.add_argument("--worker-path", required=True)
    restore = modes.add_parser("restore", help=argparse.SUPPRESS)
    restore.add_argument("--state-path", type=Path, required=True)
    restore.add_argument("--receipt", type=Path, required=True)
    cleanup = modes.add_parser("cleanup", help=argparse.SUPPRESS)
    cleanup.add_argument("--state-path", type=Path, required=True)
    cleanup.add_argument("--receipt", type=Path, required=True)
    cleanup.add_argument("--worker-unit", required=True)
    replay = modes.add_parser("analyze", help="replay retained raw worker output")
    replay.add_argument("--directory", type=Path, required=True)
    replay.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.mode == "capture":
        output = args.output_dir or new_output_path("issue-130-control-drift")
        capture(output)
    elif args.mode == "supervise":
        supervise(args)
    elif args.mode == "service":
        supervisor_service(args)
    elif args.mode == "restore":
        restore_cli(args)
    elif args.mode == "cleanup":
        emergency_cleanup(args.state_path, args.receipt, args.worker_unit)
    elif args.mode == "analyze":
        analyze(args.directory, args.output)


if __name__ == "__main__":
    main()
