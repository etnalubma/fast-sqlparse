"""Capture final narrow-formatter Linux wheel activation and integration checks."""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import sys
from pathlib import Path

from benchmarks.evidence_capture import digest, new_output_path, write_json
from benchmarks.m3_installed_acceptance import Capture, pytest_summary

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ("3.10", "3.11", "3.12", "3.13", "3.14")
TEST_PATHS = (
    "benchmarks/successor-reference-0.6.1/adapted/tests",
    "tests/test_native_format_rollout.py",
    "tests/test_m3_native_formatting.py",
    "tests/test_successor_formatting.py",
    "tests/test_successor_formatting_scaling.py",
    "tests/test_successor_cli.py",
    "tests/test_successor_foundation.py",
    "tests/test_successor_identity.py",
)


def check_version(capture: Capture, version: str, wheel: Path) -> dict:
    tag = version.replace(".", "")
    entry = {"version": version, "wheel": str(wheel), "wheel_sha256": digest(wheel)}
    for mode in ("no-upstream", "coexistence"):
        environment = capture.work / f"{mode}-{tag}"
        capture.run("uv", "venv", "--python", version, environment)
        python = environment / "bin/python"
        capture.run("uv", "pip", "install", "--python", python, "--no-deps", wheel)
        if mode == "no-upstream":
            capture.run(python, ROOT / "scripts/probe_no_upstream.py")
        else:
            capture.run("uv", "pip", "install", "--python", python,
                        "pytest>=8", "sqlparse==0.6.1")
            capture.run(python, ROOT / "scripts/wheel_smoke.py")
        probe = capture.output / f"native-format-{mode}-{tag}.json"
        command = [python, ROOT / "scripts/probe_native_formatting.py",
                   "--wheel", wheel, "--work-dir", capture.work, "--output", probe]
        if mode == "coexistence":
            command.append("--reference")
        capture.run(*command)
        entry[mode] = {"activation_receipt": probe.name, "sha256": digest(probe)}
        if mode == "coexistence":
            tests = capture.output / f"cpython-{tag}"
            capture.run(python, "-m", "benchmarks.evidence_capture", "pytest",
                        "--output-dir", tests, "--installed", "--wheel", wheel, "--",
                        *(ROOT / path for path in TEST_PATHS), "-q", "-rxX")
            entry["pytest"] = pytest_summary(tests)
            capture.run(python, "-m", "benchmarks.acceptance", "strict", "--output",
                        capture.output / f"strict-{tag}.json", cwd=ROOT)
    # Consume the current hook manifest with this exact audited wheel. The probe
    # checks both ordinary file effects and an actual eligible native hook call.
    capture.run(sys.executable, ROOT / "scripts/probe_independent_hook.py", wheel,
                "--python", capture.interpreter(version), timeout=1200)
    entry["independent_hook"] = "passed with actual native activation receipt"
    return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--work-dir", type=Path, required=True)
    args = parser.parse_args()
    output = (args.output_dir or new_output_path("m3-format-installed")).resolve()
    work = args.work_dir.resolve()
    if output.exists() or work.exists():
        parser.error("output and work directories must be fresh")
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        parser.error("accepted matrix is Linux x86-64")
    if shutil.which("pre-commit") is None:
        parser.error("the existing pre-commit probe requires pre-commit on PATH")
    output.mkdir(parents=True)
    work.mkdir()
    capture = Capture(output, work)
    paths = [*ROOT.joinpath("src").rglob("*.rs"),
             *ROOT.joinpath("python/fast_sqlparse").rglob("*.py"),
             *ROOT.joinpath("scripts").glob("probe*.py"),
             ROOT / "scripts/wheel_smoke.py", ROOT / "scripts/audit_distributions.py",
             ROOT / ".pre-commit-hooks.yaml", Path(__file__),
             ROOT / "benchmarks/m3_installed_acceptance.py",
             *(ROOT / path for path in TEST_PATHS[1:]),
             ROOT / "Cargo.toml", ROOT / "Cargo.lock", ROOT / "pyproject.toml",
             ROOT / "uv.lock", ROOT / "rust-toolchain.toml"]
    report = {
        "command": [sys.executable, "-m", __spec__.name, *sys.argv[1:]],
        "platform": platform.platform(), "completed": False, "versions": [],
        "claim": "Installed narrow-formatter slice only; final performance separate",
        "source_sha256": {str(path.relative_to(ROOT)): digest(path)
                          for path in sorted(set(paths))},
    }
    try:
        report["source_revision"] = capture.run("git", "-C", ROOT, "rev-parse", "HEAD")
        report["git_status"] = capture.run("git", "-C", ROOT, "status", "--short")
        interpreters = [capture.interpreter(version) for version in VERSIONS]
        wheels = work / "wheels"
        capture.run(ROOT / ".venv/bin/maturin", "build", "--locked", "--release",
                    "--manifest-path", ROOT / "Cargo.toml", "--interpreter",
                    *interpreters, "--out", wheels, timeout=1200)
        artifacts = sorted(wheels.glob("*.whl"))
        assert len(artifacts) == 5
        capture.run(sys.executable, ROOT / "scripts/audit_distributions.py", *artifacts)
        for version in VERSIONS:
            tag = "cp" + version.replace(".", "")
            wheel = next(path for path in artifacts if f"-{tag}-{tag}-" in path.name)
            report["versions"].append(check_version(capture, version, wheel))
        assert report["source_sha256"] == {
            name: digest(ROOT / name) for name in report["source_sha256"]
        }, "Source changed while capturing installed artifacts"
        report["completed"] = True
    finally:
        report["steps"] = capture.steps
        report["evidence_sha256"] = {
            str(path.relative_to(output)): digest(path)
            for path in sorted(output.rglob("*")) if path.is_file()
        }
        write_json(output / "matrix.json", report)
    print(f"Installed narrow-formatter matrix passed: {output}")


if __name__ == "__main__":
    os.environ.setdefault("FAST_SQLPARSE_BUILD_PROFILE", "release")
    main()
