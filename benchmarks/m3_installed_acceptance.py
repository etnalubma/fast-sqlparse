"""Capture the M3-A installed Linux CPython matrix using existing evidence tools."""

from __future__ import annotations

import argparse
import collections
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

from benchmarks.evidence_capture import (
    digest,
    new_output_path,
    verify_evidence,
    write_json,
)

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ("3.10", "3.11", "3.12", "3.13", "3.14")
TEST_PATHS = (
    "benchmarks/successor-reference-0.6.1/adapted/tests",
    "tests/test_m3a_token_delivery.py",
    "tests/test_m3_acceptance.py",
    "tests/test_installed_parsing_probe.py",
    "tests/test_m3_grouping_plan.py",
    "tests/test_m3_grouping_kernel.py",
    "tests/test_m3_grouping_predicate_matrix.py",
    "tests/test_native_group_rollout.py",
    "tests/test_m3_controlled_timing.py",
    "tests/test_successor_grouping.py",
    "tests/test_successor_engine.py",
    "tests/test_successor_lexer.py",
    "tests/test_successor_foundation.py",
    "tests/test_successor_identity.py",
    "tests/test_successor_formatting.py",
)


def pytest_summary(directory: Path) -> dict:
    verify_evidence(directory)
    events = [json.loads(line) for line in
              (directory / "pytest-events.jsonl").read_text().splitlines()]
    selected = next(e["selected_nodeids"] for e in events
                    if e["kind"] == "collection_summary")
    counts = collections.Counter()
    upstream = []
    for event in events:
        if event.get("phase") != "call":
            continue
        outcome = event["outcome"]
        if event.get("wasxfail"):
            outcome = "xpassed" if outcome == "passed" else "xfailed"
        counts[outcome] += 1
        if "/adapted/tests/" in event["nodeid"]:
            upstream.append((event["nodeid"], outcome))
    upstream_selected = [node for node in selected if "/adapted/tests/" in node]
    assert len(set(upstream_selected)) == len(upstream_selected) == 540
    assert len(upstream) == 540, "adapted tests were skipped or not executed"
    assert collections.Counter(outcome for _, outcome in upstream) == {
        "passed": 537, "xfailed": 2, "xpassed": 1,
    }
    assert len(selected) == sum(counts.values()), "selected tests did not all run"
    assert not any(e["kind"] == "deselected" for e in events)
    return {"selected": len(selected), "outcomes": dict(counts),
            "adapted": {"selected": 540, "passed": 537, "xfailed": 2, "xpassed": 1}}


class Capture:
    def __init__(self, output: Path, work: Path, *, kernel_candidate=False):
        self.output = output
        self.work = work
        self.steps = []
        self.kernel_candidate = kernel_candidate
        self.env = {**os.environ, "PYTHONPATH": str(ROOT),
                    "FAST_SQLPARSE_BUILD_PROFILE": "release",
                    "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"}

    def run(self, *arguments, timeout=900, cwd=None):
        command = [str(arg) for arg in arguments]
        print(f"> {' '.join(command)}", flush=True)
        started = time.monotonic()
        directory = self.work if cwd is None else cwd
        result = subprocess.run(command, cwd=directory, env=self.env,
                                text=True, capture_output=True, timeout=timeout)
        log = self.output / f"step-{len(self.steps):02d}.txt"
        log.write_text(result.stdout + result.stderr, encoding="utf-8")
        self.steps.append({"command": command, "cwd": str(directory),
                           "exit_code": result.returncode,
                           "elapsed_seconds": time.monotonic() - started,
                           "log": log.name, "log_sha256": digest(log)})
        write_json(self.output / f"step-{len(self.steps) - 1:02d}.json", self.steps[-1])
        if result.returncode:
            print(result.stdout + result.stderr, file=sys.stderr)
            result.check_returncode()
        return result.stdout.strip()

    def interpreter(self, version):
        return self.run("uv", "python", "find", version)

    def probe(self, python, script):
        if self.kernel_candidate:
            return self.run(
                python, "-c",
                "from fast_sqlparse.engine import grouping; "
                "grouping._NATIVE_GROUP_CLUSTER_ENABLED = True; "
                f"import sys; sys.path.insert(0, {str(script.parent)!r}); "
                f"import runpy; runpy.run_path({str(script)!r}, run_name='__main__')",
            )
        return self.run(python, script)

    def check_version(self, version: str, wheel: Path) -> dict:
        tag = version.replace(".", "")
        entry = {"version": version, "wheel": str(wheel), "wheel_sha256": digest(wheel)}
        for mode in ("no-upstream", "coexistence"):
            environment = self.work / f"{mode}-{tag}"
            self.run("uv", "venv", "--python", version, environment)
            python = environment / "bin/python"
            self.run("uv", "pip", "install", "--python", python, "--no-deps", wheel)
            if mode == "no-upstream":
                self.probe(python, ROOT / "scripts/probe_no_upstream.py")
                continue
            self.run("uv", "pip", "install", "--python", python,
                     "pytest>=8", "sqlparse==0.6.1")
            self.probe(python, ROOT / "scripts/wheel_smoke.py")
            tests = self.output / f"cpython-{tag}"
            self.run(python, "-m", "benchmarks.evidence_capture", "pytest",
                      "--output-dir", tests, "--installed", "--wheel", wheel, "--",
                     *(ROOT / path for path in TEST_PATHS), "-q", "-rxX",
                     *(["-p", "benchmarks.m3_kernel_pytest_plugin"]
                       if self.kernel_candidate else []))
            entry["pytest"] = pytest_summary(tests)
            self.run(python, "-m", "benchmarks.acceptance", "strict", "--output",
                     self.output / f"strict-{tag}.json", cwd=ROOT)
        return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--work-dir", required=True, type=Path)
    parser.add_argument("--kernel-candidate", action="store_true",
                        help="explicitly enable the cluster during pre-rollout pytest")
    args = parser.parse_args()
    output = (args.output_dir or new_output_path("m3-installed")).resolve()
    work = args.work_dir.resolve()
    if output.exists() or work.exists():
        parser.error("output and work directories must both be fresh")
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        parser.error("this acceptance boundary is Linux x86-64")
    output.mkdir(parents=True)
    work.mkdir()
    capture = Capture(output, work, kernel_candidate=args.kernel_candidate)
    report = {"command": [sys.executable, "-m", __spec__.name, *sys.argv[1:]],
              "platform": platform.platform(), "completed": False, "versions": [],
              "kernel_candidate_enabled_for_pytest": args.kernel_candidate}
    paths = [*ROOT.joinpath("src").rglob("*.rs"),
             *ROOT.joinpath("python/fast_sqlparse").rglob("*.py"),
             *ROOT.joinpath("scripts").glob("probe*.py"),
              ROOT / "scripts/wheel_smoke.py", Path(__file__),
              ROOT / "scripts/audit_distributions.py",
              ROOT / "benchmarks/m3_kernel_pytest_plugin.py",
             *(ROOT / path for path in TEST_PATHS[1:]),
             ROOT / "Cargo.lock", ROOT / "pyproject.toml", ROOT / "uv.lock"]
    report["source_sha256"] = {str(path.relative_to(ROOT)): digest(path)
                               for path in sorted(paths)}
    try:
        report["source_revision"] = capture.run("git", "-C", ROOT, "rev-parse", "HEAD")
        interpreters = [capture.interpreter(version) for version in VERSIONS]
        wheels = work / "wheels"
        capture.run(ROOT / ".venv/bin/maturin", "build", "--locked", "--release",
                    "--manifest-path", ROOT / "Cargo.toml", "--interpreter",
                    *interpreters, "--out", wheels)
        wheel_paths = sorted(wheels.glob("*.whl"))
        assert len(wheel_paths) == 5
        capture.run(sys.executable, ROOT / "scripts/audit_distributions.py",
                    *wheel_paths)
        for version in VERSIONS:
            tag = "cp" + version.replace(".", "")
            wheel = next(path for path in wheel_paths if f"-{tag}-{tag}-" in path.name)
            report["versions"].append(capture.check_version(version, wheel))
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
    print(f"Installed M3-A matrix passed: {output}")


if __name__ == "__main__":
    main()
