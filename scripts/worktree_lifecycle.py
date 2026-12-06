#!/usr/bin/env python3
"""Prepare and safely clean generated state in a fast-sqlparse worktree."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATED_PATHS = (".venv", "target")


def setup(root: Path = ROOT) -> None:
    """Create this checkout's locked Python development environment."""
    subprocess.run(
        ("uv", "sync", "--locked", "--no-install-project"),
        cwd=root,
        check=True,
    )


def archive(root: Path = ROOT) -> None:
    """Remove checkout-local generated state only when the worktree is clean."""
    result = subprocess.run(
        ("git", "status", "--porcelain", "--untracked-files=all"),
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    if result.stdout:
        raise RuntimeError(
            "Refusing worktree cleanup because tracked or untracked changes exist. "
            "Preserve or commit the work before retrying."
        )

    generated = tuple(root / name for name in GENERATED_PATHS)
    for path in generated:
        if path.is_symlink():
            raise RuntimeError(f"Refusing to remove symlink at generated path: {path}")
        if path.exists() and not path.is_dir():
            raise RuntimeError(
                f"Refusing to remove non-directory generated path: {path}"
            )

    for path in generated:
        if path.exists():
            shutil.rmtree(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("setup", "archive"))
    args = parser.parse_args(argv)
    try:
        if args.command == "setup":
            setup()
        else:
            archive()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"worktree lifecycle: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
