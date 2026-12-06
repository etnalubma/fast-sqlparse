from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/check_whitespace.py"


def git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ("git", *args), cwd=repo, text=True, capture_output=True, check=True
    )


def commit(repo: Path) -> None:
    git(
        repo,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.com",
        "commit",
        "-qm",
        "test",
    )


def check(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        (sys.executable, str(SCRIPT), *args),
        cwd=repo,
        text=True,
        capture_output=True,
        check=False,
    )


def test_checks_committed_staged_and_unstaged_changes(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q")
    source = tmp_path / "source.txt"
    source.write_text("clean\n", encoding="utf-8")
    git(tmp_path, "add", "source.txt")
    commit(tmp_path)
    base = git(tmp_path, "rev-parse", "HEAD").stdout.strip()

    source.write_text("committed \n", encoding="utf-8")
    git(tmp_path, "add", "source.txt")
    commit(tmp_path)
    assert check(tmp_path).returncode == 0
    assert check(tmp_path, "--base", base).returncode != 0

    source.write_text("staged \n", encoding="utf-8")
    git(tmp_path, "add", "source.txt")
    source.write_text("unstaged \n", encoding="utf-8")
    result = check(tmp_path)
    assert result.returncode != 0
    assert "staged " in result.stdout
    assert "unstaged " in result.stdout
    assert check(tmp_path, "--base", "missing-ref").returncode != 0
