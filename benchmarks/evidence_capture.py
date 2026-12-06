"""Capture pytest or frozen split timing evidence into a fresh directory."""

from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.metadata
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def new_output_path(label: str, suffix: str = "") -> Path:
    """Choose a fresh ignored destination for a new raw capture."""
    directory = ROOT / "reports/evidence"
    directory.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    return directory / f"{label}-{stamp}{suffix}"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True)
        stream.write("\n")


def version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def package_origins() -> dict[str, str | None]:
    import fast_sqlparse

    extension = fast_sqlparse._native
    return {
        "package": str(Path(fast_sqlparse.__file__).resolve()),
        "extension": str(Path(extension.__file__).resolve()) if extension else None,
    }


def provenance(command: list[str]) -> dict:
    origins = package_origins()
    reference = importlib.util.find_spec("sqlparse")
    files = [
        ROOT / "Cargo.lock",
        ROOT / "pyproject.toml",
        ROOT / "uv.lock",
        ROOT / "benchmarks/evidence_capture.py",
        ROOT / "benchmarks/acceptance.py",
        ROOT / "benchmarks/acceptance_timing.py",
        ROOT / "benchmarks/corpus.py",
        ROOT / "benchmarks/successor_tests.py",
        ROOT / "benchmarks/acceptance-data/manifest.json",
        ROOT / "benchmarks/successor-reference-0.6.1/adaptation-ledger.json",
        ROOT / "benchmarks/successor-reference-0.6.1/source-adoption.json",
    ]
    files.extend(sorted((ROOT / "src").glob("*.rs")))
    files.extend(sorted((ROOT / "python/fast_sqlparse").rglob("*.py")))
    reference_dir = ROOT / "benchmarks/successor-reference-0.6.1"
    manifest = json.loads((reference_dir / "source-adoption.json").read_text())
    files.extend(
        reference_dir / "adapted" / entry["path"] for entry in manifest["test_files"]
    )
    package = Path(origins["package"]).parent
    git = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, capture_output=True
    )
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=ROOT, text=True, capture_output=True
    )
    rustc = shutil.which("rustc")
    compiler = (
        subprocess.run([rustc, "--version"], text=True, capture_output=True)
        if rustc
        else None
    )
    return {
        "command": command,
        "cwd": str(Path.cwd()),
        "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "python": sys.version,
        "python_executable": sys.executable,
        "python_prefix": sys.prefix,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "rustc": (
            compiler.stdout.strip() if compiler and compiler.returncode == 0 else None
        ),
        "source_revision": git.stdout.strip() if git.returncode == 0 else None,
        "git_status": status.stdout if status.returncode == 0 else None,
        "source_sha256": {str(p.relative_to(ROOT)): digest(p) for p in files},
        "package_origins": origins,
        "package_sha256": digest(Path(origins["package"])),
        "installed_python_sha256": {
            str(p.relative_to(package)): digest(p)
            for p in sorted(package.rglob("*.py"))
        },
        "extension_sha256": (
            digest(Path(origins["extension"])) if origins["extension"] else None
        ),
        "fast_sqlparse_version": version("fast-sqlparse"),
        "reference_version": version("sqlparse"),
        "reference_origin": reference.origin if reference else None,
        "pytest_version": version("pytest"),
        "pyperf_version": version("pyperf"),
        "build_profile_declared": os.environ.get("FAST_SQLPARSE_BUILD_PROFILE"),
    }


def require_installed(origins: dict[str, str | None]) -> None:
    prefix = Path(sys.prefix).resolve()
    for label, origin in origins.items():
        if origin is None or not Path(origin).is_relative_to(prefix):
            raise ValueError(f"{label} is not installed in {prefix}: {origin}")


def loaded_module_origins() -> dict[str, str]:
    return {
        name: str(Path(module.__file__).resolve())
        for name, module in sorted(sys.modules.items())
        if (name == "fast_sqlparse" or name.startswith("fast_sqlparse."))
        and getattr(module, "__file__", None)
    }


def wheel_provenance(wheel: Path, origins: dict[str, str | None]) -> dict:
    wheel = wheel.resolve(strict=True)
    package = Path(origins["package"]).parent
    extension = origins["extension"]
    if extension is None:
        raise ValueError("cannot compare an installed wheel without a native extension")
    if Path(extension).resolve().parent != package.resolve():
        raise ValueError("native extension origin differs from the installed package")
    extension_name = "fast_sqlparse/" + Path(extension).name
    with zipfile.ZipFile(wheel) as archive:
        names = [
            name
            for name in archive.namelist()
            if name.startswith("fast_sqlparse/")
            and (name.endswith(".py") or name.endswith("/py.typed"))
        ]
        if (
            "fast_sqlparse/__init__.py" not in names
            or extension_name not in archive.namelist()
        ):
            raise ValueError(
                "wheel does not contain the installed package and extension"
            )
        installed_python = {
            "fast_sqlparse/" + str(path.relative_to(package))
            for path in package.rglob("*.py")
        }
        if installed_python != {name for name in names if name.endswith(".py")}:
            raise ValueError("installed Python files do not match the wheel")
        names.append(extension_name)
        for name in names:
            installed = package / name.removeprefix("fast_sqlparse/")
            if installed.read_bytes() != archive.read(name):
                raise ValueError(f"installed file differs from wheel: {name}")
    return {"path": str(wheel), "sha256": digest(wheel), "checked_files": len(names)}


def verify_installed_wheel(
    wheel: Path, expected_sha256: str | None = None
) -> dict:
    """Prove that the active package and extension are the supplied wheel bytes."""
    origins = package_origins()
    require_installed(origins)
    artifact = wheel_provenance(wheel, origins)
    if expected_sha256 is not None and artifact["sha256"] != expected_sha256:
        raise ValueError("installed artifact wheel fingerprint differs")
    return {"origins": origins, "wheel": artifact}


class PytestEvents:
    """Write actual pytest phase outcomes, including xfail/xpass, as they occur."""

    def __init__(self, stream):
        self.stream = stream

    def write(self, event: dict) -> None:
        self.stream.write(json.dumps(event, ensure_ascii=True) + "\n")
        self.stream.flush()

    def record(self, kind: str, report) -> None:
        event = {
            "kind": kind,
            "nodeid": report.nodeid,
            "outcome": report.outcome,
            "phase": getattr(report, "when", None),
            "duration_seconds": getattr(report, "duration", None),
            "wasxfail": getattr(report, "wasxfail", None),
        }
        if report.outcome != "passed":
            event["details"] = str(report.longrepr)
        self.write(event)

    def pytest_collection_finish(self, session):
        self.write(
            {
                "kind": "collection_summary",
                "selected_nodeids": [item.nodeid for item in session.items],
            }
        )

    def pytest_deselected(self, items):
        self.write({"kind": "deselected", "nodeids": [item.nodeid for item in items]})

    def pytest_runtest_logreport(self, report):
        self.record("test", report)

    def pytest_collectreport(self, report):
        if report.failed or report.skipped:
            self.record("collection", report)


def capture_pytest(directory: Path, args: list[str], *, installed: bool) -> int:
    import pytest

    events_path = directory / "pytest-events.jsonl"
    with events_path.open("x", encoding="utf-8") as stream:
        exit_code = int(pytest.main(args, plugins=[PytestEvents(stream)]))
    origins = package_origins()
    modules = loaded_module_origins()
    origin_error = None
    if installed:
        try:
            require_installed(origins)
            root = Path(origins["package"]).parent
            if any(not Path(path).is_relative_to(root) for path in modules.values()):
                raise ValueError(
                    "successor module loaded outside the installed package"
                )
        except ValueError as error:
            origin_error = str(error)
    write_json(
        directory / "result.json",
        {
            "kind": "pytest",
            "exit_code": exit_code,
            "completed": True,
            "provenance_sha256": digest(directory / "provenance.json"),
            "events_sha256": digest(events_path),
            "package_origins_after": origins,
            "loaded_module_origins": modules,
            "origin_error": origin_error,
            "note": "Phase events are observations, not an acceptance decision.",
        },
    )
    return 1 if origin_error else exit_code


def capture_timing(directory: Path, args: list[str]) -> int:
    from benchmarks.acceptance_timing import timing_report

    timings = directory / "timings.json"
    command = [sys.executable, "-m", "benchmarks.acceptance_timing", "-o", str(timings)]
    command.extend(args)
    started = time.monotonic()
    log = directory / "timing-output.txt"
    with log.open("x", encoding="utf-8") as stream:
        process = subprocess.Popen(
            command,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        try:
            assert process.stdout is not None
            for line in process.stdout:
                print(line, end="", flush=True)
                stream.write(line)
                stream.flush()
            exit_code = process.wait()
        except BaseException:
            process.terminate()
            process.wait()
            raise
    result = {
        "kind": "timing",
        "command": command,
        "exit_code": exit_code,
        "elapsed_seconds": time.monotonic() - started,
        "provenance_sha256": digest(directory / "provenance.json"),
        "output_sha256": digest(log),
        "timings_sha256": digest(timings) if timings.exists() else None,
        "complete": False,
    }
    if exit_code == 0:
        try:
            aggregate = timing_report(timings)
        except (OSError, ValueError) as error:
            result["validation_error"] = str(error)
            exit_code = 1
        else:
            write_json(directory / "aggregate.json", aggregate)
            result["aggregate_sha256"] = digest(directory / "aggregate.json")
            result["complete"] = True
    write_json(directory / "result.json", result)
    return exit_code


def verify_evidence(directory: Path) -> None:
    result = json.loads((directory / "result.json").read_text(encoding="utf-8"))
    paths = {"provenance_sha256": "provenance.json"}
    if result["kind"] == "pytest":
        paths["events_sha256"] = "pytest-events.jsonl"
        if not result["completed"] or result["origin_error"]:
            raise ValueError("pytest capture is incomplete or has an origin error")
        if not (directory / "pytest-events.jsonl").read_bytes():
            raise ValueError("pytest capture contains no test events")
    elif result["kind"] == "timing":
        paths.update(
            {
                "output_sha256": "timing-output.txt",
                "timings_sha256": "timings.json",
                "aggregate_sha256": "aggregate.json",
            }
        )
        if not result["complete"]:
            raise ValueError("timing capture is incomplete")
        from benchmarks.acceptance_timing import timing_report

        aggregate = timing_report(directory / "timings.json")
        recorded = json.loads(
            (directory / "aggregate.json").read_text(encoding="utf-8")
        )
        if aggregate != recorded:
            raise ValueError("timing aggregate does not match the raw results")
    else:
        raise ValueError(f"unknown capture kind: {result['kind']}")
    if result["exit_code"] != 0:
        raise ValueError(f"captured command failed: {result['exit_code']}")
    for key, path in paths.items():
        if result.get(key) != digest(directory / path):
            raise ValueError(f"capture hash mismatch: {path}")


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" in argv:
        separator = argv.index("--")
        options, args = argv[:separator], argv[separator + 1 :]
    else:
        options, args = argv, []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("pytest", "timing", "verify"))
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--installed", action="store_true")
    parser.add_argument("--wheel", type=Path)
    parsed = parser.parse_args(options)
    if parsed.kind == "timing" and any(
        arg in ("--output", "--append", "--worker", "--worker-task")
        or arg.startswith(("--output=", "--append=", "--worker=", "-o"))
        for arg in args
    ):
        parser.error("timing output and worker options are managed by the capture tool")
    if parsed.kind == "verify" and parsed.output_dir is None:
        parser.error("verify requires --output-dir")
    output = (parsed.output_dir or new_output_path(f"capture-{parsed.kind}")).resolve()
    if parsed.kind == "verify":
        if args or parsed.installed or parsed.wheel:
            parser.error("verify accepts only --output-dir")
        try:
            verify_evidence(output)
        except (OSError, ValueError, KeyError) as error:
            print(f"evidence verification failed: {error}", file=sys.stderr)
            return 1
        print(f"Capture integrity and command completion verified: {output}")
        return 0
    if output.exists():
        parser.error(f"output directory already exists: {output}")
    details = provenance(
        [sys.executable, "-m", "benchmarks.evidence_capture", *argv]
    )
    if parsed.wheel and not parsed.installed:
        parser.error("--wheel requires --installed")
    if parsed.installed:
        require_installed(details["package_origins"])
    if parsed.wheel:
        details["wheel"] = wheel_provenance(parsed.wheel, details["package_origins"])
    output.mkdir(parents=True)
    print(f"Capturing evidence: {output}", flush=True)
    write_json(output / "provenance.json", details)
    return (
        capture_pytest(output, args, installed=parsed.installed)
        if parsed.kind == "pytest"
        else capture_timing(output, args)
    )


if __name__ == "__main__":
    raise SystemExit(main())
