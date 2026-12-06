"""Upload-free, artifact-bound Linux release rehearsal (coordinator: Python 3.11+)."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import zipfile
from email.parser import BytesParser
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 development/test environment
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.2.0rc1"
VERSIONS = ("3.10", "3.11", "3.12", "3.13", "3.14")
IMAGE = (
    "quay.io/pypa/manylinux_2_28_x86_64@sha256:"
    "55a36963bc0504cdf004011001c1072306402f0b8b83be5a5eba7068f93eec53"
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


def git(root: Path, *arguments: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(root), *arguments], text=True, timeout=30,
    ).strip()


def source_identity(root: Path, version: str, sha: str, tag: str = "") -> dict:
    project = tomllib.loads((root / "pyproject.toml").read_text())
    cargo = tomllib.loads((root / "Cargo.toml").read_text())
    cargo_lock = tomllib.loads((root / "Cargo.lock").read_text())
    uv_lock = tomllib.loads((root / "uv.lock").read_text())
    cargo_version = "0.2.0-rc.1"
    if (version != VERSION or project["project"]["version"] != version
            or cargo["package"]["version"] != cargo_version
            or [p["version"] for p in cargo_lock["package"]
                if p["name"] == "fast-sqlparse"] != [cargo_version]
            or [p["version"] for p in uv_lock["package"]
                if p["name"] == "fast-sqlparse"] != [version]):
        raise ValueError("release version mismatch in input, manifests or lockfiles")
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("source SHA must be a full lowercase 40-character commit ID")
    if tag and tag != f"v{version}":
        raise ValueError("release tag must equal v<version>")
    if git(root, "rev-parse", "HEAD") != sha:
        raise ValueError("checked-out source differs from requested SHA")
    if tag and git(root, "rev-parse", f"refs/tags/{tag}^{{commit}}") != sha:
        raise ValueError("release tag does not identify the checked-out source")
    if git(root, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("release source must be clean, including untracked files")
    paths = ("pyproject.toml", "Cargo.toml", "Cargo.lock", "uv.lock",
             "rust-toolchain.toml")
    for path in paths:
        committed = subprocess.check_output(
            ["git", "-C", str(root), "show", f"HEAD:{path}"], timeout=30,
        )
        if committed != (root / path).read_bytes():
            raise ValueError(f"build input differs from committed bytes: {path}")
    return {"commit": sha, "tree": git(root, "rev-parse", "HEAD^{tree}"),
            "version": version, "tag": tag or None,
            "lock_and_manifest_sha256": {path: digest(root / path) for path in paths}}


def artifact_inventory(dist: Path, version: str) -> dict:
    if version != VERSION:
        raise ValueError("release version mismatch")
    tags = ["cp" + version.replace(".", "") for version in VERSIONS]
    expected = {f"fast_sqlparse-{version}-{tag}-{tag}-manylinux_2_28_x86_64.whl"
                for tag in tags} | {f"fast_sqlparse-{version}.tar.gz"}
    actual = {path.name for path in dist.iterdir()}
    if actual != expected:
        raise ValueError(
            f"invalid six-file inventory: missing={sorted(expected - actual)}; "
            f"extra={sorted(actual - expected)}"
        )
    for name in sorted(expected):
        path = dist / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"artifact must be a regular file: {name}")
        if name.endswith(".whl"):
            with zipfile.ZipFile(path) as archive:
                wheel = f"fast_sqlparse-{version}.dist-info/WHEEL"
                metadata = BytesParser().parsebytes(archive.read(wheel))
            tag = name.removesuffix(".whl").split("-", 2)[2]
            if metadata.get_all("Tag") != [tag]:
                raise ValueError(f"wheel metadata tag differs from filename: {name}")
    return {name: {"sha256": digest(dist / name), "size": (dist / name).stat().st_size}
            for name in sorted(expected)}


def verify_inventory(dist: Path, manifest: Path, version: str) -> dict:
    inventory = artifact_inventory(dist, version)
    recorded = json.loads(manifest.read_text())
    if recorded.get("version") != version or recorded.get("artifacts") != inventory:
        raise ValueError("artifact hashes or sizes changed")
    return inventory


def check_wheel(capture, version: str, wheel: Path, root: Path, requirements: Path):
    from benchmarks.m3_format_installed_acceptance import TEST_PATHS as FORMAT_TESTS
    from benchmarks.m3_installed_acceptance import TEST_PATHS, pytest_summary

    tag = version.replace(".", "")
    entry = {"version": version, "wheel": wheel.name, "wheel_sha256": digest(wheel)}
    for mode in ("no-upstream", "coexistence"):
        environment = capture.work / f"{mode}-{tag}"
        capture.run("uv", "venv", "--python", version, environment)
        python = environment / "bin/python"
        capture.run("uv", "pip", "install", "--python", python, "--no-deps", wheel)
        if mode == "no-upstream":
            capture.run(python, root / "scripts/probe_no_upstream.py")
        else:
            capture.run("uv", "pip", "install", "--python", python,
                        "--require-hashes", "-r", requirements)
            capture.run(python, root / "scripts/wheel_smoke.py")
        receipt = capture.output / f"native-format-{mode}-{tag}.json"
        capture.run(python, root / "scripts/probe_native_formatting.py",
                    "--wheel", wheel, "--work-dir", capture.work, "--output", receipt,
                    *(["--reference"] if mode == "coexistence" else []))
        entry[mode] = {"receipt": receipt.name, "sha256": digest(receipt)}
        capture.run("uv", "pip", "freeze", "--python", python)
        if mode == "coexistence":
            tests = capture.output / f"cpython-{tag}"
            paths = sorted(set(TEST_PATHS) | set(FORMAT_TESTS))
            capture.run(python, "-m", "benchmarks.evidence_capture", "pytest",
                        "--output-dir", tests, "--installed", "--wheel", wheel, "--",
                        *(root / path for path in paths), "-q", "-rxX")
            entry["pytest"] = pytest_summary(tests)
            # Bridge the legacy helper's relative Git/src provenance lookups
            # while keeping execution outside the checkout, on installed bytes.
            git_dir = git(root, "rev-parse", "--absolute-git-dir")
            capture.run("env", f"GIT_DIR={git_dir}",
                        f"GIT_WORK_TREE={root}", python, "-m", "benchmarks.acceptance",
                        "strict", "--output", capture.output / f"strict-{tag}.json")
            if version == "3.14":
                capture.run(python, "-m", "benchmarks.verify")
    return entry


def dry_run(args: argparse.Namespace) -> dict:
    root = args.source_dir.resolve(strict=True)
    identity = source_identity(root, args.version, args.source_sha, args.tag)
    if not (root / ".venv/bin/maturin").is_file():
        raise ValueError("prepare source first: uv sync --locked --no-install-project")
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise ValueError("release rehearsal requires Linux x86-64")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    evidence, dist, work = (output / name for name in ("evidence", "dist", "work"))
    for directory in (evidence, dist, work):
        directory.mkdir()
    (work / "src").symlink_to(root / "src", target_is_directory=True)
    tooling = evidence / "tooling"
    tooling.mkdir()
    for path in (Path(__file__), Path(__file__).with_name("release_manylinux.sh")):
        (tooling / path.name).write_bytes(path.read_bytes())

    # Reuse the source-bound orchestration and event/installed-byte verification.
    sys.path.insert(0, str(root))
    from benchmarks.m3_installed_acceptance import Capture

    capture = Capture(evidence, work)
    capture.env["PYTHONPATH"] = str(root)
    capture.env["PYTHONNOUSERSITE"] = "1"
    report = {
        "completed": False, "started_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": identity, "manylinux_image": IMAGE, "baseline": "glibc 2.28",
        "host": platform.platform(), "versions": [], "publishing": "disabled",
        "run_url": os.environ.get("GITHUB_SERVER_URL", "https://github.com") + "/"
                   + os.environ.get("GITHUB_REPOSITORY", "local") + "/actions/runs/"
                   + os.environ.get("GITHUB_RUN_ID", "local"),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "tooling_sha256": {
            path.name: digest(path) for path in
            (Path(__file__), Path(__file__).with_name("release_manylinux.sh"))
        },
        "exclusions": [
            "Performance/RSS acceptance", "macOS/Windows/other architectures",
            "Non-standard/free-threaded CPython", "Package-index publishing",
            "Adapted suite: two known xfails and one known non-strict xpass",
        ],
    }
    manifest = evidence / "inventory.json"
    try:
        capture.run("uv", "--version")
        capture.run("docker", "version")
        requirements = evidence / "locked-dev.txt"
        capture.run("uv", "export", "--locked", "--no-emit-project", "--only-group",
                    "dev", "--format", "requirements-txt", "--output-file",
                    requirements, cwd=root)
        capture.run("git", "-C", root, "archive", "--format=tar",
                    f"--output={work / 'source.tar'}", args.source_sha)
        report["source_archive_sha256"] = digest(work / "source.tar")
        toolchain = capture.run("rustc", "--print", "sysroot", cwd=root)
        required_rust = tomllib.loads((root / "rust-toolchain.toml").read_text())[
            "toolchain"]["channel"]
        rust_version = capture.run(Path(toolchain) / "bin/rustc", "--version")
        if rust_version.split()[1] != required_rust:
            raise ValueError("build compiler differs from committed Rust toolchain")
        capture.run(
            "docker", "run", "--rm", "--platform", "linux/amd64",
            "--user", f"{os.getuid()}:{os.getgid()}",
            "--mount", f"type=bind,src={output},dst=/out",
            "--mount", f"type=bind,src={toolchain},dst=/toolchain,readonly",
            "--mount",
            f"type=bind,src={Path(__file__).parent},dst=/release-tools,readonly",
            IMAGE, "bash", "/release-tools/release_manylinux.sh", timeout=3600,
        )
        inventory = artifact_inventory(dist, args.version)
        write_json(manifest, {"version": args.version, "source": identity,
                              "artifacts": inventory})
        (evidence / "SHA256SUMS").write_text("".join(
            f"{row['sha256']}  {name}\n" for name, row in inventory.items()
        ))
        artifacts = [dist / name for name in inventory]
        capture.run(sys.executable, root / "scripts/audit_distributions.py", *artifacts,
                    "--version", args.version)
        capture.run("uv", "tool", "run", "--from", "twine==6.2.0", "twine",
                    "check", "--strict", *artifacts)
        for version in VERSIONS:
            tag = "cp" + version.replace(".", "")
            wheel = dist / (
                f"fast_sqlparse-{args.version}-{tag}-{tag}-manylinux_2_28_x86_64.whl"
            )
            report["versions"].append(
                check_wheel(capture, version, wheel, root, requirements)
            )
            verify_inventory(dist, manifest, args.version)
        # uv builds the sdist in an isolated PEP 517 environment, with the build
        # dependency constrained to the committed lock and Cargo forced --locked.
        environment = work / "sdist-install"
        capture.run("uv", "venv", "--python", "3.14", environment)
        python = environment / "bin/python"
        capture.run("uv", "pip", "install", "--python", python, "--no-deps",
                    "--no-cache", "--build-constraints", requirements,
                    "--config-settings", "build-args=--locked",
                    dist / f"fast_sqlparse-{args.version}.tar.gz",
                    timeout=1800)
        capture.run(python, root / "scripts/probe_no_upstream.py")
        report["sdist_rebuild"] = (
            "isolated build/install and no-upstream probe passed on 3.14"
        )
        verify_inventory(dist, manifest, args.version)
        if source_identity(root, args.version, args.source_sha, args.tag) != identity:
            raise ValueError("release source changed during rehearsal")
        report["completed"] = True
    except BaseException as error:
        report["error"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        report["finished_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        report["steps"] = capture.steps
        report["evidence_sha256"] = {
            str(path.relative_to(evidence)): digest(path)
            for path in sorted(evidence.rglob("*")) if path.is_file()
        }
        write_json(evidence / "verification.json", report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("validate", "dry-run"):
        validate = commands.add_parser(command)
        validate.add_argument("--source-dir", type=Path, default=ROOT)
        validate.add_argument("--version", required=True)
        validate.add_argument("--source-sha", required=True)
        validate.add_argument("--tag", default="")
        if command == "dry-run":
            validate.add_argument("--output", type=Path, required=True)
    for command in ("inventory", "verify"):
        inventory = commands.add_parser(command)
        inventory.add_argument("--dist", type=Path, required=True)
        inventory.add_argument("--manifest", type=Path, required=True)
        inventory.add_argument("--version", required=True)
    args = parser.parse_args()
    try:
        if args.command == "validate":
            result = source_identity(
                args.source_dir.resolve(), args.version, args.source_sha, args.tag,
            )
        elif args.command == "dry-run":
            result = dry_run(args)
            result = {"completed": result["completed"], "source": result["source"],
                      "report": str(args.output / "evidence/verification.json")}
        elif args.command == "inventory":
            result = {"version": args.version,
                      "artifacts": artifact_inventory(args.dist, args.version)}
            write_json(args.manifest, result)
        else:
            result = verify_inventory(args.dist, args.manifest, args.version)
        print(json.dumps(result, indent=2))
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print(f"release: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
