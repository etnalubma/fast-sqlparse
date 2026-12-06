"""Controlled decisions reject missing controls, disabled GC and host drift."""

import json
import subprocess
import sys
from types import SimpleNamespace

import pytest

from benchmarks import m3_controlled_timing as timing


def reports(
    tmp_path,
    *,
    control_ratio=1.0,
    dependency_manifest=None,
    dependency_manifest_bytes=None,
):
    import sqlparse

    import fast_sqlparse

    manifest, _ = timing.grouping.load_inputs(set())
    _, cases = timing.grouping.load_inputs(set(manifest["timing_cases"]))
    if dependency_manifest is None:
        dependency_manifest, dependency_manifest_bytes = (
            timing.read_dependency_manifest()
        )
    directories = []
    for index, order in enumerate(("forward", "reverse")):
        directory = tmp_path / str(index)
        directory.mkdir()
        snapshots, repository_hashes = timing.snapshot_dependencies(
            directory, dependency_manifest, dependency_manifest_bytes
        )
        fingerprints = timing.fingerprints(
            fast_sqlparse,
            sqlparse,
            dependency_manifest,
            dependency_manifest_bytes,
            repository_hashes,
        )
        workload_key = (
            "workload-definitions:"
            "benchmarks/m3-c-grouping-workloads-20261117.json"
        )
        shared_workload_key = (
            "workload-definitions:"
            "benchmarks/m3-b-formatting-workloads-20261114.json"
        )
        workers = {}
        for case_id, case in cases.items():
            workers[case_id] = {}
            for backend in ("owned", "candidate", "owned-control"):
                duration = 0.375 if backend == "candidate" else 0.5
                if backend == "owned-control":
                    duration *= control_ratio
                workers[case_id][backend] = {
                    "case": case_id, "candidate": "format", "backend": backend,
                    "protocol_version": timing.PROTOCOL_VERSION,
                    "family": case["spec"]["family"],
                    "input_sha256": case["input_sha256"],
                    "reference_output_sha256": "expected",
                    "extension_sha256": fingerprints["native_extension_sha256"],
                    "workload_manifest_sha256":
                        fingerprints["repository_sha256"][workload_key],
                    "shared_workload_manifest_sha256":
                        fingerprints["repository_sha256"][shared_workload_key],
                    "gc_enabled": True,
                    "environment": {"cpu_affinity": [2]},
                    "route": {
                        "backend": "native" if backend == "candidate" else "owned"
                    },
                    "gc_thresholds": [700, 10, 10],
                    "samples": [{"loops": 1, "wall_seconds": duration,
                                 "cpu_seconds": duration, "per_call_seconds": duration,
                                 "gc_collections": [0, 0, 0]}
                                for _ in range(7)],
                }
        data = {
            "completed": True,
            "protocol": {
                "pilot": False, "candidate": "format", "run_id": str(index),
                "protocol_version": timing.PROTOCOL_VERSION,
                "order": order, "case_ids": manifest["timing_cases"],
                "values": 7, "minimum_seconds": 0.25, "reference_version": "0.6.1",
                "environment": {"cpu_affinity": [2]},
                "gc_thresholds": [700, 10, 10],
                "fingerprints": {**fingerprints, "build_profile": "release"},
                "build_environment": {},
                "dependency_inventory": dependency_manifest,
                "dependency_manifest_sha256": timing.digest_bytes(
                    dependency_manifest_bytes
                ),
                "source_snapshots": snapshots,
            },
            "reference_outputs": dict.fromkeys(cases, "expected"),
            "workers": workers,
        }
        (directory / "report.json").write_text(json.dumps(data))
        directories.append(directory)
    return directories


def test_stable_complete_evidence_can_pass_timing_only(tmp_path):
    decision = timing.decision(reports(tmp_path), "format")
    assert decision["outcome"] == "timing-go"
    assert decision["quality_pass"] and decision["numerical_pass"]


@pytest.mark.parametrize("invalid", [None, "scanning-only", "native-control"])
def test_pipeline_decision_requires_native_segmentation(tmp_path, invalid):
    directories = reports(tmp_path)
    for directory in directories:
        path = directory / "report.json"
        report = json.loads(path.read_text())
        report["protocol"]["candidate"] = "pipeline"
        for workers in report["workers"].values():
            for backend, data in workers.items():
                data["candidate"] = "pipeline"
                native = backend == "candidate"
                segments = int(native)
                if invalid == "scanning-only":
                    segments = 0
                elif invalid == "native-control":
                    segments = 1
                data["route"] = {
                    "tokens": {"native": int(native), "owned": int(not native)},
                    "statements": {"native_segmented": segments},
                    "grouping_kernel_calls": {"native": 0},
                }
        path.write_text(json.dumps(report))
    if invalid:
        with pytest.raises(ValueError, match="native segmentation"):
            timing.decision(directories, "pipeline")
    else:
        assert timing.decision(directories, "pipeline")["outcome"] == "timing-go"


def test_drifting_unchanged_control_prevents_timing_go(tmp_path):
    decision = timing.decision(reports(tmp_path, control_ratio=1.2), "format")
    assert decision["numerical_pass"]
    assert not decision["quality_pass"]
    assert decision["outcome"] == "inconclusive"


@pytest.mark.parametrize(
    "alteration", ["gc", "control", "normalization", "native_route"]
)
def test_incomplete_or_invalid_evidence_cannot_pass(tmp_path, alteration):
    directories = reports(tmp_path)
    path = directories[0] / "report.json"
    report = json.loads(path.read_text())
    workers = report["workers"]
    first = next(iter(workers.values()))
    if alteration == "gc":
        first["candidate"]["gc_enabled"] = False
    elif alteration == "control":
        first.pop("owned-control")
    elif alteration == "normalization":
        first["candidate"]["samples"][0]["loops"] = 2
    else:
        for group in workers.values():
            group["candidate"]["route"]["backend"] = "owned"
    path.write_text(json.dumps(report))
    with pytest.raises(ValueError):
        timing.decision(directories, "format")


def test_cpu_wait_warning_prevents_go_without_hiding_numeric_gain(tmp_path):
    directories = reports(tmp_path)
    path = directories[1] / "report.json"
    report = json.loads(path.read_text())
    first = next(iter(report["workers"].values()))
    for sample in first["candidate"]["samples"]:
        sample["cpu_seconds"] = sample["wall_seconds"] * 0.9448
    path.write_text(json.dumps(report))
    result = timing.decision(directories, "format")
    assert result["numerical_pass"]
    assert not result["quality_pass"]
    assert result["outcome"] == "inconclusive"


def test_smt_sibling_activity_remains_a_host_quality_gate():
    _manifest, cases = timing.grouping.load_inputs({"short_query"})
    case = cases["short_query"]
    dependencies, _raw = timing.read_dependency_manifest()
    repository = timing.repository_fingerprints(dependencies)
    shared_key = (
        "workload-definitions:benchmarks/m3-b-formatting-workloads-20261114.json"
    )
    grouping_key = (
        "workload-definitions:benchmarks/m3-c-grouping-workloads-20261117.json"
    )
    protocol = {
        "candidate": "format",
        "protocol_version": timing.PROTOCOL_VERSION,
        "audited_wheel": None,
        "host_quality": True,
        "fingerprints": {
            "native_extension_sha256": "extension",
            "repository_sha256": repository,
        },
        "gc_thresholds": [700, 10, 10],
    }
    host = {
        "thread_siblings": "2,10",
        "frequency_khz": "2000000",
        "core_throttle_count": "0",
    }
    worker = {
        "case": "short_query",
        "backend": "owned",
        "candidate": "format",
        "protocol_version": timing.PROTOCOL_VERSION,
        "family": case["spec"]["family"],
        "input_sha256": case["input_sha256"],
        "reference_output_sha256": "output",
        "extension_sha256": "extension",
        "workload_manifest_sha256": repository[grouping_key],
        "shared_workload_manifest_sha256": repository[shared_key],
        "environment": {"cpu_affinity": [2]},
        "gc_enabled": True,
        "gc_thresholds": [700, 10, 10],
        "route": {"backend": "owned"},
        "samples": [
            {
                "loops": 1,
                "wall_seconds": 0.3,
                "cpu_seconds": 0.3,
                "per_call_seconds": 0.3,
                "gc_collections": [0, 0, 0],
                "sibling_busy": 0.06,
                "host_before": host,
                "host_after": host,
            }
            for _ in range(timing.VALUES)
        ],
    }

    normalized = timing.validate_worker(worker, protocol, case, "output", "owned")

    assert normalized["host_quality_pass"] is False


def test_failed_worker_retains_launch_and_partial_stdout_stderr(tmp_path):
    command = [
        sys.executable,
        "-c",
        "import sys; print('partial stdout'); "
        "print('partial stderr', file=sys.stderr); raise SystemExit(7)",
    ]
    with pytest.raises(subprocess.CalledProcessError) as error:
        timing.run_worker_process(command, tmp_path, "case-owned")

    assert error.value.returncode == 7
    launch = json.loads((tmp_path / "case-owned.launch.json").read_text())
    assert launch["command"] == command
    assert "partial stdout" in (tmp_path / "case-owned.stdout.txt").read_text()
    assert "partial stderr" in (tmp_path / "case-owned.stderr.txt").read_text()
    result = json.loads((tmp_path / "case-owned.result.json").read_text())
    assert result["returncode"] == 7
    assert not (tmp_path / "case-owned.failure.json").exists()


def test_changed_measured_source_snapshot_is_rejected(tmp_path):
    directories = reports(tmp_path)
    path = directories[0] / "report.json"
    report = json.loads(path.read_text())
    snapshot = report["protocol"]["source_snapshots"][
        "structural-comparator:benchmarks/tree_comparison.py"
    ]
    (directories[0] / snapshot["path"]).write_text("changed source")
    with pytest.raises(ValueError, match="dependency snapshot"):
        timing.decision(directories, "format")


def test_paired_runs_require_identical_reference_outputs(tmp_path):
    directories = reports(tmp_path)
    path = directories[1] / "report.json"
    report = json.loads(path.read_text())
    case_id = next(iter(report["workers"]))
    report["reference_outputs"][case_id] = "different reference result"
    for worker in report["workers"][case_id].values():
        worker["reference_output_sha256"] = report["reference_outputs"][case_id]
    path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="reference outputs"):
        timing.decision(directories, "format")


@pytest.mark.parametrize("alteration", ["fingerprint", "snapshot", "digest"])
def test_missing_or_inconsistent_comparator_provenance_is_rejected(
    tmp_path, alteration
):
    directories = reports(tmp_path)
    path = directories[0] / "report.json"
    report = json.loads(path.read_text())
    protocol = report["protocol"]
    key = "structural-comparator:benchmarks/tree_comparison.py"
    if alteration == "fingerprint":
        protocol["fingerprints"]["repository_sha256"].pop(key)
    elif alteration == "snapshot":
        protocol["source_snapshots"].pop(key)
    else:
        protocol["fingerprints"]["repository_sha256"][key] = "0" * 64
    path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="dependency"):
        timing.decision(directories, "format")


def test_manifest_snapshots_and_fingerprints_the_structural_comparator(tmp_path):
    manifest, manifest_bytes = timing.read_dependency_manifest()
    snapshots, fingerprints = timing.snapshot_dependencies(
        tmp_path, manifest, manifest_bytes
    )
    dependency = next(
        item for item in manifest["dependencies"]
        if item["id"] == "structural-comparator"
    )
    path = dependency["paths"][0]
    key = f"{dependency['id']}:{path}"
    snapshot = snapshots[key]
    assert fingerprints[key] == timing.digest(timing.ROOT / path)
    assert snapshot["sha256"] == fingerprints[key]
    assert (tmp_path / snapshot["path"]).read_bytes() == (
        timing.ROOT / path
    ).read_bytes()


def test_capture_protocol_records_manifest_evidence_without_timing(
    tmp_path, monkeypatch
):
    import sqlparse

    import fast_sqlparse

    monkeypatch.setenv("FAST_SQLPARSE_BUILD_PROFILE", "release")
    args = SimpleNamespace(
        run_id="bounded-capture-test",
        candidate="kernel",
        pilot=True,
        order="forward",
    )
    protocol, manifest, manifest_bytes = timing.capture_protocol(
        args, fast_sqlparse, sqlparse, tmp_path
    )
    recorded = json.loads((tmp_path / "protocol.json").read_text())
    comparator_key = "structural-comparator:benchmarks/tree_comparison.py"
    assert recorded == json.loads(json.dumps(protocol))
    assert protocol["protocol_version"] == timing.PROTOCOL_VERSION
    assert protocol["case_ids"] == list(timing.PILOT_CASES)
    assert comparator_key in protocol["fingerprints"]["repository_sha256"]
    timing.validate_dependency_evidence(
        tmp_path, protocol, manifest, manifest_bytes
    )


def test_newly_declared_dependency_is_fingerprinted_and_snapshot_verified(tmp_path):
    root = tmp_path / "checkout"
    manifest_path = root / timing.DEPENDENCY_MANIFEST_RELATIVE
    helper = root / "benchmarks/new_helper.py"
    helper.parent.mkdir(parents=True)
    helper.write_text("first helper")
    manifest = {
        "schema_version": 1,
        "protocol_version": timing.PROTOCOL_VERSION,
        "dependencies": [
            {"id": "new-helper", "kind": "repo_files",
             "paths": ["benchmarks/new_helper.py"]}
        ],
    }
    manifest_bytes = json.dumps(manifest, sort_keys=True).encode()
    manifest_path.write_bytes(manifest_bytes)
    first = tmp_path / "first"
    first.mkdir()
    snapshots, fingerprints = timing.snapshot_dependencies(
        first, manifest, manifest_bytes, root
    )
    key = "new-helper:benchmarks/new_helper.py"
    protocol = {
        "protocol_version": timing.PROTOCOL_VERSION,
        "dependency_inventory": manifest,
        "dependency_manifest_sha256": timing.digest_bytes(manifest_bytes),
        "fingerprints": {
            "dependency_manifest_sha256": timing.digest_bytes(manifest_bytes),
            "repository_sha256": fingerprints,
        },
        "source_snapshots": snapshots,
    }
    timing.validate_dependency_evidence(
        first, protocol, manifest, manifest_bytes, root
    )
    missing_snapshot = {
        **protocol,
        "source_snapshots": {
            name: value for name, value in snapshots.items() if name != key
        },
    }
    with pytest.raises(ValueError, match="dependency snapshots"):
        timing.validate_dependency_evidence(
            first, missing_snapshot, manifest, manifest_bytes, root
        )
    missing_fingerprint = {
        **protocol,
        "fingerprints": {
            **protocol["fingerprints"],
            "repository_sha256": {},
        },
    }
    with pytest.raises(ValueError, match="dependency fingerprints"):
        timing.validate_dependency_evidence(
            first, missing_fingerprint, manifest, manifest_bytes, root
        )

    helper.write_text("changed helper")
    second = tmp_path / "second"
    second.mkdir()
    _new_snapshots, changed_fingerprints = timing.snapshot_dependencies(
        second, manifest, manifest_bytes, root
    )
    assert changed_fingerprints[key] != fingerprints[key]
    (first / snapshots[key]["path"]).write_text("altered evidence")
    with pytest.raises(ValueError, match="dependency snapshot"):
        timing.validate_dependency_evidence(
            first, protocol, manifest, manifest_bytes, root
        )


@pytest.mark.parametrize("alteration", ["fingerprint", "snapshot", "bytes"])
def test_decision_enforces_evidence_for_a_newly_declared_dependency(
    tmp_path, monkeypatch, alteration
):
    inventory, _ = timing.read_dependency_manifest()
    inventory = json.loads(json.dumps(inventory))
    inventory["dependencies"].append(
        {
            "id": "newly-declared-helper",
            "kind": "repo_files",
            "paths": ["docs/evidence-access.md"],
        }
    )
    manifest_bytes = (json.dumps(inventory, indent=2) + "\n").encode()
    directories = reports(
        tmp_path,
        dependency_manifest=inventory,
        dependency_manifest_bytes=manifest_bytes,
    )
    monkeypatch.setattr(
        timing, "read_dependency_manifest", lambda: (inventory, manifest_bytes)
    )
    assert timing.decision(directories, "format")["outcome"] == "timing-go"

    report_path = directories[0] / "report.json"
    report = json.loads(report_path.read_text())
    key = "newly-declared-helper:docs/evidence-access.md"
    if alteration == "fingerprint":
        report["protocol"]["fingerprints"]["repository_sha256"].pop(key)
        expected_error = "dependency fingerprints"
    elif alteration == "snapshot":
        report["protocol"]["source_snapshots"].pop(key)
        expected_error = "dependency snapshots"
    else:
        snapshot = report["protocol"]["source_snapshots"][key]
        (directories[0] / snapshot["path"]).write_text("altered evidence")
        expected_error = "dependency snapshot"
    report_path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match=expected_error):
        timing.decision(directories, "format")


def test_protocol_v3_evidence_remains_historical_and_is_rejected(tmp_path):
    directories = reports(tmp_path)
    path = directories[0] / "report.json"
    report = json.loads(path.read_text())
    report["protocol"]["protocol_version"] = 3
    path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="unsupported controlled timing protocol"):
        timing.decision(directories, "format")


@pytest.mark.parametrize("identity", ["reference-source", "maturin-version"])
def test_paired_external_fingerprints_must_match_pinned_identities(
    tmp_path, identity
):
    directories = reports(tmp_path)
    for directory in directories:
        path = directory / "report.json"
        report = json.loads(path.read_text())
        external = report["protocol"]["fingerprints"]["external"]
        if identity == "reference-source":
            sources = external["reference-sqlparse"]["source_sha256"]
            sources[next(iter(sources))] = "0" * 64
        else:
            external["maturin"]["version"] = "maturin 0.0.0"
        path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="external fingerprints"):
        timing.decision(directories, "format")
