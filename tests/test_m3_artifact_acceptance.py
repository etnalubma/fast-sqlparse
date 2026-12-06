"""Offline protocol lifecycle, attempt accounting, and cleanup regressions."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path

import pytest

from benchmarks import (
    m3_artifact_acceptance as acceptance,
    m3_controlled_timing as timing,
)
from benchmarks.evidence_capture import digest

ROOT = Path(__file__).resolve().parents[1]


def formatter_comparisons(manifest: dict) -> list[dict]:
    families = {case["id"]: case["family"] for case in manifest["cases"]}
    native_families = {"multi_statement", "wide_statement"}
    return [
        {
            "case": case_id,
            "route": {
                "backend": "native"
                if families[case_id] in native_families
                else "owned"
            },
        }
        for bundle in manifest["bundles"].values()
        for case_id in bundle["cases"]
    ]


def audited_matrix(tmp_path: Path, wheel: Path) -> Path:
    versions = []
    evidence = {}
    package_files = {
        "fast_sqlparse/__init__.py": b"wheel package source",
        "fast_sqlparse/_native.cpython-313.so": b"wheel native extension",
        "fast_sqlparse/py.typed": b"",
    }
    with zipfile.ZipFile(wheel, "w") as archive:
        for name, value in package_files.items():
            archive.writestr(name, value)
    versions_names = acceptance.INSTALLED_MATRIX_VERSIONS
    runtime_version = f"{sys.version_info.major}.{sys.version_info.minor}"
    for version in versions_names:
        tag = version.replace(".", "")
        if version == runtime_version:
            version_wheel = wheel
        else:
            version_wheel = tmp_path / f"other-cp{tag}.whl"
            version_wheel.write_bytes(f"wheel-{version}".encode())
        wheel_hash = digest(version_wheel)
        installed_files = {
            name: acceptance.sha256_bytes(value)
            for name, value in package_files.items()
        }
        entry = {
            "version": version,
            "wheel": str(version_wheel),
            "wheel_sha256": wheel_hash,
            "pytest": {"selected": 3, "outcomes": {"passed": 3}},
            "independent_hook": "actual native hook receipt retained",
        }
        for mode in ("no-upstream", "coexistence"):
            receipt_path = tmp_path / f"activation-{tag}-{mode}.json"
            receipt = {
                "wheel_sha256": wheel_hash,
                "installed_files": installed_files,
                "public": {"native_public_calls": 1, "route": "native"},
                "cli": [
                    {"binding_calls": 1, "native_results": 1},
                    {"binding_calls": 1, "native_results": 1},
                ],
                "customization": {
                    "lexer_isolation": True,
                    "filter_lifecycle": True,
                    "right_margin": "preserved",
                },
            }
            receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
            entry[mode] = {
                "activation_receipt": receipt_path.name,
                "sha256": digest(receipt_path),
            }
            evidence[receipt_path.name] = digest(receipt_path)
        strict_path = tmp_path / f"strict-{tag}.json"
        strict_path.write_text(
            json.dumps({
                "native_acceptance": "passed",
                "batch_summary": {"native": 12},
            }),
            encoding="utf-8",
        )
        evidence[strict_path.name] = digest(strict_path)
        hook_log = tmp_path / f"hook-{tag}.txt"
        hook_log.write_text(
            "NATIVE_HOOK_RECEIPT "
            + json.dumps({
                "binding_calls": 1,
                "native_results": 1,
                "package": f"/tmp/cp{tag}/site-packages/fast_sqlparse/__init__.py",
                "extension": f"/tmp/cp{tag}/site-packages/fast_sqlparse/_native.so",
            })
            + "\n",
            encoding="utf-8",
        )
        evidence[hook_log.name] = digest(hook_log)
        entry["_hook_command"] = [
            "python",
            "scripts/probe_independent_hook.py",
            str(version_wheel),
        ]
        entry["_hook_log"] = hook_log.name
        versions.append(entry)
    steps = [
        {
            "command": entry.pop("_hook_command"),
            "exit_code": 0,
            "log": entry.pop("_hook_log"),
        }
        for entry in versions
    ]
    matrix = {
        "completed": True,
        "platform": "Linux-x86_64",
        "source_sha256": {"README.md": digest(ROOT / "README.md")},
        "evidence_sha256": evidence,
        "versions": versions,
        "steps": steps,
    }
    matrix_path = tmp_path / "matrix.json"
    matrix_path.write_text(json.dumps(matrix), encoding="utf-8")
    return matrix_path


def prepared_run(tmp_path: Path) -> dict:
    root = tmp_path / "checkout"
    benchmark_dir = root / "benchmarks"
    benchmark_dir.mkdir(parents=True)
    helper = benchmark_dir / "helper.py"
    helper.write_text("VALUE = 1\n", encoding="utf-8")
    dependency_manifest = {
        "schema_version": 1,
        "protocol_version": timing.PROTOCOL_VERSION,
        "dependencies": [
            {
                "id": "offline-helper",
                "kind": "repo_files",
                "paths": ["benchmarks/helper.py"],
            }
        ],
    }
    manifest_path = root / timing.DEPENDENCY_MANIFEST_RELATIVE
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_bytes = (json.dumps(dependency_manifest, indent=2) + "\n").encode()
    manifest_path.write_bytes(manifest_bytes)
    format_manifest_path = root / acceptance.FORMAT_MANIFEST
    format_manifest_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / acceptance.FORMAT_MANIFEST, format_manifest_path)

    output = tmp_path / "evidence"
    output.mkdir()
    wheel = tmp_path / "audited.whl"
    wheel.write_bytes(b"injected audited wheel")
    matrix_path = tmp_path / "matrix.json"
    matrix_path.write_text("{}\n", encoding="utf-8")
    wheel_identity = {
        "origins": {
            "package": str(
                tmp_path / "runtime/site-packages/fast_sqlparse/__init__.py"
            ),
            "extension": str(
                tmp_path / "runtime/site-packages/fast_sqlparse/_native.so"
            ),
        },
        "wheel": {
            "path": str(wheel.resolve()),
            "sha256": digest(wheel),
            "checked_files": 2,
        },
    }
    runtime = {
        "python": "3.13.0 (offline test runtime)",
        "python_version": "3.13.0",
        "python_executable": str(tmp_path / "runtime/bin/python"),
        "prefix": str(tmp_path / "runtime"),
        "package_origin": wheel_identity["origins"]["package"],
        "extension_origin": wheel_identity["origins"]["extension"],
        "wheel_identity": wheel_identity,
    }
    audit = {
        "matrix_path": str(matrix_path.resolve()),
        "matrix_sha256": digest(matrix_path),
        "wheel_path": str(wheel.resolve()),
        "wheel_sha256": digest(wheel),
        "version": "3.13",
        "strict_report_sha256": "strict-matrix-receipt",
        "activation_receipts": {"no-upstream": "a", "coexistence": "b"},
        "pytest": {"selected": 3, "outcomes": {"passed": 3}},
        "independent_hook": "offline injected activation receipt",
    }
    formatting_manifest, _ = timing.formatting.read_manifest()
    comparisons = formatter_comparisons(formatting_manifest)
    preflight_path = output / "preparation/format-check.json"
    preflight_path.parent.mkdir(parents=True)
    preflight_report = {
        "all_equal": True,
        "comparisons": comparisons,
        "audited_wheel": wheel_identity,
    }
    preflight_path.write_text(json.dumps(preflight_report) + "\n", encoding="utf-8")
    preflight = acceptance._format_preflight(preflight_path, runtime)

    snapshots, repository_hashes = timing.snapshot_dependencies(
        output, dependency_manifest, manifest_bytes, root
    )
    dependency = {
        "protocol_version": timing.PROTOCOL_VERSION,
        "dependency_inventory": dependency_manifest,
        "dependency_manifest_sha256": timing.digest_bytes(manifest_bytes),
        "fingerprints": {
            "dependency_manifest_sha256": timing.digest_bytes(manifest_bytes),
            "repository_sha256": repository_hashes,
        },
        "source_snapshots": snapshots,
    }
    protocol = {
        "schema_version": 1,
        "run_id": "offline-run-120",
        "root": str(root.resolve()),
        "source_revision": "measured-source-identity",
        "wheel_audit": audit,
        "runtime_python": str(tmp_path / "runtime/bin/python"),
        "runtime_identity": runtime,
        "format_manifest_sha256": digest(format_manifest_path),
        "preflight": {"path": "preparation/format-check.json", **preflight},
        "dependency_evidence": dependency,
        "maximum_attempts": acceptance.MAX_ATTEMPTS,
        "captures": list(acceptance.CAPTURE_ORDER),
        "host": {
            "other_cpus": "0-1,3-9,11-15",
            "units": {unit: {"AllowedCPUs": "", "EffectiveCPUs": "0-15"}
                      for unit in acceptance.UNITS},
        },
        "user": {"uid": 1000, "gid": 1000, "name": "offline", "home": "/tmp"},
        "state_path": str(tmp_path / "run-state.json"),
        "runtime_environment": {"PATH": "/usr/bin:/bin", "PYTHONPATH": str(root)},
        "resource_isolation": {"maximum_service_seconds": 7200},
    }
    acceptance.write_json_exclusive(output / acceptance.PROTOCOL_NAME, protocol)
    (output / acceptance.PREPARED_PIN_NAME).write_text(
        digest(output / acceptance.PROTOCOL_NAME) + "\n", encoding="ascii"
    )

    def runtime_verifier(_python, _wheel, _expected_sha256, *, root, env=None):
        assert root == protocol_root
        assert env is not None
        return runtime

    def artifact_verifier(_matrix, _wheel, *, root):
        assert root == protocol_root
        return audit

    protocol_root = root.resolve()
    return {
        "output": output,
        "root": protocol_root,
        "runtime": runtime,
        "audit": audit,
        "wheel_identity": wheel_identity,
        "runtime_verifier": runtime_verifier,
        "artifact_verifier": artifact_verifier,
        "helper": helper,
    }


def seal(run: dict) -> None:
    acceptance.seal_protocol(
        run["output"],
        root=run["root"],
        runtime_verifier=run["runtime_verifier"],
        artifact_verifier=run["artifact_verifier"],
    )


def inspect(run: dict) -> dict:
    return acceptance.inspect_protocol(
        run["output"],
        root=run["root"],
        runtime_verifier=run["runtime_verifier"],
        artifact_verifier=run["artifact_verifier"],
    )


def test_prepare_uses_injected_installer_and_seals_exact_audited_runtime(
    tmp_path, monkeypatch
):
    wheel = tmp_path / "audited-cp313.whl"
    matrix = audited_matrix(tmp_path, wheel)
    output = tmp_path / "prepared-evidence"
    wheel_identity = {
        "origins": {
            "package": str(output / "runtime/site-packages/fast_sqlparse/__init__.py"),
            "extension": str(output / "runtime/site-packages/fast_sqlparse/_native.so"),
        },
        "wheel": {
            "path": str(wheel.resolve()),
            "sha256": digest(wheel),
            "checked_files": 3,
        },
    }
    runtime = {
        "python": sys.version,
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}."
        f"{sys.version_info.micro}",
        "python_executable": str(output / "runtime/bin/python"),
        "prefix": str(output / "runtime"),
        "package_origin": wheel_identity["origins"]["package"],
        "extension_origin": wheel_identity["origins"]["extension"],
        "wheel_identity": wheel_identity,
        "runtime_package_sha256": {},
        "native_extension_sha256": "native-from-wheel",
    }
    manifest, _ = timing.formatting.read_manifest()
    comparisons = formatter_comparisons(manifest)

    def fake_runner(command, _directory, _name, **_kwargs):
        if "benchmarks.m3_b_formatting" in command:
            report_path = Path(command[command.index("--output") + 1])
            report_path.write_text(
                json.dumps({
                    "all_equal": True,
                    "comparisons": comparisons,
                    "audited_wheel": wheel_identity,
                }),
                encoding="utf-8",
            )
        return subprocess.CompletedProcess(command, 0, "", "")

    def runtime_probe(_python, _wheel, expected_sha256, *, root):
        assert expected_sha256 == wheel_identity["wheel"]["sha256"]
        assert root == ROOT
        return runtime

    monkeypatch.setattr(
        acceptance,
        "_capture_host_identity",
        lambda: {
            "online_cpus": "0-15",
            "worker_cpu": 2,
            "sibling_cpu": 10,
            "supervisor_cpu": 0,
            "other_cpus": "0-1,3-9,11-15",
            "units": {
                unit: {"AllowedCPUs": "", "EffectiveCPUs": "0-15"}
                for unit in acceptance.UNITS
            },
        },
    )
    acceptance.prepare_artifact_bound(
        output,
        wheel,
        matrix,
        python=Path(sys.executable),
        runner=fake_runner,
        runtime_probe=runtime_probe,
        root=ROOT,
    )
    protocol = acceptance.read_json(output / acceptance.PROTOCOL_NAME)

    def runtime_verifier(*_args, **_kwargs):
        return runtime

    def artifact_verifier(*_args, **_kwargs):
        return protocol["wheel_audit"]

    acceptance.seal_protocol(
        output,
        root=ROOT,
        runtime_verifier=runtime_verifier,
        artifact_verifier=artifact_verifier,
    )
    assert acceptance.inspect_protocol(
        output,
        root=ROOT,
        runtime_verifier=runtime_verifier,
        artifact_verifier=artifact_verifier,
    )["ready"]
    assert not (output / "pilot").exists()
    assert not (output / "workflow-launch.json").exists()


def test_prepared_protocol_is_pinned_before_inventory_is_trusted(tmp_path):
    run = prepared_run(tmp_path)
    protocol_path = run["output"] / acceptance.PROTOCOL_NAME
    protocol = acceptance.read_json(protocol_path)
    protocol["dependency_evidence"]["fingerprints"]["repository_sha256"] = {}
    protocol_path.write_text(json.dumps(protocol), encoding="utf-8")

    with pytest.raises(acceptance.AcceptanceError, match="independent protocol pin"):
        acceptance.seal_protocol(
            run["output"],
            root=run["root"],
            runtime_verifier=run["runtime_verifier"],
            artifact_verifier=run["artifact_verifier"],
        )


def test_sealed_protocol_inventory_changes_stop_before_capture(tmp_path):
    run = prepared_run(tmp_path)
    seal(run)
    protocol_path = run["output"] / acceptance.PROTOCOL_NAME
    protocol = acceptance.read_json(protocol_path)
    protocol["dependency_evidence"]["dependency_inventory"]["dependencies"] = []
    protocol_path.write_text(json.dumps(protocol), encoding="utf-8")

    with pytest.raises(acceptance.AcceptanceError, match="independent protocol pin"):
        inspect(run)


def test_changed_dependency_invalidates_readiness_before_pilot_launch(tmp_path):
    run = prepared_run(tmp_path)
    seal(run)
    acceptance.record_workflow_launch(run["output"], "authorization-ref", ["execute"])
    run["helper"].write_text("VALUE = 2\n", encoding="utf-8")
    stages = []
    restores = []

    def runner(stage, _command):
        stages.append(stage)

    def restore():
        restores.append(True)
        return {"restored": True}

    with pytest.raises(
        acceptance.AcceptanceError, match="repository dependency changed"
    ):
        acceptance.run_workflow(
            run["output"],
            stage_command=lambda stage: [stage],
            stage_runner=runner,
            restorer=restore,
            inspector=lambda path: acceptance.inspect_protocol(
                path,
                root=run["root"],
                runtime_verifier=run["runtime_verifier"],
                artifact_verifier=run["artifact_verifier"],
            ),
        )
    assert stages == []
    assert restores == [True]
    assert not (run["output"] / "pilot-launch.json").exists()
    assert not (run["output"] / "acceptance-attempt-1.json").exists()


def test_injected_offline_workflow_runs_one_pilot_and_two_ordered_attempts(tmp_path):
    run = prepared_run(tmp_path)
    seal(run)
    output = run["output"]
    acceptance.record_workflow_launch(output, "offline-authorization", ["execute"])
    stages = []

    def write_capture(stage):
        capture_dir = output / stage
        capture_dir.mkdir()
        report_protocol = {
            "candidate": "format",
            "audited_wheel": run["wheel_identity"],
            "pilot": stage == "pilot",
            "order": "forward" if stage == "pilot" else stage,
        }
        acceptance.write_json_exclusive(
            capture_dir / "report.json",
            {"completed": True, "protocol": report_protocol, "workers": {}},
        )

    def stage_runner(stage, _command):
        stages.append(stage)
        if stage in {"pilot", "forward", "reverse"}:
            write_capture(stage)
        elif stage == "pilot-assessment":
            acceptance.write_json_exclusive(
                output / "pilot-decision.json", {"quality_pass": True}
            )
        elif stage == "timing-decision":
            acceptance.write_json_exclusive(output / "timing-decision.json", {})
        else:
            backend = stage.removesuffix("-memory")
            acceptance.write_json_exclusive(
                output / f"{backend}-memory.json",
                {
                    "backend": backend,
                    "measurements": [
                        {"case": case, "runs": [{}] * 5}
                        for case in timing.formatting.MEMORY_CASES
                    ],
                },
            )

    def restore():
        receipt = {"restored": True, "state_present": True, "units": {}}
        acceptance.write_json_exclusive(output / "restoration-finally.json", receipt)
        return receipt

    summary = acceptance.run_workflow(
        output,
        stage_command=lambda stage: ["injected", stage],
        stage_runner=stage_runner,
        restorer=restore,
        inspector=inspect_fn(run),
    )
    assert stages == [
        "pilot",
        "pilot-assessment",
        "forward",
        "reverse",
        "timing-decision",
        "owned-memory",
        "candidate-memory",
    ]
    assert summary["completed"] and summary["attempts_started"] == 2
    assert (output / "acceptance-attempt-1.json").is_file()
    assert (output / "acceptance-attempt-2.json").is_file()
    assert not (output / "acceptance-attempt-3.json").exists()
    with pytest.raises(acceptance.AcceptanceError, match="budget"):
        acceptance._reserve_launch(output, "forward", ["replacement"], attempt=3)

    # Model the independent stop-post receipt and a host observer stop condition.
    acceptance.write_json_exclusive(
        output / "restoration-stop-post.json",
        {"restored": True, "state_present": True, "units": {}},
    )
    acceptance.write_json_exclusive(
        output / "isolated-units.json",
        {
            unit: {"EffectiveCPUs": run_protocol(run)["host"]["other_cpus"]}
            for unit in acceptance.UNITS
        },
    )
    (output / "host-monitor.jsonl").write_text(
        json.dumps({"populated_groups": list(acceptance.UNITS)}) + "\n",
        encoding="utf-8",
    )
    workflow_summary = acceptance.read_json(output / "workflow-summary.json")
    workflow_summary["observer_errors"] = ["injected offline host-stop witness"]
    (output / "workflow-summary.json").write_text(
        json.dumps(workflow_summary), encoding="utf-8"
    )
    first = acceptance.run_analysis(output, report=output / "analysis-one.json")
    second = acceptance.run_analysis(output, report=output / "analysis-two.json")
    assert first["outcome"] == second["outcome"] == "inconclusive"
    assert not (output / "replacement-launch.json").exists()


def inspect_fn(run):
    return lambda path: acceptance.inspect_protocol(
        path,
        root=run["root"],
        runtime_verifier=run["runtime_verifier"],
        artifact_verifier=run["artifact_verifier"],
    )


def run_protocol(run):
    return acceptance.read_json(run["output"] / acceptance.PROTOCOL_NAME)


def test_aborted_launch_consumes_attempt_and_always_restores(tmp_path):
    run = prepared_run(tmp_path)
    seal(run)
    output = run["output"]
    acceptance.record_workflow_launch(output, "offline-authorization", ["execute"])
    restored = []

    def stage_runner(stage, _command):
        if stage == "pilot":
            capture_dir = output / "pilot"
            capture_dir.mkdir()
            acceptance.write_json_exclusive(
                capture_dir / "report.json",
                {
                    "completed": True,
                    "protocol": {
                        "candidate": "format",
                        "audited_wheel": run["wheel_identity"],
                        "pilot": True,
                    },
                },
            )
        elif stage == "pilot-assessment":
            acceptance.write_json_exclusive(
                output / "pilot-decision.json", {"quality_pass": True}
            )
        elif stage == "forward":
            raise KeyboardInterrupt("injected abort")

    def restore():
        restored.append(True)
        return {"restored": True}

    with pytest.raises(KeyboardInterrupt, match="injected abort"):
        acceptance.run_workflow(
            output,
            stage_command=lambda stage: [stage],
            stage_runner=stage_runner,
            restorer=restore,
            inspector=inspect_fn(run),
        )
    assert restored == [True]
    assert (output / "acceptance-attempt-1.json").is_file()
    assert not (output / "acceptance-attempt-2.json").exists()
    assert acceptance.read_json(
        output / "workflow-summary.json"
    )["restoration_verified"]


def test_analysis_of_partial_evidence_is_inconclusive_without_new_launch(tmp_path):
    run = prepared_run(tmp_path)
    seal(run)
    output = run["output"]
    before = sorted(path.name for path in output.iterdir())
    result = acceptance.run_analysis(output, report=output / "partial-analysis.json")
    after = sorted(path.name for path in output.iterdir())
    assert result["outcome"] == "inconclusive"
    assert "forward/report.json" in result["missing_evidence"]
    assert not (output / "workflow-launch.json").exists()
    assert after == sorted([*before, "partial-analysis.json"])


def test_restore_attempts_all_units_and_retains_a_failed_receipt(tmp_path):
    state_path = tmp_path / "state.json"
    receipt_path = tmp_path / "restore-receipt.json"
    expected = {
        unit: {"AllowedCPUs": "", "EffectiveCPUs": "0-15"}
        for unit in acceptance.UNITS
    }
    acceptance.write_json_exclusive(state_path, {"units": expected})
    excluded = "0-1,3-9,11-15"
    states = {
        unit: {"AllowedCPUs": excluded, "EffectiveCPUs": excluded}
        for unit in acceptance.UNITS
    }
    attempted = []

    def reader(unit):
        return dict(states[unit])

    def setter(unit, allowed):
        attempted.append(unit)
        if unit == "system.slice":
            raise OSError("injected restore failure")
        states[unit] = {"AllowedCPUs": allowed, "EffectiveCPUs": "0-15"}

    with pytest.raises(
        acceptance.AcceptanceError, match="restoration incomplete"
    ):
        acceptance.restore_cpu_state(
            state_path,
            receipt_path,
            unit_reader=reader,
            property_setter=setter,
            require_root=False,
        )
    receipt = acceptance.read_json(receipt_path)
    assert set(attempted) == set(acceptance.UNITS)
    assert receipt["restored"] is False
    assert receipt["units"]["system.slice"]["restored"] is False


def test_cancelled_subprocess_group_does_not_leave_an_orphan(tmp_path):
    pid_path = tmp_path / "child.pid"
    program = (
        "import pathlib, subprocess, sys, time; "
        "child = subprocess.Popen([sys.executable, '-c', "
        "'import time; time.sleep(30)']); "
        "pathlib.Path(sys.argv[1]).write_text(str(child.pid)); time.sleep(30)"
    )
    event = threading.Event()
    canceller = threading.Thread(
        target=lambda: (time.sleep(0.5), event.set()), daemon=True
    )
    canceller.start()
    with pytest.raises(acceptance.AcceptanceError, match="cancelled"):
        acceptance.run_logged(
            [sys.executable, "-c", program, str(pid_path)],
            tmp_path / "subprocess-logs",
            "cancelled-stage",
            cancel_event=event,
            timeout=10,
        )
    canceller.join(timeout=2)
    child_pid = int(pid_path.read_text())
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        stat_path = Path(f"/proc/{child_pid}/stat")
        if not stat_path.exists() or stat_path.read_text().split()[2] == "Z":
            break
        time.sleep(0.05)
    stat_path = Path(f"/proc/{child_pid}/stat")
    assert not stat_path.exists() or stat_path.read_text().split()[2] == "Z"


def test_explicit_workflow_launch_requires_an_authorization_reference(tmp_path):
    with pytest.raises(
        acceptance.AcceptanceError, match="authorization reference"
    ):
        acceptance.record_workflow_launch(tmp_path, " ", ["execute"])
