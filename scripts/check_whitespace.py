#!/usr/bin/env python3
"""Check committed, staged and unstaged whitespace against an optional base."""

from __future__ import annotations

import argparse
import subprocess


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base",
        help="check committed changes from the merge base of this ref and HEAD",
    )
    args = parser.parse_args()

    checks = []
    if args.base:
        checks.append(("git", "diff", "--check", f"{args.base}...HEAD", "--"))
    checks.extend(
        [
            ("git", "diff", "--cached", "--check", "--"),
            ("git", "diff", "--check", "--"),
        ]
    )
    result = 0
    for command in checks:
        print("> " + " ".join(command), flush=True)
        status = subprocess.run(command, check=False).returncode
        if status:
            result = 1
    return result


if __name__ == "__main__":
    raise SystemExit(main())
