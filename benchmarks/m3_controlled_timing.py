"""Interleave fresh, GC-enabled complete-call workers on frozen M3 workloads."""

from __future__ import annotations

import argparse
import gc
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

from benchmarks import (
    m3_b_formatting as formatting,
    m3_c_grouping as grouping,
)
from benchmarks.evidence_capture import (
    digest,
    new_output_path,
    verify_installed_wheel,
    write_json,
)
from benchmarks.tree_comparison import check_parent_links, tree_shape

ROOT = Path(__file__).resolve().parents[1]
DEPENDENCY_MANIFEST_RELATIVE = Path(
    "benchmarks/m3-controlled-timing-dependencies.json"
)
DEPENDENCY_MANIFEST_PATH = ROOT / DEPENDENCY_MANIFEST_RELATIVE
VALUES = 7
MINIMUM_SECONDS = 0.25
PROTOCOL_VERSION = 4
PILOT_CASES = ("nested_40", "multi_synthetic_100", "wide_synthetic_900")


def configure(package, candidate, backend):
    from fast_sqlparse.engine import grouping as passes

    selected = backend == "candidate"
    package._NATIVE_FORMAT_ENABLED = candidate == "format" and selected
    package._NATIVE_PARSE_ENABLED = candidate not in {"cursor", "pipeline"} or selected
    package._NATIVE_SEGMENTATION_ENABLED = candidate == "pipeline" and selected
    passes._NATIVE_GROUP_IDENTIFIER_LIST_CANDIDATE_ENABLED = False
    passes._NATIVE_GROUP_PLAN_ENABLED = False
    if candidate == "kernel" and not hasattr(passes, "_NATIVE_GROUP_CLUSTER_ENABLED"):
        raise RuntimeError("grouping kernel is not available")
    if hasattr(passes, "_NATIVE_GROUP_CLUSTER_ENABLED"):
        passes._NATIVE_GROUP_CLUSTER_ENABLED = candidate == "kernel" and selected


def signature(result, operation):
    if operation == "format":
        raw = result.encode("utf-8")
    else:
        for statement in result:
            check_parent_links(statement)
        raw = json.dumps(
            [tree_shape(item) for item in result], ensure_ascii=True
        ).encode()
    return hashlib.sha256(raw).hexdigest()


def digest_bytes(value):
    return hashlib.sha256(value).hexdigest()


def read_dependency_manifest(root=ROOT):
    raw = (root / DEPENDENCY_MANIFEST_RELATIVE).read_bytes()
    manifest = json.loads(raw)
    if (not isinstance(manifest, dict)
            or manifest.get("schema_version") != 1
            or manifest.get("protocol_version") != PROTOCOL_VERSION
            or not isinstance(manifest.get("dependencies"), list)):
        raise ValueError("unsupported controlled timing dependency manifest")
    entries = manifest["dependencies"]
    if any(not isinstance(entry, dict) for entry in entries):
        raise ValueError("dependency manifest entries must be objects")
    identifiers = [entry.get("id") for entry in entries]
    if (not identifiers
            or any(not isinstance(item, str) or not item for item in identifiers)
            or len(identifiers) != len(set(identifiers))):
        raise ValueError("dependency manifest IDs must be unique and nonempty")
    kinds = {"repo_files", "repo_glob", "external_package", "external_tool",
             "external_artifact"}
    if any(entry.get("kind") not in kinds for entry in entries):
        raise ValueError("dependency manifest contains an unknown dependency kind")
    for entry in entries:
        if entry["kind"] == "repo_files":
            paths = entry.get("paths")
            if not isinstance(paths, list) or not paths:
                raise ValueError(f"repository file list is empty: {entry['id']}")
            for path in paths:
                _relative_path(path)
        elif entry["kind"] == "repo_glob":
            _relative_path(entry.get("pattern"))
    return manifest, raw


def _relative_path(value):
    if not isinstance(value, str) or not value:
        raise ValueError("dependency paths must be nonempty strings")
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"dependency path must be checkout-relative: {value}")
    return path


def repository_dependency_files(manifest, root=ROOT):
    root = root.resolve()
    files = {}
    for dependency in manifest["dependencies"]:
        kind = dependency["kind"]
        if kind == "repo_files":
            candidates = [root / _relative_path(path) for path in dependency["paths"]]
        elif kind == "repo_glob":
            pattern = _relative_path(dependency["pattern"]).as_posix()
            candidates = sorted(root.glob(pattern))
        elif kind in {"external_package", "external_tool", "external_artifact"}:
            continue
        else:
            raise ValueError(f"unknown dependency kind: {kind}")
        if not candidates:
            raise ValueError(f"dependency has no repository files: {dependency['id']}")
        for candidate in candidates:
            try:
                relative = candidate.relative_to(root).as_posix()
                resolved = candidate.resolve(strict=True)
                resolved.relative_to(root)
            except (OSError, ValueError) as error:
                raise ValueError(
                    "dependency path escapes or is absent from checkout"
                ) from error
            if not candidate.is_file() or ".." in Path(relative).parts:
                raise ValueError(f"invalid dependency file: {relative}")
            key = f"{dependency['id']}:{relative}"
            if key in files:
                raise ValueError(f"duplicate dependency file: {key}")
            files[key] = (relative, candidate)
    return files


def repository_fingerprints(manifest, root=ROOT):
    return {
        key: digest_bytes(path.read_bytes())
        for key, (_relative, path) in repository_dependency_files(
            manifest, root
        ).items()
    }


def _write_source_snapshot(output, relative, content):
    snapshot_path = Path("source") / f"{relative}.txt"
    destination = output / snapshot_path
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("xb") as stream:
        stream.write(content)
    return snapshot_path.as_posix(), digest_bytes(content)


def snapshot_dependencies(output, manifest, manifest_bytes, root=ROOT):
    snapshots = {}
    repository_hashes = {}
    for key, (relative, source) in repository_dependency_files(manifest, root).items():
        path, checksum = _write_source_snapshot(output, relative, source.read_bytes())
        snapshots[key] = {"path": path, "sha256": checksum}
        repository_hashes[key] = checksum
    manifest_relative = DEPENDENCY_MANIFEST_RELATIVE.as_posix()
    path, checksum = _write_source_snapshot(output, manifest_relative, manifest_bytes)
    snapshots["dependency-manifest"] = {"path": path, "sha256": checksum}
    return snapshots, repository_hashes


def validate_dependency_evidence(
    directory, protocol, manifest, manifest_bytes, root=ROOT
):
    if protocol.get("protocol_version") != PROTOCOL_VERSION:
        raise ValueError("unsupported controlled timing protocol")
    if protocol.get("dependency_inventory") != manifest:
        raise ValueError(
            "captured dependency inventory differs from the current manifest"
        )
    manifest_hash = digest_bytes(manifest_bytes)
    fingerprints = protocol.get("fingerprints", {})
    if (protocol.get("dependency_manifest_sha256") != manifest_hash
            or fingerprints.get("dependency_manifest_sha256") != manifest_hash):
        raise ValueError("dependency manifest fingerprint differs")

    repository_hashes = fingerprints.get("repository_sha256", {})
    if not isinstance(repository_hashes, dict):
        raise ValueError("repository dependency fingerprints are missing")
    expected_files = repository_dependency_files(manifest, root)
    if set(repository_hashes) != set(expected_files):
        raise ValueError("dependency fingerprints do not cover the declared inventory")
    snapshots = protocol.get("source_snapshots", {})
    expected_snapshot_ids = set(expected_files) | {"dependency-manifest"}
    if set(snapshots) != expected_snapshot_ids:
        raise ValueError("dependency snapshots do not cover the declared inventory")

    for key, (relative, _source) in expected_files.items():
        expected_path = f"source/{relative}.txt"
        _verify_dependency_snapshot(
            directory, snapshots, key, expected_path, repository_hashes[key]
        )
    _verify_dependency_snapshot(
        directory,
        snapshots,
        "dependency-manifest",
        f"source/{DEPENDENCY_MANIFEST_RELATIVE.as_posix()}.txt",
        manifest_hash,
    )


def _verify_dependency_snapshot(directory, snapshots, key, expected_path, fingerprint):
    record = snapshots.get(key)
    if not isinstance(record, dict) or record.get("path") != expected_path:
        raise ValueError(f"missing or invalid dependency snapshot: {key}")
    try:
        actual = digest_bytes((directory / expected_path).read_bytes())
    except OSError as error:
        raise ValueError(f"missing dependency snapshot: {key}") from error
    if actual != fingerprint or record.get("sha256") != fingerprint:
        raise ValueError(f"dependency snapshot bytes differ from fingerprint: {key}")


def _reference_fingerprint(dependency, reference):
    version = importlib.metadata.version(dependency["distribution"])
    if version != dependency["version"] or reference.__version__ != version:
        raise ValueError("timing reference does not match its pinned version")
    package_root = Path(reference.__file__).resolve().parent
    paths = sorted(package_root.glob(dependency["source_glob"]))
    if not paths:
        raise ValueError("pinned reference contains no fingerprintable source files")
    return {
        "distribution": dependency["distribution"],
        "version": version,
        "source_sha256": {
            path.relative_to(package_root).as_posix(): digest_bytes(path.read_bytes())
            for path in paths
        },
    }


def _tool_fingerprint(dependency):
    tool = dependency["tool"]
    if tool == "python-runtime":
        return {
            "implementation": sys.implementation.name,
            "version": platform.python_version(),
        }
    commands = {
        "rustc": ["rustc", "--version"],
        "maturin": [str(ROOT / ".venv/bin/maturin"), "--version"],
    }
    if tool not in commands:
        raise ValueError(f"unknown external tool identity: {tool}")
    completed = subprocess.run(
        commands[tool], check=True, capture_output=True, text=True
    )
    return {"version": (completed.stdout or completed.stderr).strip()}


def _external_fingerprints(manifest, package, reference):
    result = {}
    for dependency in manifest["dependencies"]:
        kind = dependency["kind"]
        if kind == "external_package":
            value = _reference_fingerprint(dependency, reference)
        elif kind == "external_tool":
            value = _tool_fingerprint(dependency)
        elif kind == "external_artifact":
            extension = getattr(package, "_native", None)
            if extension is None:
                raise ValueError("controlled timing requires the native extension")
            value = {"sha256": digest(Path(extension.__file__))}
        else:
            continue
        result[dependency["id"]] = value
    return result


def _valid_sha256(value):
    return (isinstance(value, str) and len(value) == 64
            and all(character in "0123456789abcdef" for character in value))


def validate_external_fingerprints(protocol, manifest, package, reference):
    fingerprints = protocol.get("fingerprints", {})
    external = fingerprints.get("external", {})
    if not isinstance(external, dict):
        raise ValueError("external dependency fingerprints are missing")
    entries = {
        item["id"]: item for item in manifest["dependencies"]
        if item["kind"] in {"external_package", "external_tool", "external_artifact"}
    }
    if set(external) != set(entries):
        raise ValueError("external dependency fingerprints are incomplete")
    for identifier, dependency in entries.items():
        record = external[identifier]
        if not isinstance(record, dict):
            raise ValueError(f"invalid external dependency identity: {identifier}")
        if dependency["kind"] == "external_package":
            sources = record.get("source_sha256", {})
            if (record.get("version") != dependency["version"]
                    or record.get("distribution") != dependency["distribution"]
                    or not isinstance(sources, dict) or not sources):
                raise ValueError("invalid pinned reference fingerprint")
            for path, value in sources.items():
                try:
                    _relative_path(path)
                except ValueError as error:
                    raise ValueError("invalid pinned reference source path") from error
                if not _valid_sha256(value):
                    raise ValueError("invalid pinned reference source fingerprint")
        elif dependency["kind"] == "external_artifact":
            if not _valid_sha256(record.get("sha256")):
                raise ValueError("invalid native extension fingerprint")
        elif dependency["tool"] == "python-runtime":
            if not record.get("implementation") or not record.get("version"):
                raise ValueError("missing Python runtime identity")
        elif not record.get("version"):
            raise ValueError(f"missing tool identity: {identifier}")
    if fingerprints.get("native_extension_sha256") != external.get(
        "native-extension", {}
    ).get("sha256"):
        raise ValueError(
            "native extension fingerprint does not match dependency record"
        )
    if external != _external_fingerprints(manifest, package, reference):
        raise ValueError("external fingerprints differ from current pinned identities")


def public_call(package, operation, text, options):
    if operation == "format":
        return package.format(text, **options)
    return package.parse(text)


def route_probe(package, operation, text, options, candidate):
    if operation == "format":
        return formatting.route_details(package, text, options)
    sources = []
    original_source = package._native_token_stream
    native_kernel = getattr(package._native, "group_cluster_candidate", None)
    calls = {"native": 0, "owned_fallback": 0}

    def capture(value, encoding):
        source = original_source(value, encoding)
        sources.append(source)
        return source

    def counted(*args):
        used = native_kernel(*args)
        calls["native" if used else "owned_fallback"] += 1
        return used

    package._native_token_stream = capture
    if native_kernel is not None and candidate == "kernel":
        package._native.group_cluster_candidate = counted
    try:
        package.parse(text)
    finally:
        package._native_token_stream = original_source
        if native_kernel is not None:
            package._native.group_cluster_candidate = native_kernel
    route = (sources[0].route_report() if sources else
             package._parse_route("parse", text, native_parse=False))
    route["grouping_kernel_calls"] = calls
    if calls["native"]:
        route["stages"]["grouping"] = (
            "native 14-pass expression/identifier cluster; other passes Python"
        )
    return route


def batch(call, loops, *, host_quality=False, gc_duration=False, perf_counters=None):
    host_before = host_state() if host_quality else None
    before = gc.get_stats()
    pauses = []
    collection_started = {}

    def observe_gc(phase, info):
        generation = info.get("generation", -1)
        if phase == "start":
            collection_started[generation] = time.perf_counter_ns()
        elif phase == "stop" and generation in collection_started:
            elapsed = time.perf_counter_ns() - collection_started.pop(generation)
            pauses.append(elapsed / 1e9)

    if gc_duration:
        gc.callbacks.append(observe_gc)
    if perf_counters is not None:
        perf_counters.start()
    cpu_started = time.process_time_ns()
    started = time.perf_counter_ns()
    result = None
    try:
        for _ in range(loops):
            result = call()
        wall_ns = time.perf_counter_ns() - started
        cpu_ns = time.process_time_ns() - cpu_started
    finally:
        counters = perf_counters.stop() if perf_counters is not None else None
        if gc_duration:
            gc.callbacks.remove(observe_gc)
    after = gc.get_stats()
    record = {
        "loops": loops,
        "wall_seconds": wall_ns / 1e9,
        "cpu_seconds": cpu_ns / 1e9,
        "per_call_seconds": wall_ns / 1e9 / loops,
        "cpu_over_wall": cpu_ns / wall_ns,
        "gc_collections": [end["collections"] - start["collections"]
                           for start, end in zip(before, after, strict=True)],
    }
    if gc_duration:
        record["gc_pause_seconds"] = pauses
    if counters is not None:
        record["perf_counters"] = counters
    if host_before is not None:
        host_after = host_state()
        record.update(
            host_before=host_before,
            host_after=host_after,
            sibling_busy=sibling_busy(host_before, host_after),
        )
    return result, record


def calibrate(call, batcher=batch):
    records = []
    loops = 1
    while True:
        gc.collect()
        result, record = batcher(call, loops)
        del result
        records.append(record)
        if record["wall_seconds"] >= MINIMUM_SECONDS * 2:
            break
        loops *= 2
    # Do not extrapolate a short, possibly pre-boost chunk into all seven values.
    # Two complete validation batches expose faster allocator/CPU warm states.
    for _ in range(2):
        gc.collect()
        result, record = batcher(call, loops)
        del result
        records.append(record)
    fastest = min(record["wall_seconds"] for record in records[-3:])
    selected = max(loops, math.ceil(loops * MINIMUM_SECONDS * 2 / fastest))
    return selected, records


def sibling_busy(before, after):
    """Return CPU10's non-idle fraction over the measured worker interval."""
    ticks = []
    for state in (before, after):
        line = next(
            line for line in state["cpu_counters"].splitlines()
            if line.startswith("cpu10 ")
        )
        ticks.append([int(value) for value in line.split()[1:9]])
    delta = [end - start for start, end in zip(*ticks, strict=True)]
    if min(delta) < 0:
        raise ValueError("invalid SMT sibling CPU counters")
    if sum(delta) == 0:
        return None
    return (sum(delta) - delta[3] - delta[4]) / sum(delta)


def host_state():
    paths = {
        "cpu_counters": Path("/proc/stat"),
        "thread_siblings": Path(
            "/sys/devices/system/cpu/cpu2/topology/thread_siblings_list"
        ),
        "frequency_khz": Path("/sys/devices/system/cpu/cpu2/cpufreq/scaling_cur_freq"),
        "governor": Path("/sys/devices/system/cpu/cpu2/cpufreq/scaling_governor"),
        "core_throttle_count": Path(
            "/sys/devices/system/cpu/cpu2/thermal_throttle/core_throttle_count"
        ),
    }
    result = {"monotonic_seconds": time.monotonic()}
    for label, path in paths.items():
        try:
            result[label] = path.read_text().strip()
        except OSError as error:
            result[label] = {"unavailable": str(error)}
    return result


def worker(args):
    import fast_sqlparse as package

    manifest, cases = grouping.load_inputs({args.case})
    shared, _ = formatting.read_manifest()
    text = cases[args.case]["sql"]
    operation = "format" if args.candidate == "format" else "parse"
    configure(package, args.candidate, args.backend)
    wheel_path = getattr(args, "wheel", None)
    wheel_sha256 = getattr(args, "wheel_sha256", None)
    audited_wheel = (
        verify_installed_wheel(wheel_path, wheel_sha256)
        if wheel_path is not None
        else None
    )
    host_quality = bool(getattr(args, "host_quality", False))
    gc_duration = bool(getattr(args, "gc_duration", False))
    counter_set = None
    if bool(getattr(args, "perf_counters", False)):
        from benchmarks.perf_counters import CounterSet

        counter_set = CounterSet()

    def call():
        return public_call(package, operation, text, shared["primary_options"])

    def batcher(callable_operation, loops):
        return batch(
            callable_operation, loops, host_quality=host_quality,
            gc_duration=gc_duration, perf_counters=counter_set,
        )

    actual = signature(call(), operation)
    if actual != args.expected:
        raise RuntimeError(f"reference preflight mismatch: {args.case}")
    routes = route_probe(
        package, operation, text, shared["primary_options"], args.candidate
    )
    if not gc.isenabled():
        raise RuntimeError("automatic cyclic GC must remain enabled")
    host_before = host_state()
    singles = []
    for _ in range(VALUES):
        result, record = batcher(call, 1)
        del result
        singles.append(record)
    deadline = time.perf_counter() + 2.0
    while time.perf_counter() < deadline:
        call()
    loops, calibration = calibrate(call, batcher)
    samples = []
    for _ in range(VALUES):
        collected = gc.collect()
        result, record = batcher(call, loops)
        if signature(result, operation) != args.expected:
            raise RuntimeError(f"timed result mismatch: {args.case}")
        del result
        record["pre_batch_collected"] = collected
        samples.append(record)
    return {
        "case": args.case, "backend": args.backend, "candidate": args.candidate,
        "protocol_version": PROTOCOL_VERSION,
        "family": cases[args.case]["spec"]["family"],
        "input_sha256": cases[args.case]["input_sha256"],
        "reference_output_sha256": args.expected, "route": routes,
        "gc_enabled": gc.isenabled(), "gc_thresholds": gc.get_threshold(),
        "single_call_diagnostic": singles, "calibration": calibration,
        "samples": samples,
        "median_seconds": statistics.median(s["per_call_seconds"] for s in samples),
        "median_cpu_over_wall": statistics.median(s["cpu_over_wall"] for s in samples),
        "minimum_batch_seconds": min(s["wall_seconds"] for s in samples),
        "extension_sha256": digest(Path(package._native.__file__)),
        "audited_wheel": audited_wheel,
        "host_quality": host_quality,
        "gc_duration_observed": gc_duration,
        "perf_counters_observed": counter_set is not None,
        "environment": formatting.environment(),
        "workload_manifest_sha256": digest(grouping.MANIFEST_PATH),
        "shared_workload_manifest_sha256": digest(formatting.MANIFEST_PATH),
        "profile_cases": manifest["profile_cases"],
        "host_before": host_before, "host_after": host_state(),
    }


def summarize(records):
    cases = {}
    families = {}
    for case, workers in records.items():
        medians = {name: data["median_seconds"] for name, data in workers.items()}
        ratio = medians["candidate"] / medians["owned"]
        control = medians["owned-control"] / medians["owned"]
        quality = all(data["median_cpu_over_wall"] >= 0.95
                      and data["minimum_batch_seconds"] >= MINIMUM_SECONDS
                      and data.get("host_quality_pass", True)
                      for data in workers.values())
        cases[case] = {"candidate_over_owned": ratio, "control_over_owned": control,
                       "worker_quality_pass": quality,
                       "control_stable": 1 / 1.10 <= control <= 1.10}
        family = workers["owned"]["family"]
        families.setdefault(family, []).append(ratio)
    return {
        "cases": cases,
        "families": {family: statistics.geometric_mean(values)
                     for family, values in families.items()},
        "quality_pass": all(data["worker_quality_pass"] and data["control_stable"]
                            for data in cases.values()),
    }


def fingerprints(package, reference, manifest, manifest_bytes, repository_hashes=None):
    repository_hashes = repository_hashes or repository_fingerprints(manifest)
    external = _external_fingerprints(manifest, package, reference)
    return {
        "dependency_manifest_sha256": digest_bytes(manifest_bytes),
        "repository_sha256": repository_hashes,
        "external": external,
        "native_extension_sha256": external["native-extension"]["sha256"],
        "source_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "build_profile": os.environ.get("FAST_SQLPARSE_BUILD_PROFILE", "unknown"),
        "reference_version": reference.__version__,
    }


def capture_protocol(args, package, reference, output):
    dependency_manifest, dependency_manifest_bytes = read_dependency_manifest()
    workload_manifest, _ = grouping.load_inputs()
    source_snapshots, repository_hashes = snapshot_dependencies(
        output, dependency_manifest, dependency_manifest_bytes
    )
    provenance = fingerprints(
        package, reference, dependency_manifest, dependency_manifest_bytes,
        repository_hashes,
    )
    if provenance["build_profile"] != "release":
        raise ValueError("explicitly build release and declare its profile")
    wheel_path = getattr(args, "wheel", None)
    audited_wheel = (
        verify_installed_wheel(wheel_path, getattr(args, "wheel_sha256", None))
        if wheel_path is not None
        else None
    )
    protocol = {
        "command": [sys.executable, "-m", "benchmarks.m3_controlled_timing",
                    *sys.argv[1:]],
        "run_id": args.run_id, "candidate": args.candidate, "pilot": args.pilot,
        "protocol_version": PROTOCOL_VERSION,
        "values": VALUES, "minimum_seconds": MINIMUM_SECONDS,
        "gc": "enabled during complete calls; collect outside each batch",
        "gc_thresholds": list(gc.get_threshold()),
        "case_ids": (
            list(PILOT_CASES) if args.pilot else workload_manifest["timing_cases"]
        ),
        "order": args.order,
        "fingerprints": provenance,
        "environment": formatting.environment(),
        "reference_version": reference.__version__,
        "dependency_inventory": dependency_manifest,
        "dependency_manifest_sha256": digest_bytes(dependency_manifest_bytes),
        "source_snapshots": source_snapshots,
        "build_environment": {
            name: os.environ.get(name)
            for name in (
                "RUSTFLAGS", "CARGO_BUILD_RUSTFLAGS", "CARGO_TARGET_DIR",
                "PYO3_PYTHON", "FAST_SQLPARSE_BUILD_PROFILE",
            )
        },
        "audited_wheel": audited_wheel,
        "host_quality": bool(getattr(args, "host_quality", False)),
    }
    validate_dependency_evidence(
        output, protocol, dependency_manifest, dependency_manifest_bytes
    )
    validate_external_fingerprints(
        protocol, dependency_manifest, package, reference
    )
    write_json(output / "protocol.json", protocol)
    return protocol, dependency_manifest, dependency_manifest_bytes


def run_worker_process(command, output, stem):
    """Retain each worker launch and its partial stdout/stderr before aggregation."""
    launch_path = output / f"{stem}.launch.json"
    stdout_path = output / f"{stem}.stdout.txt"
    stderr_path = output / f"{stem}.stderr.txt"
    write_json(launch_path, {"command": command})
    process = None
    failure = None
    returncode = None
    with stdout_path.open("x", encoding="utf-8") as stdout, stderr_path.open(
        "x", encoding="utf-8"
    ) as stderr:
        try:
            process = subprocess.Popen(
                command,
                cwd=ROOT,
                env=os.environ.copy(),
                text=True,
                stdout=stdout,
                stderr=stderr,
            )
            returncode = process.wait(timeout=900)
        except BaseException as error:
            failure = error
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
    stdout_text = stdout_path.read_text(encoding="utf-8")
    stderr_text = stderr_path.read_text(encoding="utf-8")
    if failure is not None:
        write_json(
            output / f"{stem}.failure.json",
            {
                "error": str(failure),
                "returncode": process.returncode if process else None,
            },
        )
        raise failure
    write_json(
        output / f"{stem}.result.json",
        {
            "returncode": returncode,
            "stdout_sha256": digest_bytes(stdout_text.encode("utf-8")),
            "stderr_sha256": digest_bytes(stderr_text.encode("utf-8")),
        },
    )
    if returncode:
        raise subprocess.CalledProcessError(
            returncode, command, stdout_text, stderr_text
        )
    return stdout_text


def capture(args):
    import sqlparse

    import fast_sqlparse as package

    wheel_path = getattr(args, "wheel", None)
    audited_wheel = (
        verify_installed_wheel(wheel_path, getattr(args, "wheel_sha256", None))
        if wheel_path is not None
        else None
    )

    if sorted(os.sched_getaffinity(0)) != [2]:
        raise ValueError("the predeclared protocol requires CPU 2 affinity")
    output = args.output_dir.resolve()
    output.mkdir(parents=True)
    print(f"Capturing controlled timing: {output}", flush=True)
    protocol, dependency_manifest, dependency_manifest_bytes = capture_protocol(
        args, package, sqlparse, output
    )
    _manifest, cases = grouping.load_inputs()
    shared, _ = formatting.read_manifest()
    case_ids = protocol["case_ids"]
    operation = "format" if args.candidate == "format" else "parse"
    records = {}
    report = {"completed": False, "protocol": protocol, "workers": records,
              "reference_outputs": {}}
    modes = (("owned", "candidate", "owned-control") if args.order == "forward"
             else ("owned-control", "candidate", "owned"))
    try:
        for case_id in case_ids:
            case = cases[case_id]
            expected = signature(public_call(sqlparse, operation, case["sql"],
                                              shared["primary_options"]), operation)
            report["reference_outputs"][case_id] = expected
            records[case_id] = {}
            for backend in modes:
                command = [sys.executable, "-m", "benchmarks.m3_controlled_timing",
                           "--worker", "--case", case_id, "--candidate", args.candidate,
                           "--backend", backend, "--expected", expected]
                if wheel_path is not None:
                    command.extend([
                        "--wheel", str(wheel_path),
                        "--wheel-sha256", audited_wheel["wheel"]["sha256"],
                    ])
                if getattr(args, "host_quality", False):
                    command.append("--host-quality")
                worker_output = run_worker_process(
                    command, output, f"{case_id}-{backend}"
                )
                data = json.loads(worker_output)
                if (data["extension_sha256"]
                        != protocol["fingerprints"]["native_extension_sha256"]):
                    raise ValueError("worker extension differs from parent build")
                if data.get("audited_wheel") != protocol["audited_wheel"]:
                    raise ValueError("worker differs from the audited release wheel")
                records[case_id][backend] = data
                print(f"{case_id} {backend}: {data['median_seconds']:.6f}s", flush=True)
        current_inventory, current_inventory_bytes = read_dependency_manifest()
        current_wheel = (
            verify_installed_wheel(
                wheel_path, audited_wheel["wheel"]["sha256"]
            )
            if wheel_path is not None
            else None
        )
        if (current_inventory != dependency_manifest
                or current_inventory_bytes != dependency_manifest_bytes
                or current_wheel != protocol["audited_wheel"]
                or fingerprints(
                    package, sqlparse, current_inventory, current_inventory_bytes
                ) != protocol["fingerprints"]):
            raise ValueError("source/build changed while workers were running")
        report["summary"] = summarize(records)
        report["completed"] = True
    finally:
        write_json(output / "report.json", report)
    print(json.dumps(report["summary"], indent=2))


def validate_worker(data, protocol, case, expected, backend):
    if (data["backend"] != backend or data["candidate"] != protocol["candidate"]
            or data["protocol_version"] != PROTOCOL_VERSION
            or data["case"] != case["spec"]["id"]
            or data["input_sha256"] != case["input_sha256"]
            or data["family"] != case["spec"]["family"]
            or data["reference_output_sha256"] != expected):
        raise ValueError("worker workload/backend/reference mismatch")
    if (data["extension_sha256"] != protocol["fingerprints"]["native_extension_sha256"]
            or data["environment"]["cpu_affinity"] != [2] or not data["gc_enabled"]
            or data["gc_thresholds"] != protocol["gc_thresholds"]):
        raise ValueError("worker build, affinity or GC differs from the protocol")
    audited_wheel = protocol.get("audited_wheel")
    if data.get("audited_wheel") != audited_wheel:
        raise ValueError("worker did not use the protocol's audited release wheel")
    if protocol.get("host_quality"):
        host_quality_pass = True
        for sample in data["samples"]:
            value = sample.get("sibling_busy")
            if not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError("worker has no valid SMT sibling quality sample")
            host_quality_pass &= value <= 0.05
            for label in ("host_before", "host_after"):
                host = sample.get(label, {})
                if host.get("thread_siblings") != "2,10":
                    raise ValueError("worker SMT topology differs from the protocol")
                try:
                    frequency = int(host["frequency_khz"])
                except (KeyError, TypeError, ValueError) as error:
                    raise ValueError(
                        "worker frequency observation is missing"
                    ) from error
                if frequency <= 0:
                    raise ValueError("worker frequency observation is invalid")
                try:
                    throttle_count = int(host["core_throttle_count"])
                except (KeyError, TypeError, ValueError) as error:
                    raise ValueError(
                        "worker throttle observation is missing"
                    ) from error
                if throttle_count < 0:
                    raise ValueError("worker throttle observation is invalid")
        data = {**data, "host_quality_pass": host_quality_pass}
    else:
        data = {**data, "host_quality_pass": True}
    workload_manifests = (
        ("workload_manifest_sha256", grouping.MANIFEST_PATH),
        ("shared_workload_manifest_sha256", formatting.MANIFEST_PATH),
    )
    for field, path in workload_manifests:
        key = f"workload-definitions:{path.relative_to(ROOT).as_posix()}"
        if data.get(field) != protocol["fingerprints"]["repository_sha256"].get(key):
            raise ValueError(
                "worker workload manifest differs from dependency provenance"
            )
    samples = data["samples"]
    if len(samples) != VALUES:
        raise ValueError("incomplete timing sample set")
    for sample in samples:
        if (not isinstance(sample["loops"], int) or sample["loops"] < 1
                or not math.isfinite(sample["wall_seconds"])
                or sample["wall_seconds"] <= 0
                or not math.isfinite(sample["cpu_seconds"])
                or sample["cpu_seconds"] <= 0):
            raise ValueError("invalid complete-call timing sample")
        collections = sample["gc_collections"]
        if (len(collections) != 3
                or any(not isinstance(count, int) or count < 0
                       for count in collections)):
            raise ValueError("missing or invalid cyclic-GC collection observations")
        if not math.isclose(sample["per_call_seconds"],
                            sample["wall_seconds"] / sample["loops"]):
            raise ValueError("per-call normalization differs from raw measurements")
    normalized = dict(data)
    normalized["median_seconds"] = statistics.median(
        sample["wall_seconds"] / sample["loops"] for sample in samples
    )
    normalized["median_cpu_over_wall"] = statistics.median(
        sample["cpu_seconds"] / sample["wall_seconds"] for sample in samples
    )
    normalized["minimum_batch_seconds"] = min(s["wall_seconds"] for s in samples)
    return normalized


def decision(directories, candidate):
    import sqlparse

    import fast_sqlparse as package

    reports = [json.loads((path / "report.json").read_text()) for path in directories]
    dependency_manifest, dependency_manifest_bytes = read_dependency_manifest()
    manifest, _ = grouping.load_inputs(set())
    _, cases = grouping.load_inputs(set(manifest["timing_cases"]))
    summaries = []
    for directory, report in zip(directories, reports, strict=True):
        protocol = report["protocol"]
        audited_wheel = protocol.get("audited_wheel")
        if audited_wheel is not None:
            wheel_path = Path(audited_wheel["wheel"]["path"])
            actual = verify_installed_wheel(
                wheel_path, audited_wheel["wheel"]["sha256"]
            )
            if actual != audited_wheel:
                raise ValueError("decision runtime differs from the audited wheel")
        validate_dependency_evidence(
            directory, protocol, dependency_manifest, dependency_manifest_bytes
        )
        validate_external_fingerprints(
            protocol, dependency_manifest, package, sqlparse
        )
        if (not report.get("completed") or protocol.get("pilot")
                or protocol["protocol_version"] != PROTOCOL_VERSION
                or protocol["case_ids"] != manifest["timing_cases"]
                or protocol["candidate"] != candidate
                or protocol["values"] != VALUES
                or protocol["minimum_seconds"] != MINIMUM_SECONDS
                or protocol["reference_version"] != "0.6.1"
                or protocol["fingerprints"].get("build_profile") != "release"
                or protocol["environment"]["cpu_affinity"] != [2]):
            raise ValueError("report does not implement the complete declared protocol")
        if protocol.get("host_quality") and not protocol.get("audited_wheel"):
            raise ValueError(
                "host-isolated formatter capture requires an audited wheel"
            )
        if set(report["workers"]) != set(manifest["timing_cases"]):
            raise ValueError("report omits frozen workload cases")
        if set(report["reference_outputs"]) != set(manifest["timing_cases"]):
            raise ValueError("reference outputs differ from frozen workload cases")
        normalized = {}
        for case_id, workers in report["workers"].items():
            if set(workers) != {"owned", "candidate", "owned-control"}:
                raise ValueError("report omits an independent owned control")
            normalized[case_id] = {
                backend: validate_worker(data, protocol, cases[case_id],
                                         report["reference_outputs"][case_id], backend)
                for backend, data in workers.items()
            }
            for backend, worker_data in workers.items():
                route = worker_data["route"]
                if candidate == "format":
                    allowed = ({"native", "hybrid", "owned"}
                               if backend == "candidate" else {"owned"})
                    if route["backend"] not in allowed:
                        raise ValueError("format route contradicts backend selection")
                elif (backend != "candidate"
                      and route["grouping_kernel_calls"]["native"]):
                    raise ValueError("owned grouping control executed the candidate")
                if candidate == "pipeline":
                    segments = route.get("statements", {}).get("native_segmented", 0)
                    if ((backend == "candidate" and segments < 1)
                            or (backend != "candidate" and segments)):
                        raise ValueError("pipeline route lacks native segmentation")
        for family in manifest["success_families"]:
            members = [report["workers"][case_id]["candidate"]["route"]
                       for case_id in manifest["success_families"][family]]
            if candidate == "format":
                native = any(route["backend"] == "native" for route in members)
            elif candidate == "kernel":
                native = any(route["grouping_kernel_calls"]["native"] > 0
                             for route in members)
            elif candidate == "pipeline":
                native = any(route["tokens"]["native"] > 0
                             and route["statements"]["native_segmented"] > 0
                             for route in members)
            else:
                native = any(route["tokens"]["native"] > 0 for route in members)
            if not native:
                raise ValueError(f"no native processing in success family: {family}")
        summaries.append(summarize(normalized))
    if reports[0]["reference_outputs"] != reports[1]["reference_outputs"]:
        raise ValueError("independent runs differ in reference outputs")
    first, second = (report["protocol"] for report in reports)
    if (first["fingerprints"] != second["fingerprints"]
            or first.get("audited_wheel") != second.get("audited_wheel")
            or first.get("host_quality") != second.get("host_quality")
            or first.get("build_environment") != second.get("build_environment")
            or any(first["environment"].get(name) != second["environment"].get(name)
                   for name in ("python", "platform", "machine", "processor"))
            or first["run_id"] == second["run_id"]
            or (first["order"], second["order"]) != ("forward", "reverse")):
        raise ValueError("independent runs differ in provenance or comparison protocol")
    numerical = all(
        summary["families"][family] <= 0.80
        for summary in summaries for family in manifest["success_families"]
    ) and all(data["candidate_over_owned"] <= 1.10
              for summary in summaries for data in summary["cases"].values())
    quality = all(summary["quality_pass"] for summary in summaries)
    return {
        "candidate": candidate, "summaries": summaries,
        "reports": {str(path / "report.json"): digest(path / "report.json")
                    for path in directories},
        "numerical_pass": numerical, "quality_pass": quality,
        "outcome": ("inconclusive" if not quality else
                    "timing-go" if numerical else "no-go"),
        "limitation": (
            "Timing only; compatibility, meaningful RSS and artifacts remain required."
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--run-id")
    parser.add_argument(
        "--candidate", choices=("format", "cursor", "kernel", "pipeline"), required=True
    )
    parser.add_argument("--order", choices=("forward", "reverse"), default="forward")
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--case")
    parser.add_argument("--backend", choices=("owned", "candidate", "owned-control"))
    parser.add_argument("--expected")
    parser.add_argument("--decide", nargs=2, type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--wheel", type=Path)
    parser.add_argument("--wheel-sha256")
    parser.add_argument("--host-quality", action="store_true")
    parser.add_argument("--gc-duration", action="store_true")
    parser.add_argument("--perf-counters", action="store_true")
    args = parser.parse_args()
    if args.decide:
        args.output = args.output or new_output_path(
            f"m3-{args.candidate}-decision", ".json"
        )
        write_json(args.output, decision(args.decide, args.candidate))
    elif args.worker:
        if not all((args.case, args.backend, args.expected)):
            parser.error("worker requires case, backend and reference output hash")
        if args.wheel_sha256 and not args.wheel:
            parser.error("--wheel-sha256 requires --wheel")
        print(json.dumps(worker(args)))
    else:
        if not args.run_id:
            parser.error("capture requires a run ID")
        args.output_dir = args.output_dir or new_output_path(
            f"m3-controlled-{args.candidate}"
        )
        capture(args)


if __name__ == "__main__":
    main()
