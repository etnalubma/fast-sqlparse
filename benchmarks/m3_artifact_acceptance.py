"""Artifact-bound preparation and bounded M3-B formatter acceptance orchestration.

This coordinator composes the frozen formatter workload, protocol-v4 timing
workers, installed-wheel probes, and existing decision rules. It never builds a
measured extension. Privileged execution is an explicit, separately authorized
systemd service; every capture worker runs as the prepared normal user.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import getpass
import hashlib
import json
import os
import platform
import pwd
import shlex
import shutil
import signal
import statistics
import subprocess
import sys
import threading
import time
import uuid
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from benchmarks import m3_controlled_timing as timing
from benchmarks.evidence_capture import (
    digest,
    new_output_path,
    verify_installed_wheel,
)

ROOT = Path(__file__).resolve().parents[1]
DEPENDENCY_MANIFEST = timing.DEPENDENCY_MANIFEST_RELATIVE
FORMAT_MANIFEST = Path("benchmarks/m3-b-formatting-workloads-20261114.json")
PROTOCOL_NAME = "protocol.json"
PREPARED_PIN_NAME = "prepared.sha256"
SEALED_PIN_NAME = "protocol.sha256"
SEAL_NAME = "seal.json"
UNITS = ("user.slice", "system.slice", "init.scope")
WORKER_CPU = 2
SIBLING_CPU = 10
SUPERVISOR_CPU = 0
MAX_ATTEMPTS = 2
CAPTURE_ORDER = ("forward", "reverse")
INSTALLED_MATRIX_VERSIONS = ("3.10", "3.11", "3.12", "3.13", "3.14")
MAX_SERVICE_SECONDS = 7200
STOP_TIMEOUT_SECONDS = 60


class AcceptanceError(RuntimeError):
    """Raised when a protocol or capture cannot be admitted safely."""


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object: {path}")
    return value


def write_json_exclusive(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    _fsync_directory(path.parent)


def _fsync_directory(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def parse_cpu_set(value: str) -> set[int]:
    cpus: set[int] = set()
    for part in value.replace(",", " ").split():
        bounds = [int(number) for number in part.split("-")]
        if len(bounds) == 1:
            cpus.add(bounds[0])
        elif len(bounds) == 2 and bounds[0] <= bounds[1]:
            cpus.update(range(bounds[0], bounds[1] + 1))
        else:
            raise ValueError(f"invalid CPU set: {value}")
    return cpus


def format_cpu_set(cpus: set[int]) -> str:
    if not cpus:
        raise ValueError("CPU set cannot be empty")
    numbers = sorted(cpus)
    groups: list[str] = []
    start = previous = numbers[0]
    for number in numbers[1:]:
        if number == previous + 1:
            previous = number
            continue
        groups.append(str(start) if start == previous else f"{start}-{previous}")
        start = previous = number
    groups.append(str(start) if start == previous else f"{start}-{previous}")
    return ",".join(groups)


def run_command(
    command: list[str],
    *,
    cwd: Path = ROOT,
    env: dict[str, str] | None = None,
    timeout: float = 120,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=cwd,
        env=env,
        check=True,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def run_logged(
    command: list[str],
    directory: Path,
    name: str,
    *,
    cwd: Path = ROOT,
    env: dict[str, str] | None = None,
    timeout: float = 120,
    cancel_event: threading.Event | None = None,
) -> subprocess.CompletedProcess[str]:
    directory.mkdir(parents=True, exist_ok=True)
    stem = directory / name
    write_json_exclusive(stem.with_suffix(".launch.json"), {"command": command})
    with stem.with_suffix(".stdout.txt").open("x", encoding="utf-8") as stdout, \
            stem.with_suffix(".stderr.txt").open("x", encoding="utf-8") as stderr:
        process = subprocess.Popen(
            command,
            cwd=cwd,
            env=env,
            stdout=stdout,
            stderr=stderr,
            text=True,
            start_new_session=True,
        )
        try:
            deadline = time.monotonic() + timeout
            while True:
                if cancel_event is not None and cancel_event.is_set():
                    raise AcceptanceError("stage cancelled by the host observer")
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(command, timeout)
                try:
                    returncode = process.wait(timeout=min(0.25, remaining))
                    break
                except subprocess.TimeoutExpired:
                    continue
        except BaseException as error:
            terminate_process_group(process, grace=5)
            write_json_exclusive(
                stem.with_suffix(".failure.json"),
                {"error": str(error), "returncode": process.returncode},
            )
            raise
    result = subprocess.CompletedProcess(
        command,
        returncode,
        stem.with_suffix(".stdout.txt").read_text(encoding="utf-8"),
        stem.with_suffix(".stderr.txt").read_text(encoding="utf-8"),
    )
    if returncode:
        write_json_exclusive(
            stem.with_suffix(".failure.json"), {"returncode": returncode}
        )
        raise subprocess.CalledProcessError(
            returncode, command, result.stdout, result.stderr
        )
    return result


def terminate_process_group(process: subprocess.Popen[Any], grace: float = 5) -> None:
    """Stop a stage and its descendants, escalating after a bounded grace period."""
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        process.wait()
        return
    try:
        process.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=grace)


def runtime_environment() -> dict[str, str]:
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": os.environ.get("HOME", str(Path.home())),
        "PYTHONPATH": str(ROOT),
        "PYTHONNOUSERSITE": "1",
        "FAST_SQLPARSE_BUILD_PROFILE": "release",
        "LANG": "C.UTF-8",
    }


def runtime_identity(wheel: Path, expected_sha256: str) -> dict[str, Any]:
    """Run only in the dedicated wheel environment; emit stable runtime identity."""
    import sqlparse

    import fast_sqlparse
    from benchmarks import m3_b_formatting

    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise AcceptanceError("the maintained formatter workflow requires Linux x86-64")
    if os.environ.get("FAST_SQLPARSE_BUILD_PROFILE") != "release":
        raise AcceptanceError("measured runtime must declare the release profile")
    artifact = verify_installed_wheel(wheel, expected_sha256)
    if fast_sqlparse._NATIVE_FORMAT_ENABLED is not True:
        raise AcceptanceError(
            "the audited wheel does not enable guarded native formatting"
        )
    if sqlparse.__version__ != "0.6.1":
        raise AcceptanceError("the formatter reference must be sqlparse 0.6.1")
    sql = "select id from items where id=1;"
    options = {"reindent": True, "keyword_case": "upper"}
    route = m3_b_formatting.route_details(fast_sqlparse, sql, options)
    output = fast_sqlparse.format(sql, **options)
    if route.get("backend") != "native" or output != (
        "SELECT id\nFROM items\nWHERE id=1;"
    ):
        raise AcceptanceError("the installed wheel failed its native activation probe")
    inventory, _raw = timing.read_dependency_manifest()
    return {
        "python": sys.version,
        "python_version": platform.python_version(),
        "implementation": sys.implementation.name,
        "python_executable": str(Path(sys.executable).resolve()),
        "prefix": str(Path(sys.prefix).resolve()),
        "fast_sqlparse_version": fast_sqlparse.__version__,
        "reference_version": sqlparse.__version__,
        "package_origin": str(Path(fast_sqlparse.__file__).resolve()),
        "extension_origin": str(Path(fast_sqlparse._native.__file__).resolve()),
        "native_extension_sha256": digest(Path(fast_sqlparse._native.__file__)),
        "wheel_identity": artifact,
        "runtime_package_sha256": m3_b_formatting.source_fingerprints(
            fast_sqlparse, sqlparse, artifact
        )["python_source_sha256"],
        "native_format_enabled": fast_sqlparse._NATIVE_FORMAT_ENABLED,
        "activation_route": route,
        "activation_output_sha256": sha256_bytes(output.encode("utf-8")),
        "dependency_inventory_sha256": sha256_bytes(
            json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()
        ),
    }


def invoke_runtime_identity(
    python: Path,
    wheel: Path,
    expected_sha256: str,
    *,
    root: Path = ROOT,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    command = [
        str(python),
        "-m",
        "benchmarks.m3_artifact_acceptance",
        "runtime-check",
        "--wheel",
        str(wheel),
        "--wheel-sha256",
        expected_sha256,
    ]
    completed = run_command(
        command,
        cwd=root,
        env=env or runtime_environment(),
        timeout=120,
    )
    return json.loads(completed.stdout)


def runtime_check_cli(args: argparse.Namespace) -> None:
    identity = runtime_identity(args.wheel, args.wheel_sha256)
    print(json.dumps(identity, sort_keys=True))


def _validate_activation_receipt(
    matrix_path: Path, version_entry: dict[str, Any], mode: str
) -> dict[str, Any]:
    version = version_entry["version"]
    activation = version_entry.get(mode)
    if not isinstance(activation, dict):
        raise AcceptanceError(f"matrix omits {version} {mode} activation")
    receipt_path = matrix_path.parent / activation["activation_receipt"]
    receipt = read_json(receipt_path)
    customization = receipt.get("customization", {})
    valid = (
        digest(receipt_path) == activation.get("sha256")
        and receipt.get("wheel_sha256") == version_entry["wheel_sha256"]
        and receipt.get("public", {}).get("native_public_calls") == 1
        and receipt.get("public", {}).get("route") == "native"
        and bool(receipt.get("installed_files"))
        and len(receipt.get("cli", [])) == 2
        and all(
            row.get("binding_calls") == row.get("native_results") == 1
            for row in receipt["cli"]
        )
        and customization.get("lexer_isolation") is True
        and customization.get("filter_lifecycle") is True
        and customization.get("right_margin") == "preserved"
    )
    if not valid:
        raise AcceptanceError(f"{version} {mode} receipt failed artifact checks")
    return receipt


def _validate_hook_receipt(
    matrix_path: Path, matrix: dict[str, Any], version_entry: dict[str, Any]
) -> None:
    wheel = str(version_entry.get("wheel"))
    steps = [
        step
        for step in matrix.get("steps", [])
        if step.get("exit_code") == 0
        and wheel in step.get("command", [])
        and any(
            str(argument).endswith("scripts/probe_independent_hook.py")
            for argument in step.get("command", [])
        )
    ]
    if len(steps) != 1:
        raise AcceptanceError(
            f"{version_entry['version']} has no unique installed hook probe"
        )
    log = matrix_path.parent / steps[0]["log"]
    receipts = [
        json.loads(line.split("NATIVE_HOOK_RECEIPT ", 1)[1])
        for line in log.read_text(encoding="utf-8").splitlines()
        if line.startswith("NATIVE_HOOK_RECEIPT ")
    ]
    if (
        len(receipts) != 1
        or receipts[0].get("binding_calls") != 1
        or receipts[0].get("native_results") != 1
        or not receipts[0].get("package")
        or not receipts[0].get("extension")
    ):
        raise AcceptanceError(
            f"{version_entry['version']} hook probe lacks actual native activation"
        )


def _validate_version_entry(
    matrix_path: Path, matrix: dict[str, Any], version_entry: dict[str, Any]
) -> Path:
    version = version_entry["version"]
    _validate_activation_receipt(matrix_path, version_entry, "no-upstream")
    _validate_activation_receipt(matrix_path, version_entry, "coexistence")
    _validate_hook_receipt(matrix_path, matrix, version_entry)
    pytest_summary = version_entry.get("pytest", {})
    outcomes = pytest_summary.get("outcomes", {})
    if (
        not outcomes
        or outcomes.get("failed", 0) != 0
        or sum(outcomes.values()) != pytest_summary.get("selected")
    ):
        raise AcceptanceError(f"{version} installed tests are incomplete or failed")
    if not version_entry.get("independent_hook"):
        raise AcceptanceError(f"{version} matrix omits the independent hook check")
    strict_path = matrix_path.parent / f"strict-{version.replace('.', '')}.json"
    strict = read_json(strict_path)
    if (
        strict.get("native_acceptance") != "passed"
        or strict.get("batch_summary", {}).get("native") != 12
    ):
        raise AcceptanceError(f"{version} strict native split acceptance failed")
    return strict_path


def _wheel_package_hashes(wheel: Path) -> dict[str, str]:
    with zipfile.ZipFile(wheel) as archive:
        return {
            name: sha256_bytes(archive.read(name))
            for name in archive.namelist()
            if name.startswith("fast_sqlparse/")
            and name.endswith((".py", ".so", "/py.typed"))
        }


def _validate_matrix_inventory(
    matrix_path: Path,
    matrix: dict[str, Any],
    *,
    root: Path,
    require_sources: bool,
) -> None:
    if not matrix.get("completed"):
        raise AcceptanceError("installed-artifact matrix is incomplete")
    platform_name = matrix.get("platform", "")
    if "Linux" not in platform_name or "x86_64" not in platform_name:
        raise AcceptanceError("audited matrix is not Linux x86-64")
    source_hashes = matrix.get("source_sha256")
    evidence_hashes = matrix.get("evidence_sha256")
    if not isinstance(source_hashes, dict) or not source_hashes:
        raise AcceptanceError("installed matrix has no audited source inventory")
    if not isinstance(evidence_hashes, dict) or not evidence_hashes:
        raise AcceptanceError("installed matrix has no retained evidence inventory")
    if require_sources:
        for name, expected in source_hashes.items():
            if digest(root / name) != expected:
                raise AcceptanceError(f"audited source differs from matrix: {name}")
    for name, expected in evidence_hashes.items():
        if digest(matrix_path.parent / name) != expected:
            raise AcceptanceError(f"installed matrix evidence changed: {name}")


def _matrix_version_entries(matrix: dict[str, Any]) -> list[dict[str, Any]]:
    entries = matrix.get("versions", [])
    if [item.get("version") for item in entries] != list(INSTALLED_MATRIX_VERSIONS):
        raise AcceptanceError("installed matrix does not cover CPython 3.10–3.14")
    wheel_hashes = [item.get("wheel_sha256") for item in entries]
    if len(set(wheel_hashes)) != len(INSTALLED_MATRIX_VERSIONS) or any(
        not isinstance(value, str) or len(value) != 64 for value in wheel_hashes
    ):
        raise AcceptanceError("installed matrix wheel identities are incomplete")
    return entries


def _validate_matrix(
    matrix_path: Path,
    wheel: Path,
    *,
    root: Path = ROOT,
    require_sources: bool = True,
) -> dict[str, Any]:
    matrix_path = matrix_path.resolve(strict=True)
    wheel = wheel.resolve(strict=True)
    matrix = read_json(matrix_path)
    _validate_matrix_inventory(
        matrix_path, matrix, root=root, require_sources=require_sources
    )
    version_entries = _matrix_version_entries(matrix)
    strict_records = {
        entry["version"]: _validate_version_entry(matrix_path, matrix, entry)
        for entry in version_entries
    }
    actual_sha256 = digest(wheel)
    entries = [
        item
        for item in version_entries
        if item.get("wheel_sha256") == actual_sha256
    ]
    if len(entries) != 1:
        raise AcceptanceError(
            "wheel is not uniquely identified by the installed matrix"
        )
    entry = entries[0]
    wheel_files = _wheel_package_hashes(wheel)
    for mode in ("no-upstream", "coexistence"):
        receipt_path = matrix_path.parent / entry[mode]["activation_receipt"]
        receipt = read_json(receipt_path)
        if receipt.get("installed_files") != wheel_files:
            raise AcceptanceError(f"selected {mode} receipt differs from wheel bytes")
    pytest_summary = entry.get("pytest", {})
    strict_path = strict_records[entry["version"]]
    if digest(wheel) != actual_sha256:
        raise AcceptanceError("audited wheel changed while being inspected")
    return {
        "matrix_path": str(matrix_path),
        "matrix_sha256": digest(matrix_path),
        "wheel_path": str(wheel),
        "wheel_sha256": actual_sha256,
        "version": entry["version"],
        "strict_report_sha256": digest(strict_path),
        "activation_receipts": {
            mode: entry[mode]["sha256"] for mode in ("no-upstream", "coexistence")
        },
        "pytest": pytest_summary,
        "independent_hook": entry["independent_hook"],
    }


def _capture_host_identity() -> dict[str, Any]:
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise AcceptanceError("the maintained formatter workflow requires Linux x86-64")
    online = parse_cpu_set(Path("/sys/devices/system/cpu/online").read_text().strip())
    if not {SUPERVISOR_CPU, WORKER_CPU, SIBLING_CPU} <= online:
        raise AcceptanceError(
            "the required supervisor/worker CPU topology is unavailable"
        )
    siblings = Path(
        f"/sys/devices/system/cpu/cpu{WORKER_CPU}/topology/thread_siblings_list"
    ).read_text(encoding="ascii").strip()
    if parse_cpu_set(siblings) != {WORKER_CPU, SIBLING_CPU}:
        raise AcceptanceError(
            "the formatter worker CPU no longer has its expected SMT sibling"
        )
    return {
        "online_cpus": format_cpu_set(online),
        "worker_cpu": WORKER_CPU,
        "sibling_cpu": SIBLING_CPU,
        "supervisor_cpu": SUPERVISOR_CPU,
        "other_cpus": format_cpu_set(online - {WORKER_CPU, SIBLING_CPU}),
        "units": {unit: systemd_unit_state(unit) for unit in UNITS},
    }


def _verify_matrix_for_runtime(
    matrix_path: Path,
    wheel: Path,
    runtime: dict[str, Any],
    *,
    root: Path = ROOT,
) -> dict[str, Any]:
    audit = _validate_matrix(matrix_path, wheel, root=root)
    version = ".".join(runtime["python_version"].split(".")[:2])
    if audit["version"] != version:
        raise AcceptanceError(
            f"wheel Python {audit['version']} differs from dedicated runtime {version}"
        )
    if runtime["wheel_identity"]["wheel"]["sha256"] != audit["wheel_sha256"]:
        raise AcceptanceError("dedicated runtime did not load the matrix-audited wheel")
    return audit


def _format_preflight(path: Path, runtime: dict[str, Any]) -> dict[str, Any]:
    report = read_json(path)
    if not report.get("all_equal") or len(report.get("comparisons", [])) != 39:
        raise AcceptanceError(
            "installed formatter preflight is incomplete or mismatched"
        )
    expected = runtime["wheel_identity"]
    if report.get("audited_wheel") != expected:
        raise AcceptanceError("formatter preflight did not use the audited wheel")
    route_families: set[str] = set()
    manifest, _raw = timing.formatting.read_manifest()
    family = {
        case["id"]: case["family"]
        for case in manifest["cases"]
    }
    native_cases = []
    for item in report["comparisons"]:
        if item.get("route", {}).get("backend") == "native":
            native_cases.append(item["case"])
            route_families.add(family[item["case"]])
    if not {"multi_statement", "wide_statement"} <= route_families:
        raise AcceptanceError(
            "preflight did not demonstrate both primary native families"
        )
    return {
        "sha256": digest(path),
        "comparison_count": 39,
        "native_cases": native_cases,
    }


def prepare_artifact_bound(
    output: Path,
    wheel: Path,
    audit_matrix: Path,
    *,
    python: Path | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] = run_logged,
    runtime_probe: Callable[..., dict[str, Any]] = invoke_runtime_identity,
    root: Path = ROOT,
) -> Path:
    """Install the audited wheel in a fresh environment and freeze its protocol."""
    output = output.resolve()
    wheel = wheel.resolve(strict=True)
    audit_matrix = audit_matrix.resolve(strict=True)
    if output.exists():
        raise AcceptanceError(f"evidence destination must be fresh: {output}")
    if os.getuid() == 0:
        raise AcceptanceError("preparation and measured workers must use a normal user")
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise AcceptanceError("the maintained formatter workflow requires Linux x86-64")

    output.mkdir(parents=True)
    preparation = output / "preparation"
    preparation.mkdir()
    python = (python or Path(sys.executable)).resolve(strict=True)
    uv = shutil.which("uv")
    if uv is None:
        raise AcceptanceError(
            "uv is required to create the dedicated wheel environment"
        )
    _validate_matrix(audit_matrix, wheel, root=root)
    audit_command = [
        str(python),
        str(root / "scripts/audit_distributions.py"),
        str(wheel),
    ]
    runner(audit_command, preparation, "wheel-audit", cwd=root, timeout=120)

    environment_path = output / "runtime"
    runner(
        [uv, "venv", "--python", str(python), str(environment_path)],
        preparation,
        "create-runtime",
        cwd=root,
        timeout=300,
    )
    runtime_python = environment_path / "bin/python"
    runner(
        [
            uv,
            "pip",
            "install",
            "--python",
            str(runtime_python),
            "--no-deps",
            str(wheel),
        ],
        preparation,
        "install-audited-wheel",
        cwd=root,
        timeout=600,
    )
    runner(
        [uv, "pip", "install", "--python", str(runtime_python), "--no-deps",
         "sqlparse==0.6.1"],
        preparation,
        "install-pinned-reference",
        cwd=root,
        timeout=600,
    )

    runtime_env = runtime_environment()
    wheel_sha256 = digest(wheel)
    runtime = runtime_probe(runtime_python, wheel, wheel_sha256, root=root)
    audit = _verify_matrix_for_runtime(audit_matrix, wheel, runtime, root=root)
    preflight_path = output / "preparation/format-check.json"
    preflight_command = [
        str(runtime_python), "-m", "benchmarks.m3_b_formatting", "--mode", "check",
        "--output", str(preflight_path), "--wheel", str(wheel),
        "--wheel-sha256", wheel_sha256,
    ]
    runner(
        preflight_command,
        preparation,
        "format-preflight",
        cwd=root,
        env=runtime_env,
        timeout=900,
    )
    preflight = _format_preflight(preflight_path, runtime)
    host = _capture_host_identity()
    user = pwd.getpwuid(os.getuid())
    inventory, inventory_bytes = timing.read_dependency_manifest(root)
    snapshots, repository_hashes = timing.snapshot_dependencies(
        output, inventory, inventory_bytes, root
    )
    dependency = {
        "protocol_version": timing.PROTOCOL_VERSION,
        "dependency_inventory": inventory,
        "dependency_manifest_sha256": sha256_bytes(inventory_bytes),
        "fingerprints": {
            "dependency_manifest_sha256": sha256_bytes(inventory_bytes),
            "repository_sha256": repository_hashes,
        },
        "source_snapshots": snapshots,
    }
    format_manifest = root / FORMAT_MANIFEST
    run_id = uuid.uuid4().hex
    protocol = {
        "schema_version": 1,
        "run_id": run_id,
        "prepared_utc": utc_now(),
        "source_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True
        ).strip(),
        "source_status": subprocess.check_output(
            ["git", "status", "--porcelain"], cwd=root, text=True
        ),
        "source_identity_note": (
            "Commit identifies the source revision; dependency and installed-wheel "
            "fingerprints identify measured bytes. Publication identity is "
            "recorded separately."
        ),
        "root": str(root.resolve()),
        "wheel_audit": audit,
        "runtime_python": str(runtime_python.resolve()),
        "runtime_identity": runtime,
        "host": host,
        "user": {"uid": user.pw_uid, "gid": user.pw_gid, "name": user.pw_name,
                 "home": user.pw_dir},
        "runtime_environment": runtime_env,
        "format_manifest_sha256": digest(format_manifest),
        "preflight": {"path": "preparation/format-check.json", **preflight},
        "dependency_evidence": dependency,
        "pilot": {
            "count": 1,
            "cases": list(timing.PILOT_CASES),
            "stop_on_quality_failure": True,
        },
        "captures": list(CAPTURE_ORDER),
        "maximum_attempts": MAX_ATTEMPTS,
        "replacement_captures": 0,
        "aborted_attempts_count": True,
        "complete_forward_with_drift": "retain and run the predeclared reverse capture",
        "source_or_subprocess_failure": "stop without replacement captures",
        "timing": {
            "protocol_version": timing.PROTOCOL_VERSION,
            "candidate": "format",
            "cpu_affinity": [WORKER_CPU],
            "host_quality": "CPU/wall >= 0.95; batch >= 0.25s; SMT sibling busy <= 5%",
            "existing_gain_regression_control_rules": (
                "benchmarks/m3_controlled_timing.py"
            ),
        },
        "memory": {
            "backends": ["owned", "candidate"],
            "fresh_workers_per_case_backend": 5,
            "cases": list(timing.formatting.MEMORY_CASES),
            "maximum_candidate_peak_ratio": 1.20,
            "require_high_water_growth": True,
        },
        "resource_isolation": {
            "normal_user_workers": True,
            "worker_cpu": WORKER_CPU,
            "reserved_smt_sibling": SIBLING_CPU,
            "supervisor_cpu": SUPERVISOR_CPU,
            "maximum_service_seconds": MAX_SERVICE_SECONDS,
            "stop_timeout_seconds": STOP_TIMEOUT_SECONDS,
            "cleanup_receipts": [
                "restoration-finally.json",
                "restoration-stop-post.json",
            ],
        },
        "authorization": (
            "A separate explicit --authorization reference is required by execute."
        ),
        "state_path": f"/run/fast-sqlparse-m3b-{run_id}.json",
    }
    protocol_path = output / PROTOCOL_NAME
    write_json_exclusive(protocol_path, protocol)
    pin = digest(protocol_path)
    with (output / PREPARED_PIN_NAME).open("x", encoding="ascii") as stream:
        stream.write(pin + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    _fsync_directory(output)
    print(f"Prepared artifact-bound formatter protocol: {output}")
    return output


def _load_pinned_protocol(
    output: Path, *, sealed: bool
) -> dict[str, Any]:
    """Verify an external pin before parsing or trusting protocol inventories."""
    output = output.resolve(strict=True)
    protocol_path = output / PROTOCOL_NAME
    pin_name = SEALED_PIN_NAME if sealed else PREPARED_PIN_NAME
    pin_path = output / pin_name
    expected = pin_path.read_text(encoding="ascii").strip()
    actual = digest(protocol_path)
    if not expected or actual != expected:
        raise AcceptanceError("protocol bytes differ from the independent protocol pin")
    if sealed:
        seal = read_json(output / SEAL_NAME)
        if seal.get("protocol_sha256") != expected:
            raise AcceptanceError("seal record does not identify the pinned protocol")
    protocol = read_json(protocol_path)
    if protocol.get("schema_version") != 1:
        raise AcceptanceError("unsupported artifact acceptance protocol")
    if protocol.get("maximum_attempts") != MAX_ATTEMPTS:
        raise AcceptanceError("protocol does not retain the two-attempt budget")
    return protocol


def _verify_protocol_inputs(
    output: Path,
    protocol: dict[str, Any],
    *,
    root: Path = ROOT,
    runtime_verifier: Callable[..., dict[str, Any]] = invoke_runtime_identity,
    artifact_verifier: Callable[..., dict[str, Any]] | None = None,
) -> None:
    root = root.resolve(strict=True)
    if protocol.get("root") != str(root):
        raise AcceptanceError("protocol checkout origin differs")
    wheel = Path(protocol["wheel_audit"]["wheel_path"]).resolve(strict=True)
    if digest(wheel) != protocol["wheel_audit"]["wheel_sha256"]:
        raise AcceptanceError("audited release wheel bytes changed")
    matrix_path = Path(protocol["wheel_audit"]["matrix_path"]).resolve(strict=True)
    if digest(matrix_path) != protocol["wheel_audit"]["matrix_sha256"]:
        raise AcceptanceError("installed-artifact matrix changed")
    if artifact_verifier is None:
        audit = _validate_matrix(matrix_path, wheel, root=root)
        if audit != protocol["wheel_audit"]:
            raise AcceptanceError("release wheel no longer matches its installed audit")
        from scripts.audit_distributions import audit as audit_distribution

        audit_distribution(wheel)
    else:
        audit = artifact_verifier(matrix_path, wheel, root=root)
        if audit != protocol["wheel_audit"]:
            raise AcceptanceError("injected release artifact identity differs")

    inventory, raw = timing.read_dependency_manifest(root)
    dependency = protocol["dependency_evidence"]
    timing.validate_dependency_evidence(
        output, dependency, inventory, raw, root
    )
    current_repository = timing.repository_fingerprints(inventory, root)
    if current_repository != dependency["fingerprints"]["repository_sha256"]:
        raise AcceptanceError("a declared repository dependency changed after sealing")
    if digest(root / FORMAT_MANIFEST) != protocol["format_manifest_sha256"]:
        raise AcceptanceError("frozen formatter workload manifest changed")
    runtime = runtime_verifier(
        Path(protocol["runtime_python"]),
        wheel,
        protocol["wheel_audit"]["wheel_sha256"],
        root=root,
        env=protocol["runtime_environment"],
    )
    if runtime != protocol["runtime_identity"]:
        raise AcceptanceError(
            "installed runtime or wheel bytes differ from the sealed protocol"
        )
    preflight_path = output / protocol["preflight"]["path"]
    if digest(preflight_path) != protocol["preflight"]["sha256"]:
        raise AcceptanceError("installed formatter preflight evidence changed")
    preflight = _format_preflight(preflight_path, runtime)
    if preflight != {
        "sha256": protocol["preflight"]["sha256"],
        "comparison_count": protocol["preflight"]["comparison_count"],
        "native_cases": protocol["preflight"]["native_cases"],
    }:
        raise AcceptanceError("installed formatter preflight differs from protocol")


def seal_protocol(
    output: Path,
    *,
    root: Path = ROOT,
    runtime_verifier: Callable[..., dict[str, Any]] = invoke_runtime_identity,
    artifact_verifier: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Review preparation identity and seal before later readers trust its inventory."""
    output = output.resolve(strict=True)
    protocol = _load_pinned_protocol(output, sealed=False)
    if (output / "workflow-launch.json").exists():
        raise AcceptanceError("cannot seal after a capture launch")
    _verify_protocol_inputs(
        output,
        protocol,
        root=root,
        runtime_verifier=runtime_verifier,
        artifact_verifier=artifact_verifier,
    )
    pin = digest(output / PROTOCOL_NAME)
    seal = {
        "protocol_sha256": pin,
        "sealed_utc": utc_now(),
        "sealed_by": {"uid": os.getuid(), "name": getpass.getuser()},
        "statement": (
            "Protocol inventory was checked only after its prepared hash matched."
        ),
    }
    seal_path = output / SEAL_NAME
    pin_path = output / SEALED_PIN_NAME
    if seal_path.exists():
        existing = read_json(seal_path)
        if existing != seal and existing.get("protocol_sha256") != pin:
            raise AcceptanceError("incomplete seal record belongs to another protocol")
    else:
        write_json_exclusive(seal_path, seal)
    if not pin_path.exists():
        with pin_path.open("x", encoding="ascii") as stream:
            stream.write(pin + "\n")
            stream.flush()
            os.fsync(stream.fileno())
    elif pin_path.read_text(encoding="ascii").strip() != pin:
        raise AcceptanceError("sealed protocol pin differs")
    _fsync_directory(output)
    return seal


def inspect_protocol(
    output: Path,
    *,
    root: Path = ROOT,
    runtime_verifier: Callable[..., dict[str, Any]] = invoke_runtime_identity,
    artifact_verifier: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    output = output.resolve(strict=True)
    protocol = _load_pinned_protocol(output, sealed=True)
    _verify_protocol_inputs(
        output,
        protocol,
        root=root,
        runtime_verifier=runtime_verifier,
        artifact_verifier=artifact_verifier,
    )
    return {
        "ready": not (output / "workflow-launch.json").exists(),
        "protocol_sha256": digest(output / PROTOCOL_NAME),
        "wheel_sha256": protocol["wheel_audit"]["wheel_sha256"],
        "source_revision": protocol["source_revision"],
        "attempts_used": sum(
            (output / f"acceptance-attempt-{index}.json").exists()
            for index in (1, 2)
        ),
        "output": str(output),
    }


def record_workflow_launch(
    output: Path, authorization: str, command: list[str]
) -> dict[str, Any]:
    if not authorization.strip():
        raise AcceptanceError("execute requires an explicit authorization reference")
    record = {
        "protocol_sha256": digest(output / PROTOCOL_NAME),
        "started_utc": utc_now(),
        "authorization": authorization.strip(),
        "command": command,
        "pilot_and_attempt_launches_are_one_shot": True,
    }
    write_json_exclusive(output / "workflow-launch.json", record)
    return record


def _reserve_launch(
    output: Path,
    name: str,
    command: list[str],
    *,
    attempt: int | None = None,
) -> dict[str, Any]:
    if attempt is not None and (
        attempt < 1
        or attempt > MAX_ATTEMPTS
        or name != CAPTURE_ORDER[attempt - 1]
    ):
        raise AcceptanceError("acceptance attempt budget or order is exhausted")
    record = {
        "stage": name,
        "attempt": attempt,
        "order": name if name in CAPTURE_ORDER else None,
        "started_utc": utc_now(),
        "counts_even_if_aborted": name in CAPTURE_ORDER,
        "command": command,
        "protocol_sha256": digest(output / PROTOCOL_NAME),
    }
    path = (
        output / f"acceptance-attempt-{attempt}.json"
        if attempt is not None
        else output / f"{name}-launch.json"
    )
    write_json_exclusive(path, record)
    return record


def _check_stage_output(output: Path, stage: str, protocol: dict[str, Any]) -> None:
    if stage in {"pilot", "forward", "reverse"}:
        report_path = output / stage / "report.json"
        report = read_json(report_path)
        capture_protocol = report.get("protocol", {})
        if (
            not report.get("completed")
            or capture_protocol.get("candidate") != "format"
        ):
            raise AcceptanceError(
                f"{stage} capture is partial or not the formatter candidate"
            )
        if capture_protocol.get("audited_wheel") != protocol["runtime_identity"][
            "wheel_identity"
        ]:
            raise AcceptanceError(f"{stage} capture used different release wheel bytes")
        if stage == "pilot" and not capture_protocol.get("pilot"):
            raise AcceptanceError("pilot report does not identify the frozen pilot")
        if stage != "pilot" and capture_protocol.get("order") != stage:
            raise AcceptanceError(f"{stage} capture order differs from the protocol")
        return
    if stage == "pilot-assessment":
        if not read_json(output / "pilot-decision.json").get("quality_pass"):
            raise AcceptanceError("pilot quality failed; acceptance attempts must stop")
    elif stage == "timing-decision":
        if not (output / "timing-decision.json").is_file():
            raise AcceptanceError("timing decision was not written")
    elif stage in {"owned-memory", "candidate-memory"}:
        backend = stage.removesuffix("-memory")
        report = read_json(output / f"{backend}-memory.json")
        if report.get("backend") != backend or len(report.get("measurements", [])) != 2:
            raise AcceptanceError(f"{backend} RSS capture is incomplete")
        if any(len(item.get("runs", [])) != 5 for item in report["measurements"]):
            raise AcceptanceError(
                f"{backend} RSS capture lacks five fresh workers per case"
            )


def _run_workflow_stage(
    output: Path,
    protocol: dict[str, Any],
    stage: str,
    *,
    stage_command: Callable[[str], list[str]],
    stage_runner: Callable[[str, list[str]], None],
    inspector: Callable[[Path], dict[str, Any]],
    summary: dict[str, Any],
    attempt: int | None = None,
) -> None:
    inspector(output)
    command = stage_command(stage)
    _reserve_launch(output, stage, command, attempt=attempt)
    if attempt is not None:
        summary["attempts_started"] = attempt
    stage_runner(stage, command)
    _check_stage_output(output, stage, protocol)
    summary["steps"].append(stage)


def _run_workflow_sequence(
    output: Path,
    protocol: dict[str, Any],
    *,
    stage_command: Callable[[str], list[str]],
    stage_runner: Callable[[str, list[str]], None],
    inspector: Callable[[Path], dict[str, Any]],
    summary: dict[str, Any],
) -> None:
    def run_stage(stage: str, attempt: int | None = None) -> None:
        _run_workflow_stage(
            output,
            protocol,
            stage,
            stage_command=stage_command,
            stage_runner=stage_runner,
            inspector=inspector,
            summary=summary,
            attempt=attempt,
        )

    run_stage("pilot")
    run_stage("pilot-assessment")
    if tuple(protocol["captures"]) != CAPTURE_ORDER:
        raise AcceptanceError("sealed capture order or attempt budget changed")
    for attempt, stage in enumerate(CAPTURE_ORDER, start=1):
        run_stage(stage, attempt=attempt)
        write_json_exclusive(
            output / f"acceptance-attempt-{attempt}-result.json",
            {
                "stage": stage,
                "completed": True,
                "report_sha256": digest(output / stage / "report.json"),
            },
        )
    run_stage("timing-decision")
    for stage in ("owned-memory", "candidate-memory"):
        run_stage(stage)


def _finalize_workflow(
    output: Path,
    summary: dict[str, Any],
    restorer: Callable[[], dict[str, Any]],
    observer: HostObserver | None,
) -> BaseException | None:
    restore_error: BaseException | None = None
    if observer is not None:
        try:
            observer.stop()
            summary["observer_errors"] = list(observer.errors)
            monitor_path = output / "host-monitor.jsonl"
            summary["host_monitor_sha256"] = (
                digest(monitor_path) if monitor_path.exists() else None
            )
        except BaseException as error:
            restore_error = error
            summary["observer_errors"] = [str(error)]
    try:
        summary["restoration"] = restorer()
        summary["restoration_verified"] = bool(summary["restoration"].get("restored"))
        if not summary["restoration_verified"]:
            raise AcceptanceError(
                "CPU restoration receipt reports an incomplete restore"
            )
    except BaseException as error:
        restore_error = error
        summary["restoration_verified"] = False
        summary["restoration_error"] = f"{type(error).__name__}: {error}"
    try:
        write_json_exclusive(output / "workflow-summary.json", summary)
    except FileExistsError as error:
        restore_error = restore_error or error
    return restore_error


def run_workflow(
    output: Path,
    *,
    stage_command: Callable[[str], list[str]],
    stage_runner: Callable[[str, list[str]], None],
    restorer: Callable[[], dict[str, Any]],
    inspector: Callable[[Path], dict[str, Any]] = inspect_protocol,
    observer: HostObserver | None = None,
) -> dict[str, Any]:
    """Execute the fixed lifecycle through injected stage and restoration seams."""
    output = output.resolve(strict=True)
    summary: dict[str, Any] = {
        "completed": False,
        "steps": [],
        "attempts_started": 0,
        "observer_errors": [],
        "protocol_sha256": digest(output / PROTOCOL_NAME),
    }
    primary_error: BaseException | None = None
    restore_error: BaseException | None = None
    try:
        protocol = _load_pinned_protocol(output, sealed=True)
        launch = read_json(output / "workflow-launch.json")
        if launch.get("protocol_sha256") != digest(output / PROTOCOL_NAME):
            raise AcceptanceError("workflow launch is not bound to the sealed protocol")
        if not launch.get("authorization"):
            raise AcceptanceError(
                "workflow launch has no explicit authorization reference"
            )
        if (output / "pilot-launch.json").exists():
            raise AcceptanceError("pilot already launched; no replacement is permitted")
        _run_workflow_sequence(
            output,
            protocol,
            stage_command=stage_command,
            stage_runner=stage_runner,
            inspector=inspector,
            summary=summary,
        )
        summary["completed"] = True
    except BaseException as error:
        primary_error = error
        summary["error"] = f"{type(error).__name__}: {error}"
    restore_error = _finalize_workflow(output, summary, restorer, observer)
    if restore_error is not None:
        raise restore_error
    if primary_error is not None:
        raise primary_error
    return summary


def _systemctl(*arguments: str) -> str:
    result = run_command(["systemctl", *arguments], timeout=10)
    return result.stdout.strip()


def systemd_unit_state(unit: str) -> dict[str, str]:
    output = _systemctl("show", unit, "-p", "Id", "-p", "AllowedCPUs", "-p",
                        "EffectiveCPUs", "-p", "ControlGroup")
    return dict(line.split("=", 1) for line in output.splitlines())


def top_level_populated_groups(exclude: set[str] | None = None) -> list[str]:
    exclude = exclude or set()
    populated = []
    for path in Path("/sys/fs/cgroup").iterdir():
        events_path = path / "cgroup.events"
        if not path.is_dir() or path.name in exclude or not events_path.is_file():
            continue
        events = dict(line.split() for line in events_path.read_text().splitlines())
        if events.get("populated") == "1":
            populated.append(path.name)
    return sorted(populated)


def _verify_service_host(protocol: dict[str, Any], service_slice: str) -> None:
    if os.geteuid() != 0:
        raise AcceptanceError(
            "service mode must run inside the explicit root systemd unit"
        )
    if f"/{service_slice}/" not in Path("/proc/self/cgroup").read_text():
        raise AcceptanceError(
            "service is not running in its protocol-specific systemd slice"
        )
    if top_level_populated_groups({service_slice}) != sorted(UNITS):
        raise AcceptanceError("an unexpected populated top-level cgroup is active")
    current = {unit: systemd_unit_state(unit) for unit in UNITS}
    if current != protocol["host"]["units"]:
        raise AcceptanceError(
            "systemd CPU-set state differs from the sealed preparation"
        )
    online = parse_cpu_set(Path("/sys/devices/system/cpu/online").read_text().strip())
    if format_cpu_set(online) != protocol["host"]["online_cpus"]:
        raise AcceptanceError("online CPU inventory changed after preparation")
    sibling_path = Path(
        f"/sys/devices/system/cpu/cpu{WORKER_CPU}/topology/thread_siblings_list"
    )
    if parse_cpu_set(sibling_path.read_text().strip()) != {WORKER_CPU, SIBLING_CPU}:
        raise AcceptanceError("worker SMT topology changed after preparation")


def write_cpu_state(state_path: Path, units: dict[str, Any]) -> None:
    state_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    descriptor = os.open(state_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        json.dump({"units": units, "written_utc": utc_now()}, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    _fsync_directory(state_path.parent)


def restore_cpu_state(
    state_path: Path,
    receipt_path: Path,
    *,
    unit_reader: Callable[[str], dict[str, str]] = systemd_unit_state,
    property_setter: Callable[[str, str], None] | None = None,
    require_root: bool = True,
) -> dict[str, Any]:
    """Restore every saved unit and write a unique cleanup receipt even on failure."""
    if require_root and os.geteuid() != 0:
        raise AcceptanceError("CPU restoration requires the privileged service")
    if property_setter is None:
        def property_setter(unit: str, allowed: str) -> None:
            _systemctl("set-property", "--runtime", unit, f"AllowedCPUs={allowed}")

    if not state_path.exists():
        receipt = {
            "state_path": str(state_path),
            "state_present": False,
            "restored": True,
            "units": {},
        }
        write_json_exclusive(receipt_path, receipt)
        return receipt

    state = read_json(state_path)
    results: dict[str, Any] = {}
    for unit, expected in state["units"].items():
        try:
            before = unit_reader(unit)
            if before.get("AllowedCPUs") != expected.get("AllowedCPUs"):
                property_setter(unit, expected.get("AllowedCPUs", ""))
            actual = unit_reader(unit)
            restored = (
                actual.get("AllowedCPUs", "") == expected.get("AllowedCPUs", "")
                and parse_cpu_set(actual.get("EffectiveCPUs", ""))
                == parse_cpu_set(expected.get("EffectiveCPUs", ""))
            )
            results[unit] = {
                "expected": expected,
                "actual": actual,
                "restored": restored,
            }
        except BaseException as error:
            results[unit] = {
                "expected": expected,
                "restored": False,
                "error": str(error),
            }
    receipt = {
        "state_path": str(state_path),
        "state_present": True,
        "restored": all(row.get("restored") for row in results.values()),
        "units": results,
        "created_utc": utc_now(),
    }
    write_json_exclusive(receipt_path, receipt)
    if not receipt["restored"]:
        raise AcceptanceError(f"CPU restoration incomplete; inspect {receipt_path}")
    return receipt


def _optional_host_value(path: Path) -> str | dict[str, str]:
    try:
        return path.read_text(encoding="ascii").strip()
    except OSError as error:
        return {"unavailable": str(error)}


def _host_environment_sample() -> dict[str, Any]:
    frequency_path = Path(
        f"/sys/devices/system/cpu/cpu{WORKER_CPU}/cpufreq/scaling_cur_freq"
    )
    governor_path = Path(
        f"/sys/devices/system/cpu/cpu{WORKER_CPU}/cpufreq/scaling_governor"
    )
    throttle_path = Path(
        f"/sys/devices/system/cpu/cpu{WORKER_CPU}/thermal_throttle/core_throttle_count"
    )
    thermal = {
        str(path): _optional_host_value(path)
        for path in sorted(Path("/sys/class/thermal").glob("thermal_zone*/temp"))
    }
    cpu_counters = [
        line
        for line in Path("/proc/stat").read_text(encoding="ascii").splitlines()
        if line.startswith((f"cpu{WORKER_CPU} ", f"cpu{SIBLING_CPU} "))
    ]
    return {
        "monotonic_seconds": time.monotonic(),
        "cpu_counters": cpu_counters,
        "frequency_khz": _optional_host_value(frequency_path),
        "governor": _optional_host_value(governor_path),
        "thermal": thermal,
        "core_throttle_count": _optional_host_value(throttle_path),
    }


class HostObserver:
    """Retain host activity while the privileged service executes workers."""

    def __init__(self, output: Path, service_slice: str):
        self.output = output
        self.service_slice = service_slice
        self.stop_event = threading.Event()
        self.errors: list[str] = []
        self.thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        self.stop_event.set()
        self.thread.join(timeout=6)
        if self.thread.is_alive():
            self.errors.append("host observer did not stop within six seconds")

    def _run(self) -> None:
        path = self.output / "host-monitor.jsonl"
        try:
            with path.open("x", encoding="utf-8") as stream:
                while not self.stop_event.is_set():
                    sample = {
                        "monotonic_seconds": time.monotonic(),
                        "populated_groups": top_level_populated_groups(
                            {self.service_slice}
                        ),
                        "host": _host_environment_sample(),
                        "tasks": run_command(
                            ["ps", "-eLo", "pid=,lwp=,psr=,time=,comm="],
                            timeout=5,
                        ).stdout,
                    }
                    unexpected = set(sample["populated_groups"]) - set(UNITS)
                    if unexpected:
                        raise AcceptanceError(
                            f"unexpected active top-level cgroup: {sorted(unexpected)}"
                        )
                    stream.write(json.dumps(sample) + "\n")
                    stream.flush()
                    self.stop_event.wait(0.5)
        except BaseException as error:
            self.errors.append(str(error))
            self.stop_event.set()
            try:
                with path.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps({"observer_error": str(error)}) + "\n")
                    stream.flush()
            except OSError:
                pass


def _stage_command(output: Path, stage: str) -> list[str]:
    protocol = _load_pinned_protocol(output, sealed=True)
    python = protocol["runtime_python"]
    wheel = protocol["wheel_audit"]["wheel_path"]
    wheel_sha256 = protocol["wheel_audit"]["wheel_sha256"]
    base = [python, "-m"]
    if stage in {"pilot", "forward", "reverse"}:
        order = "forward" if stage == "pilot" else stage
        command = [
            *base,
            "benchmarks.m3_controlled_timing",
            "--candidate",
            "format",
            "--run-id",
            f"artifact-{protocol['run_id']}-{stage}",
            "--order",
            order,
            "--output-dir",
            str(output / stage),
            "--wheel",
            wheel,
            "--wheel-sha256",
            wheel_sha256,
            "--host-quality",
        ]
        if stage == "pilot":
            command.append("--pilot")
        return command
    if stage == "pilot-assessment":
        return [
            *base,
            "benchmarks.m3_artifact_acceptance",
            "assess-pilot",
            "--output-dir",
            str(output),
        ]
    if stage == "timing-decision":
        return [
            *base,
            "benchmarks.m3_controlled_timing",
            "--candidate",
            "format",
            "--decide",
            str(output / "forward"),
            str(output / "reverse"),
            "--output",
            str(output / "timing-decision.json"),
        ]
    if stage in {"owned-memory", "candidate-memory"}:
        backend = stage.removesuffix("-memory")
        return [
            *base,
            "benchmarks.m3_b_formatting",
            "--mode",
            "memory",
            "--backend",
            backend,
            "--repeat",
            "5",
            "--output",
            str(output / f"{backend}-memory.json"),
            "--wheel",
            wheel,
            "--wheel-sha256",
            wheel_sha256,
            "--worker-dir",
            str(output / "memory-workers" / backend),
        ]
    raise ValueError(f"unknown capture stage: {stage}")


def _run_as_normal_user(
    output: Path,
    stage: str,
    command: list[str],
    *,
    timeout: float = 3300,
    cancel_event: threading.Event | None = None,
) -> None:
    protocol = _load_pinned_protocol(output, sealed=True)
    user = protocol["user"]
    full_command = [
        "/usr/bin/setpriv",
        f"--reuid={user['uid']}",
        f"--regid={user['gid']}",
        "--init-groups",
        "/usr/bin/taskset",
        "-c",
        str(WORKER_CPU),
        *command,
    ]
    env = protocol["runtime_environment"]
    logs = output / "commands"
    run_logged(full_command, logs, stage, cwd=Path(protocol["root"]), env=env,
               timeout=timeout, cancel_event=cancel_event)


def _run_isolated_workflow(output: Path, service_slice: str) -> dict[str, Any]:
    protocol = inspect_protocol(output)
    _verify_service_host(protocol, service_slice)
    if os.sched_getaffinity(0) != {SUPERVISOR_CPU}:
        os.sched_setaffinity(0, {SUPERVISOR_CPU})
    state_path = Path(protocol["state_path"])
    if state_path.exists():
        raise AcceptanceError(
            "prior CPU isolation state exists; inspect it before proceeding"
        )
    state_written = False
    observer: HostObserver | None = None
    workflow_started = False
    try:
        write_cpu_state(state_path, protocol["host"]["units"])
        state_written = True
        other_cpus = protocol["host"]["other_cpus"]
        for unit in UNITS:
            _systemctl("set-property", "--runtime", unit, f"AllowedCPUs={other_cpus}")
        isolated = {unit: systemd_unit_state(unit) for unit in UNITS}
        expected_other = parse_cpu_set(other_cpus)
        if any(parse_cpu_set(state["EffectiveCPUs"]) != expected_other
               for state in isolated.values()):
            raise AcceptanceError("systemd did not apply the required CPU reservation")
        write_json_exclusive(output / "isolated-units.json", isolated)
        observer = HostObserver(output, service_slice)
        observer.start()

        def runner(stage: str, command: list[str]) -> None:
            if observer.errors:
                raise AcceptanceError(f"host observer stopped: {observer.errors}")
            _run_as_normal_user(
                output, stage, command, cancel_event=observer.stop_event
            )
            if observer.errors:
                raise AcceptanceError(f"host observer stopped: {observer.errors}")

        workflow_started = True
        return run_workflow(
            output,
            stage_command=lambda stage: _stage_command(output, stage),
            stage_runner=runner,
            restorer=lambda: restore_cpu_state(
                state_path,
                output / "restoration-finally.json",
            ),
            observer=observer,
        )
    finally:
        if observer is not None and not workflow_started:
            observer.stop()
        if state_written and not workflow_started:
            restore_cpu_state(state_path, output / "restoration-finally.json")


def _service_command(output: Path) -> tuple[list[str], str, str]:
    protocol = _load_pinned_protocol(output, sealed=True)
    protocol_hash = digest(output / PROTOCOL_NAME)
    unit = f"fast-sqlparse-m3b-{protocol['run_id'][:12]}"
    service_slice = f"fastsqlparse-m3b-{protocol['run_id'][:8]}.slice"
    coordinator_python = str(Path(sys.executable).resolve())
    restore_command = [
        coordinator_python,
        "-m",
        "benchmarks.m3_artifact_acceptance",
        "restore",
        "--state-path",
        protocol["state_path"],
        "--receipt",
        str(output / "restoration-stop-post.json"),
    ]
    service_command = [
        coordinator_python,
        "-m",
        "benchmarks.m3_artifact_acceptance",
        "service",
        "--output-dir",
        str(output),
        "--service-slice",
        service_slice,
    ]
    all_cpus = protocol["host"]["online_cpus"]
    command = [
        "sudo",
        "systemd-run",
        f"--unit={unit}",
        f"--slice={service_slice}",
        "--wait",
        "--pipe",
        "--collect",
        f"--property=RuntimeMaxSec={MAX_SERVICE_SECONDS}",
        f"--property=TimeoutStopSec={STOP_TIMEOUT_SECONDS}",
        "--property=KillMode=control-group",
        f"--property=AllowedCPUs={all_cpus}",
        f"--property=WorkingDirectory={protocol['root']}",
        f"--setenv=PYTHONPATH={protocol['root']}",
        f"--property=ExecStopPost={shlex.join(restore_command)}",
        *service_command,
    ]
    if not protocol_hash:
        raise AssertionError("empty protocol hash")
    return command, unit, service_slice


def _execute_privileged(output: Path, authorization: str) -> int:
    readiness = inspect_protocol(output)
    if not readiness["ready"]:
        raise AcceptanceError("protocol is already launched; do not rerun it")
    command, unit, service_slice = _service_command(output)
    record_workflow_launch(output, authorization, command)
    logs = output / "service-launch"
    try:
        try:
            process = run_logged(
                command,
                logs,
                "systemd-run",
                cwd=ROOT,
                timeout=MAX_SERVICE_SECONDS + 120,
            )
            returncode = process.returncode
        except subprocess.CalledProcessError as error:
            returncode = error.returncode
        except BaseException:
            with contextlib.suppress(BaseException):
                subprocess.run(
                    ["sudo", "systemctl", "stop", unit],
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=STOP_TIMEOUT_SECONDS,
                )
            raise
        write_json_exclusive(logs / "systemd-run.result.json", {
            "returncode": returncode,
            "unit": unit,
            "slice": service_slice,
            "command": command,
        })
        return int(returncode or 0)
    finally:
        # Analysis is unprivileged and never starts another capture.
        try:
            _launch_analysis(output, output / "analysis.json")
        except BaseException as error:
            write_json_exclusive(
                output / "analysis-launch-failure.json",
                {"error": f"{type(error).__name__}: {error}"},
            )


def service_cli(args: argparse.Namespace) -> None:
    output = args.output_dir.resolve(strict=True)
    _load_pinned_protocol(output, sealed=True)
    launch = read_json(output / "workflow-launch.json")
    if launch.get("protocol_sha256") != digest(output / PROTOCOL_NAME):
        raise AcceptanceError("service launch does not match the sealed protocol")
    _run_isolated_workflow(output, args.service_slice)


def assess_pilot(output: Path) -> dict[str, Any]:
    import sqlparse

    import fast_sqlparse

    report_dir = output / "pilot"
    report = read_json(report_dir / "report.json")
    protocol = report["protocol"]
    inventory, raw = timing.read_dependency_manifest()
    timing.validate_dependency_evidence(report_dir, protocol, inventory, raw)
    timing.validate_external_fingerprints(protocol, inventory, fast_sqlparse, sqlparse)
    if (
        not report.get("completed")
        or not protocol.get("pilot")
        or protocol.get("candidate") != "format"
        or protocol.get("case_ids") != list(timing.PILOT_CASES)
    ):
        raise AcceptanceError(
            "pilot evidence is incomplete or differs from its protocol"
        )
    if protocol.get("audited_wheel") != verify_installed_wheel(
        Path(protocol["audited_wheel"]["wheel"]["path"]),
        protocol["audited_wheel"]["wheel"]["sha256"],
    ):
        raise AcceptanceError("pilot did not use the audited release wheel")
    _manifest, cases = timing.grouping.load_inputs(set(timing.PILOT_CASES))
    normalized = {}
    for case_id, workers in report["workers"].items():
        if set(workers) != {"owned", "candidate", "owned-control"}:
            raise AcceptanceError("pilot omits an owned baseline or control")
        normalized[case_id] = {
            backend: timing.validate_worker(
                data,
                protocol,
                cases[case_id],
                report["reference_outputs"][case_id],
                backend,
            )
            for backend, data in workers.items()
        }
        if workers["owned"]["route"].get("backend") != "owned" or workers[
            "owned-control"
        ]["route"].get("backend") != "owned":
            raise AcceptanceError("pilot baseline/control route is not owned")
    for case_id in ("multi_synthetic_100", "wide_synthetic_900"):
        if report["workers"][case_id]["candidate"]["route"].get("backend") != "native":
            raise AcceptanceError(f"pilot did not exercise the native {case_id} route")
    summary = timing.summarize(normalized)
    if summary != report.get("summary"):
        raise AcceptanceError("pilot summary differs from its worker values")
    decision = {
        "quality_pass": summary["quality_pass"],
        "summary": summary,
        "pilot_report_sha256": digest(report_dir / "report.json"),
        "claim": "Readiness only; no acceptance decision.",
    }
    write_json_exclusive(output / "pilot-decision.json", decision)
    if not decision["quality_pass"]:
        raise AcceptanceError("pilot quality failed; acceptance attempts must stop")
    return decision


def _validate_memory_report(
    backend: str,
    report: dict[str, Any],
    fingerprints: dict[str, Any],
    wheel: dict[str, Any],
    expected_cases: tuple[str, ...],
) -> None:
    if (
        report.get("fingerprints") != fingerprints
        or report.get("audited_wheel") != wheel
        or report.get("repeat") != 5
        or report.get("backend") != backend
        or [item.get("case") for item in report.get("measurements", [])]
        != list(expected_cases)
        or report.get("fingerprints", {}).get("audited_wheel") != wheel
    ):
        raise AcceptanceError(f"{backend} RSS report differs from the sealed runtime")


def _validate_memory_fingerprints(
    fingerprints: dict[str, Any],
    protocol: dict[str, Any],
    timing_protocol: dict[str, Any],
) -> None:
    repository = protocol["dependency_evidence"]["fingerprints"]["repository_sha256"]
    runtime = protocol["runtime_identity"]
    external = timing_protocol["fingerprints"]["external"]
    expected_rust = {
        key.split(":", 1)[1]: value
        for key, value in repository.items()
        if key.startswith("native-rust-sources:")
    }
    build_names = ("Cargo.toml", "Cargo.lock", "pyproject.toml", "rust-toolchain.toml")
    expected_build = {
        name: repository[f"native-build-inputs:{name}"] for name in build_names
    }
    expected_manifest = repository[
        "workload-definitions:benchmarks/m3-b-formatting-workloads-20261114.json"
    ]
    expected_harness = repository[
        "controlled-timing-helpers:benchmarks/m3_b_formatting.py"
    ]
    if (
        fingerprints.get("build_profile") != "release"
        or fingerprints.get("native_extension_sha256")
        != runtime["native_extension_sha256"]
        or fingerprints.get("python_source_sha256")
        != runtime["runtime_package_sha256"]
        or fingerprints.get("rust_source_sha256") != expected_rust
        or fingerprints.get("build_input_sha256") != expected_build
        or fingerprints.get("manifest_sha256") != expected_manifest
        or fingerprints.get("harness_sha256") != expected_harness
        or fingerprints.get("rustc") != external["rustc"]["version"]
        or fingerprints.get("maturin") != external["maturin"]["version"]
        or fingerprints.get("python_source_sha256", {}).get("sqlparse")
        != external["reference-sqlparse"]["source_sha256"]
    ):
        raise AcceptanceError(
            "RSS worker dependencies differ from the sealed inventory"
        )


def _validate_memory_worker(
    case: str,
    backend: str,
    measurement: dict[str, Any],
    wheel: dict[str, Any],
    extension_sha256: str,
) -> tuple[set[str], bool]:
    runs = measurement.get("runs", [])
    if len(runs) != 5:
        raise AcceptanceError(f"{backend} RSS evidence lacks five fresh workers")
    input_hashes: set[str] = set()
    meaningful = True
    expected_route = "native" if backend == "candidate" else "owned"
    for run in runs:
        if (
            run.get("case") != case
            or run.get("requested_backend") != backend
            or run.get("output_sha256") != measurement["expected_output_sha256"]
            or run.get("audited_wheel") != wheel
            or run.get("extension_sha256") != extension_sha256
            or run.get("environment", {}).get("cpu_affinity") != [WORKER_CPU]
            or run.get("route", {}).get("backend") != expected_route
            or run.get("peak_rss_kib", 0)
            <= run.get("input_built_peak_rss_kib", 0)
        ):
            raise AcceptanceError(f"invalid {backend} RSS worker: {case}")
        input_hashes.add(run.get("input_sha256"))
        meaningful &= bool(run.get("large_call_raised_high_water"))
    return input_hashes, meaningful


def _memory_case_result(
    case: str,
    owned: dict[str, Any],
    candidate: dict[str, Any],
    wheel: dict[str, Any],
    extension_sha256: str,
) -> dict[str, Any]:
    if owned["expected_output_sha256"] != candidate["expected_output_sha256"]:
        raise AcceptanceError("owned/candidate RSS output hashes differ")
    if (
        owned["route"].get("backend") != "owned"
        or candidate["route"].get("backend") != "native"
    ):
        raise AcceptanceError("RSS backend route differs from the protocol")
    owned_inputs, owned_meaningful = _validate_memory_worker(
        case, "owned", owned, wheel, extension_sha256
    )
    candidate_inputs, candidate_meaningful = _validate_memory_worker(
        case, "candidate", candidate, wheel, extension_sha256
    )
    if len(owned_inputs | candidate_inputs) != 1:
        raise AcceptanceError(f"RSS input differs between backends: {case}")
    peaks = [
        statistics.median(run["peak_rss_kib"] for run in item["runs"])
        for item in (owned, candidate)
    ]
    return {
        "case": case,
        "owned_peak_kib": peaks[0],
        "candidate_peak_kib": peaks[1],
        "ratio": peaks[1] / peaks[0],
        "meaningful": owned_meaningful and candidate_meaningful,
    }


def _memory_decision(output: Path, protocol: dict[str, Any]) -> dict[str, Any]:
    from benchmarks import m3_b_formatting as formatting

    wheel = protocol["runtime_identity"]["wheel_identity"]
    reports = {
        backend: read_json(output / f"{backend}-memory.json")
        for backend in ("owned", "candidate")
    }
    fingerprints = reports["owned"].get("fingerprints")
    if not isinstance(fingerprints, dict):
        raise AcceptanceError("RSS reports omit source and artifact fingerprints")
    timing_protocol = read_json(output / "forward/report.json")["protocol"]
    _validate_memory_fingerprints(fingerprints, protocol, timing_protocol)
    for backend, report in reports.items():
        _validate_memory_report(
            backend, report, fingerprints, wheel, tuple(formatting.MEMORY_CASES)
        )
    runtime = protocol["runtime_identity"]
    if (
        fingerprints.get("python_source_sha256") != runtime["runtime_package_sha256"]
        or fingerprints.get("native_extension_sha256")
        != runtime["native_extension_sha256"]
    ):
        raise AcceptanceError(
            "RSS source/runtime fingerprints differ from the sealed wheel"
        )
    rows = [
        _memory_case_result(
            case,
            reports["owned"]["measurements"][index],
            reports["candidate"]["measurements"][index],
            wheel,
            runtime["native_extension_sha256"],
        )
        for index, case in enumerate(formatting.MEMORY_CASES)
    ]
    return {
        "memory": rows,
        "memory_pass": all(row["meaningful"] and row["ratio"] <= 1.20 for row in rows),
    }


def _host_quality_summary(
    output: Path, monitor_rows: list[dict[str, Any]]
) -> dict[str, Any]:
    observer_frequencies = []
    throttle_counts = []
    for row in monitor_rows:
        host = row.get("host", {})
        counters = host.get("cpu_counters", [])
        if not any(line.startswith(f"cpu{WORKER_CPU} ") for line in counters):
            raise AcceptanceError("observer omits the worker CPU counters")
        if not any(line.startswith(f"cpu{SIBLING_CPU} ") for line in counters):
            raise AcceptanceError("observer omits the SMT sibling counters")
        if not isinstance(row.get("tasks"), str):
            raise AcceptanceError("observer process snapshot is missing")
        try:
            observer_frequencies.append(int(host["frequency_khz"]))
            throttle_counts.append(int(host["core_throttle_count"]))
        except (KeyError, TypeError, ValueError) as error:
            raise AcceptanceError(
                "observer frequency/throttle sample is invalid"
            ) from error

    worker_frequencies = []
    sibling_busy = []
    for stage in ("pilot", "forward", "reverse"):
        report = read_json(output / stage / "report.json")
        for workers in report["workers"].values():
            for worker in workers.values():
                for sample in worker["samples"]:
                    sibling_busy.append(sample["sibling_busy"])
                    worker_frequencies.extend(
                        int(sample[label]["frequency_khz"])
                        for label in ("host_before", "host_after")
                    )
    return {
        "observer_records": len(monitor_rows),
        "observer_frequency_khz_range": [
            min(observer_frequencies),
            max(observer_frequencies),
        ],
        "observer_core_throttle_count_delta": (
            throttle_counts[-1] - throttle_counts[0]
        ),
        "worker_frequency_khz_range": [
            min(worker_frequencies),
            max(worker_frequencies),
        ],
        "worker_sibling_busy_range": [min(sibling_busy), max(sibling_busy)],
    }


def analyze_evidence(output: Path) -> dict[str, Any]:
    """Recompute timing/RSS decisions from retained data; never launch workers."""
    output = output.resolve(strict=True)
    protocol = _load_pinned_protocol(output, sealed=True)
    required = [
        "workflow-launch.json",
        "pilot-launch.json",
        "pilot-assessment-launch.json",
        "pilot/report.json",
        "pilot-decision.json",
        "forward/report.json",
        "reverse/report.json",
        "acceptance-attempt-1-result.json",
        "acceptance-attempt-2-result.json",
        "timing-decision.json",
        "owned-memory.json",
        "candidate-memory.json",
        "acceptance-attempt-1.json",
        "acceptance-attempt-2.json",
        "workflow-summary.json",
        "restoration-finally.json",
        "restoration-stop-post.json",
        "isolated-units.json",
        "host-monitor.jsonl",
    ]
    missing = [name for name in required if not (output / name).is_file()]
    if missing:
        return {
            "outcome": "inconclusive",
            "complete": False,
            "missing_evidence": missing,
            "attempts_started": sum(
                (output / f"acceptance-attempt-{index}.json").exists()
                for index in (1, 2)
            ),
            "limitation": (
                "Partial evidence is retained and cannot establish acceptance."
            ),
        }
    receipts = [
        read_json(output / "restoration-finally.json"),
        read_json(output / "restoration-stop-post.json"),
    ]
    summary = read_json(output / "workflow-summary.json")
    if not summary.get("completed") or not summary.get("restoration_verified"):
        return {
            "outcome": "inconclusive",
            "complete": False,
            "restoration_verified": False,
            "workflow_summary": summary,
            "limitation": (
                "Workflow completion and independent restoration are required."
            ),
        }
    if not all(receipt.get("restored") for receipt in receipts):
        return {
            "outcome": "inconclusive",
            "complete": False,
            "restoration_verified": False,
            "limitation": "At least one independent cleanup receipt failed.",
        }
    if summary.get("observer_errors"):
        return {
            "outcome": "inconclusive",
            "complete": False,
            "observer_errors": summary["observer_errors"],
            "limitation": "Host observer failure invalidates host-quality evidence.",
        }
    protocol_sha256 = digest(output / PROTOCOL_NAME)
    launch = read_json(output / "workflow-launch.json")
    if (
        launch.get("protocol_sha256") != protocol_sha256
        or not launch.get("authorization")
    ):
        raise AcceptanceError(
            "workflow authorization is not bound to the sealed protocol"
        )
    for name, expected_stage in (
        ("pilot-launch.json", "pilot"),
        ("pilot-assessment-launch.json", "pilot-assessment"),
    ):
        record = read_json(output / name)
        if (
            record.get("stage") != expected_stage
            or record.get("protocol_sha256") != protocol_sha256
        ):
            raise AcceptanceError(f"invalid lifecycle launch record: {name}")
    current_wheel = verify_installed_wheel(
        Path(protocol["wheel_audit"]["wheel_path"]),
        protocol["wheel_audit"]["wheel_sha256"],
    )
    if current_wheel != protocol["runtime_identity"]["wheel_identity"]:
        raise AcceptanceError("analysis runtime differs from the audited release wheel")
    current_audit = _validate_matrix(
        Path(protocol["wheel_audit"]["matrix_path"]),
        Path(protocol["wheel_audit"]["wheel_path"]),
        root=Path(protocol["root"]),
        require_sources=False,
    )
    if current_audit != protocol["wheel_audit"]:
        raise AcceptanceError(
            "analysis release matrix differs from the sealed protocol"
        )
    attempts = [
        read_json(output / f"acceptance-attempt-{index}.json")
        for index in (1, 2)
    ]
    if (
        [item.get("order") for item in attempts] != list(CAPTURE_ORDER)
        or [item.get("attempt") for item in attempts] != [1, 2]
        or not all(item.get("counts_even_if_aborted") for item in attempts)
        or len(list(output.glob("acceptance-attempt-*.json"))) != 4
    ):
        raise AcceptanceError(
            "attempt ledger differs from the sealed two-launch budget"
        )
    for index, stage in enumerate(CAPTURE_ORDER, start=1):
        result = read_json(output / f"acceptance-attempt-{index}-result.json")
        if (
            result.get("stage") != stage
            or not result.get("completed")
            or result.get("report_sha256") != digest(output / stage / "report.json")
        ):
            raise AcceptanceError(f"completed attempt record differs: {stage}")
    pilot_decision = read_json(output / "pilot-decision.json")
    if (
        not pilot_decision.get("quality_pass")
        or pilot_decision.get("pilot_report_sha256")
        != digest(output / "pilot/report.json")
    ):
        raise AcceptanceError(
            "pilot decision is not bound to the retained pilot report"
        )
    isolated = read_json(output / "isolated-units.json")
    expected_other = parse_cpu_set(protocol["host"]["other_cpus"])
    if set(isolated) != set(UNITS) or any(
        parse_cpu_set(state.get("EffectiveCPUs", "")) != expected_other
        for state in isolated.values()
    ):
        raise AcceptanceError(
            "CPU-isolation evidence differs from the sealed host protocol"
        )
    monitor_rows = [
        json.loads(line)
        for line in (output / "host-monitor.jsonl").read_text().splitlines()
    ]
    if not monitor_rows or any("observer_error" in row for row in monitor_rows):
        raise AcceptanceError(
            "host monitor evidence is empty or reports an observer error"
        )
    if any(set(row.get("populated_groups", [])) - set(UNITS) for row in monitor_rows):
        raise AcceptanceError("host monitor observed an unreserved active cgroup")
    host_quality = _host_quality_summary(output, monitor_rows)
    wheel = protocol["runtime_identity"]["wheel_identity"]
    dependency = protocol["dependency_evidence"]
    for stage in ("pilot", "forward", "reverse"):
        report = read_json(output / stage / "report.json")
        capture_protocol = report.get("protocol", {})
        fingerprints = capture_protocol.get("fingerprints", {})
        if (
            not report.get("completed")
            or capture_protocol.get("audited_wheel") != wheel
            or capture_protocol.get("host_quality") is not True
            or capture_protocol.get("dependency_inventory")
            != dependency["dependency_inventory"]
            or capture_protocol.get("dependency_manifest_sha256")
            != dependency["dependency_manifest_sha256"]
            or fingerprints.get("dependency_manifest_sha256")
            != dependency["dependency_manifest_sha256"]
            or fingerprints.get("repository_sha256")
            != dependency["fingerprints"]["repository_sha256"]
            or fingerprints.get("native_extension_sha256")
            != protocol["runtime_identity"]["native_extension_sha256"]
        ):
            raise AcceptanceError(f"{stage} report is incomplete or not artifact-bound")
        if digest(output / stage / "report.json") == "":
            raise AssertionError("empty report fingerprint")
    preflight = _format_preflight(
        output / protocol["preflight"]["path"], protocol["runtime_identity"]
    )
    if preflight["sha256"] != protocol["preflight"]["sha256"]:
        raise AcceptanceError("compatibility preflight differs from sealed evidence")
    timing_result = timing.decision([output / "forward", output / "reverse"], "format")
    saved_timing = read_json(output / "timing-decision.json")
    if {
        key: value for key, value in timing_result.items() if key != "command"
    } != {key: value for key, value in saved_timing.items() if key != "command"}:
        raise AcceptanceError(
            "saved timing decision differs from independent recomputation"
        )
    timing_result["capture_decision_command"] = saved_timing.get("command")
    memory_result = _memory_decision(output, protocol)
    quality = bool(timing_result["quality_pass"] and summary["restoration_verified"])
    complete = bool(preflight and summary["completed"] and all(
        receipt.get("restored") for receipt in receipts
    ))
    numerical = bool(timing_result["numerical_pass"])
    outcome = (
        "formatter-go"
        if complete and quality and numerical and memory_result["memory_pass"]
        else "inconclusive"
        if not complete or not quality
        or any(not row["meaningful"] for row in memory_result["memory"])
        else "no-go"
    )
    return {
        "outcome": outcome,
        "complete": complete,
        "protocol_sha256": digest(output / PROTOCOL_NAME),
        "source_revision": protocol["source_revision"],
        "wheel": protocol["wheel_audit"],
        "preflight": preflight,
        "timing": timing_result,
        "host_quality": host_quality,
        **memory_result,
        "restoration_verified": all(receipt.get("restored") for receipt in receipts),
        "attempts": [digest(output / f"acceptance-attempt-{index}.json")
                     for index in (1, 2)],
        "scope": (
            "Accepted Linux x86-64 formatter slice only; "
            "not general formatting acceptance."
        ),
        "raw_sha256": {
            str(path.relative_to(output)): digest(path)
            for path in sorted(output.rglob("*"))
            if path.is_file() and not path.name.startswith("analysis")
        },
    }


def run_analysis(output: Path, *, report: Path) -> dict[str, Any]:
    result = analyze_evidence(output)
    write_json_exclusive(report, result)
    return result


def _launch_analysis(output: Path, report: Path) -> dict[str, Any]:
    protocol = _load_pinned_protocol(output, sealed=True)
    command = [
        protocol["runtime_python"],
        "-m",
        "benchmarks.m3_artifact_acceptance",
        "analyze",
        "--output-dir",
        str(output),
        "--report",
        str(report),
    ]
    process = run_command(command, cwd=Path(protocol["root"]),
                          env=protocol["runtime_environment"], timeout=300)
    return json.loads(process.stdout)


def _restore_cli(args: argparse.Namespace) -> None:
    receipt = restore_cpu_state(args.state_path, args.receipt)
    print(json.dumps(receipt, sort_keys=True))


def _analyze_cli(args: argparse.Namespace) -> None:
    output = args.output_dir.resolve(strict=True)
    report = args.report or output / f"analysis-{time.time_ns()}.json"
    result = run_analysis(output, report=report.resolve())
    print(json.dumps(result, sort_keys=True))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    prepare = commands.add_parser(
        "prepare", help="install the audited wheel and prepare evidence"
    )
    prepare.add_argument("--output-dir", type=Path)
    prepare.add_argument("--wheel", type=Path, required=True)
    prepare.add_argument("--audit-matrix", type=Path, required=True)
    prepare.add_argument("--python", type=Path)

    seal = commands.add_parser("seal", help="seal a fully inspected preparation")
    seal.add_argument("--output-dir", type=Path, required=True)

    inspect = commands.add_parser(
        "inspect", help="verify the sealed protocol and runtime"
    )
    inspect.add_argument("--output-dir", type=Path, required=True)

    execute = commands.add_parser(
        "execute", help="launch the explicitly authorized service"
    )
    execute.add_argument("--output-dir", type=Path, required=True)
    execute.add_argument("--authorization", required=True)

    service = commands.add_parser("service", help=argparse.SUPPRESS)
    service.add_argument("--output-dir", type=Path, required=True)
    service.add_argument("--service-slice", required=True)

    restore = commands.add_parser(
        "restore", help="emergency restoration in a fresh process"
    )
    restore.add_argument("--state-path", type=Path, required=True)
    restore.add_argument("--receipt", type=Path, required=True)

    analyze = commands.add_parser(
        "analyze", help="independently analyze retained evidence"
    )
    analyze.add_argument("--output-dir", type=Path, required=True)
    analyze.add_argument("--report", type=Path)

    runtime = commands.add_parser("runtime-check", help=argparse.SUPPRESS)
    runtime.add_argument("--wheel", type=Path, required=True)
    runtime.add_argument("--wheel-sha256", required=True)

    pilot = commands.add_parser("assess-pilot", help=argparse.SUPPRESS)
    pilot.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)

    if args.command == "prepare":
        output = args.output_dir or new_output_path("m3-b-artifact-acceptance")
        prepare_artifact_bound(
            output, args.wheel, args.audit_matrix, python=args.python
        )
    elif args.command == "seal":
        print(json.dumps(seal_protocol(args.output_dir), sort_keys=True))
    elif args.command == "inspect":
        print(json.dumps(inspect_protocol(args.output_dir), sort_keys=True))
    elif args.command == "execute":
        return _execute_privileged(
            args.output_dir.resolve(strict=True), args.authorization
        )
    elif args.command == "service":
        service_cli(args)
    elif args.command == "restore":
        _restore_cli(args)
    elif args.command == "analyze":
        _analyze_cli(args)
    elif args.command == "runtime-check":
        runtime_check_cli(args)
    elif args.command == "assess-pilot":
        print(
            json.dumps(
                assess_pilot(args.output_dir.resolve(strict=True)), sort_keys=True
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
