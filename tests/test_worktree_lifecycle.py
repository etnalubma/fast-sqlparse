from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from scripts import worktree_lifecycle


def test_setup_syncs_locked_checkout_without_installing_project(tmp_path: Path) -> None:
    with patch.object(worktree_lifecycle.subprocess, "run") as run:
        worktree_lifecycle.setup(tmp_path)

    run.assert_called_once_with(
        ("uv", "sync", "--locked", "--no-install-project"),
        cwd=tmp_path,
        check=True,
    )


def test_archive_refuses_dirty_worktree_before_deleting_generated_state(
    tmp_path: Path,
) -> None:
    venv = tmp_path / ".venv"
    target = tmp_path / "target"
    venv.mkdir()
    target.mkdir()
    status = subprocess.CompletedProcess(
        args=("git", "status"), returncode=0, stdout="?? unfinished.py\n"
    )

    with (
        patch.object(worktree_lifecycle.subprocess, "run", return_value=status),
        pytest.raises(RuntimeError, match="tracked or untracked changes"),
    ):
        worktree_lifecycle.archive(tmp_path)

    assert venv.is_dir()
    assert target.is_dir()


def test_archive_removes_only_generated_directories_from_clean_worktree(
    tmp_path: Path,
) -> None:
    venv = tmp_path / ".venv"
    target = tmp_path / "target"
    source = tmp_path / "source.py"
    venv.mkdir()
    target.mkdir()
    source.write_text("retained", encoding="utf-8")
    status = subprocess.CompletedProcess(
        args=("git", "status"), returncode=0, stdout=""
    )

    with patch.object(worktree_lifecycle.subprocess, "run", return_value=status):
        worktree_lifecycle.archive(tmp_path)

    assert not venv.exists()
    assert not target.exists()
    assert source.read_text(encoding="utf-8") == "retained"
