#!/usr/bin/env python3
"""Portable local checks: native-test [pytest args], check, and snapshot."""

from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
VENV_BIN = VENV / ("Scripts" if sys.platform == "win32" else "bin")
VENV_PYTHON = VENV_BIN / ("python.exe" if sys.platform == "win32" else "python")


def venv_tool(name: str) -> str:
    """Resolve an executable installed in this checkout's virtualenv."""
    executable = f"{name}.exe" if sys.platform == "win32" else name
    return str(VENV_BIN / executable)

# Run in a fresh project interpreter after rebuilding, before pytest can load plugins.
NATIVE_PROBE = """
import sys
from pathlib import Path

import fast_sqlparse
from fast_sqlparse import _native

root = Path(sys.argv[1]).resolve()
package = root / "python" / "fast_sqlparse"
wrapper = Path(fast_sqlparse.__file__).resolve()
if wrapper != package / "__init__.py":
    raise RuntimeError(f"Python package is from another checkout: {wrapper}")
if _native is None:
    raise RuntimeError("Native extension did not load after rebuilding")
extension = Path(_native.__file__).resolve()
if extension.parent != package:
    raise RuntimeError(f"Native extension is from another checkout: {extension}")
actual, backend = fast_sqlparse._split_with_backend("SELECT 1; SELECT 2;")
if backend != "native" or actual != ["SELECT 1;", "SELECT 2;"]:
    raise RuntimeError(f"Native routing smoke check failed: {backend}, {actual!r}")
print(f"Python: {sys.executable}")
print(f"Extension: {extension}")
print("Build profile: dev; smoke-check backend: native", flush=True)
"""


def run(*command: str) -> None:
    """Stream output and propagate the first failing command's exit status."""
    print(f"\n> {shlex.join(command)}", flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def require_environment() -> None:
    if not VENV_PYTHON.is_file():
        raise RuntimeError(
            "Prepare this checkout first: uv sync --locked --no-install-project"
        )


def native_test(pytest_args: list[str]) -> None:
    require_environment()
    run(venv_tool("maturin"), "develop", "--locked", "--profile", "dev")
    # Keep the printed command short; the probe itself gives actionable diagnostics.
    print("\n> Verify checkout, extension, and native routing", flush=True)
    subprocess.run(
        (str(VENV_PYTHON), "-c", NATIVE_PROBE, str(ROOT)), cwd=ROOT, check=True
    )
    run(venv_tool("pytest"), *pytest_args)


def check() -> None:
    require_environment()
    run(venv_tool("ruff"), "check", ".")
    run("cargo", "fmt", "--check")
    run(
        "cargo",
        "clippy",
        "--locked",
        "--all-targets",
        "--all-features",
        "--",
        "-D",
        "warnings",
    )
    run("cargo", "nextest", "run", "--locked", "--no-tests", "pass")
    run(str(VENV_PYTHON), "scripts/generate_keyword_tables.py", "--check")
    native_test([])
    run(str(VENV_PYTHON), "-m", "benchmarks.acceptance", "strict")


def snapshot() -> int:
    # Whitespace errors should fail the snapshot, but still show the remaining context.
    result = 0
    for args in (
        ("status", "--short", "--branch"),
        ("diff", "--cached", "--check"),
        ("diff", "--check"),
        ("diff", "--stat"),
        ("log", "--oneline", "-5"),
    ):
        try:
            run("git", *args)
        except subprocess.CalledProcessError as error:
            result = result or error.returncode
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("native-test", "check", "snapshot"))
    # Everything after native-test belongs to pytest, including its own --help.
    parser.add_argument("pytest_args", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    if args.command != "native-test" and args.pytest_args:
        parser.error(f"{args.command} accepts no additional arguments")
    try:
        if args.command == "snapshot":
            return snapshot()
        if args.command == "check":
            check()
        else:
            pytest_args = args.pytest_args
            if pytest_args[:1] == ["--"]:
                pytest_args = pytest_args[1:]
            native_test(pytest_args)
    except subprocess.CalledProcessError as error:
        print(f"\nCommand failed (exit {error.returncode}); stopping.", file=sys.stderr)
        return error.returncode if error.returncode > 0 else 1
    except (OSError, RuntimeError) as error:
        print(f"dev: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
