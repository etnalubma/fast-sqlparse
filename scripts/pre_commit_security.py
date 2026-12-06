"""Run secret and dependency checks for staged changes before a commit."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GITLEAKS_VERSION = "8.30.1"
PIP_AUDIT_VERSION = "2.10.1"
CARGO_AUDIT_VERSION = "0.22.2"


def run(command: list[str], *, cwd: Path = ROOT) -> None:
    subprocess.run(command, cwd=cwd, check=True)


def staged_paths() -> set[str]:
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
    )
    return {
        path.decode("utf-8", errors="surrogateescape")
        for path in result.stdout.split(b"\0")
        if path
    }


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise RuntimeError(f"required security tool '{name}' is not installed")
    return path


def check_gitleaks() -> None:
    executable = require_tool("gitleaks")
    version = subprocess.run(
        [executable, "version"], check=True, text=True, stdout=subprocess.PIPE
    ).stdout.strip()
    if GITLEAKS_VERSION not in version:
        raise RuntimeError(
            f"Gitleaks {GITLEAKS_VERSION} is required; found {version!r}"
        )
    run([executable, "protect", "--staged", "--redact"])


def check_python_dependencies() -> None:
    uv = require_tool("uv")
    python = sys.executable
    with tempfile.TemporaryDirectory(prefix="fast-sqlparse-audit-") as temp_dir:
        requirements = Path(temp_dir) / "requirements.txt"
        run(
            [
                uv,
                "export",
                "--locked",
                "--all-groups",
                "--no-emit-project",
                "--format",
                "requirements-txt",
                "--output-file",
                str(requirements),
            ]
        )
        run(
            [
                uv,
                "tool",
                "run",
                "--python",
                python,
                f"pip-audit=={PIP_AUDIT_VERSION}",
                "--strict",
                "--require-hashes",
                "--disable-pip",
                "-r",
                str(requirements),
            ]
        )


def check_rust_dependencies() -> None:
    cargo = require_tool("cargo")
    version = subprocess.run(
        [cargo, "audit", "--version"], check=True, text=True, stdout=subprocess.PIPE
    ).stdout.strip()
    if CARGO_AUDIT_VERSION not in version:
        raise RuntimeError(
            f"cargo-audit {CARGO_AUDIT_VERSION} is required; found {version!r}"
        )
    run([cargo, "audit", "--deny", "warnings"])


def main() -> int:
    try:
        paths = staged_paths()
        check_gitleaks()
        if paths & {"pyproject.toml", "uv.lock"}:
            check_python_dependencies()
        if paths & {"Cargo.toml", "Cargo.lock"}:
            check_rust_dependencies()
    except (OSError, subprocess.CalledProcessError, RuntimeError) as error:
        print(f"pre-commit security checks failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
