"""Regression checks for staged dependency audits."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import pre_commit_security


def test_python_audit_uses_supported_uv_tool_command(monkeypatch):
    commands = []
    monkeypatch.setattr(pre_commit_security, "require_tool", lambda name: "/test/uv")
    monkeypatch.setattr(pre_commit_security, "run", commands.append)

    pre_commit_security.check_python_dependencies()

    export, audit = commands
    assert export[:3] == ["/test/uv", "export", "--locked"]
    assert "--all-groups" in export and "--no-emit-project" in export
    assert audit[:-1] == [
        "/test/uv", "tool", "run", "--python", sys.executable,
        f"pip-audit=={pre_commit_security.PIP_AUDIT_VERSION}",
        "--strict", "--require-hashes", "--disable-pip", "-r",
    ]
    assert audit[-1] == export[-1]
    assert Path(audit[-1]).name == "requirements.txt"


@pytest.mark.skipif(shutil.which("cargo-audit") is None,
                    reason="cargo-audit is not installed")
def test_rust_audit_command_is_supported_by_pinned_tool(monkeypatch):
    version = subprocess.run(
        ["cargo", "audit", "--version"], check=True, capture_output=True, text=True,
    ).stdout
    if pre_commit_security.CARGO_AUDIT_VERSION not in version:
        pytest.skip("requires the repository-pinned cargo-audit version")

    def validate_arguments(command):
        assert command[-2:] == ["--deny", "warnings"]
        # Exercise the real parser without a network/database audit.
        subprocess.run([*command, "--help"], check=True, capture_output=True)

    monkeypatch.setattr(pre_commit_security, "run", validate_arguments)
    pre_commit_security.check_rust_dependencies()
