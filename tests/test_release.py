"""Release CLI rejection controls; no Docker or package-index access required."""

import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts/release.py"


def test_release_rejects_wrong_version_before_building():
    result = subprocess.run(
        [sys.executable, str(CLI), "validate", "--source-dir", str(ROOT),
         "--version", "0.2.0", "--source-sha", "0" * 40],
        text=True, capture_output=True,
    )
    assert result.returncode != 0
    assert "release version mismatch" in result.stderr


def cli(*arguments):
    return subprocess.run(
        [sys.executable, str(CLI), *map(str, arguments)],
        text=True, capture_output=True,
    )


@pytest.fixture
def distributions(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    for tag in ("cp310", "cp311", "cp312", "cp313", "cp314"):
        name = f"fast_sqlparse-0.2.0rc1-{tag}-{tag}-manylinux_2_28_x86_64.whl"
        with zipfile.ZipFile(dist / name, "w") as archive:
            archive.writestr("fast_sqlparse-0.2.0rc1.dist-info/WHEEL",
                             f"Tag: {tag}-{tag}-manylinux_2_28_x86_64\n")
    sdist = dist / "fast_sqlparse-0.2.0rc1.tar.gz"
    sdist.write_bytes(b"synthetic inventory fixture; content audited separately")
    return dist


def test_release_inventory_detects_altered_artifact(tmp_path, distributions):
    dist = distributions
    manifest = tmp_path / "inventory.json"
    result = cli("inventory", "--dist", dist, "--version", "0.2.0rc1",
                 "--manifest", manifest)
    assert result.returncode == 0, result.stderr
    result = cli("verify", "--dist", dist, "--version", "0.2.0rc1",
                 "--manifest", manifest)
    assert result.returncode == 0, result.stderr
    (dist / "fast_sqlparse-0.2.0rc1.tar.gz").write_bytes(b"altered")
    result = cli("verify", "--dist", dist, "--version", "0.2.0rc1",
                 "--manifest", manifest)
    assert result.returncode != 0
    assert "artifact hashes or sizes changed" in result.stderr


@pytest.mark.parametrize("change", ["missing", "extra", "version", "platform", "abi"])
def test_release_rejects_incomplete_or_wrong_artifact_set(
    tmp_path, distributions, change,
):
    dist = distributions
    wheel = dist / "fast_sqlparse-0.2.0rc1-cp310-cp310-manylinux_2_28_x86_64.whl"
    if change == "missing":
        wheel.unlink()
    elif change == "extra":
        (dist / "unexpected.txt").write_text("extra file")
    else:
        old, new = {"version": ("0.2.0rc1", "0.2.0"),
                    "platform": ("manylinux_2_28_x86_64", "linux_x86_64"),
                    "abi": ("cp310-cp310", "cp310-abi3")}[change]
        wheel.rename(wheel.with_name(wheel.name.replace(old, new)))
    result = cli("inventory", "--dist", dist, "--version", "0.2.0rc1",
                 "--manifest", tmp_path / "inventory.json")
    assert result.returncode != 0
    assert "invalid six-file inventory" in result.stderr


def test_release_rejects_false_wheel_platform_metadata(tmp_path, distributions):
    wheel = distributions / (
        "fast_sqlparse-0.2.0rc1-cp310-cp310-manylinux_2_28_x86_64.whl"
    )
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("fast_sqlparse-0.2.0rc1.dist-info/WHEEL",
                         "Tag: cp310-cp310-linux_x86_64\n")
    result = cli("inventory", "--dist", distributions, "--version", "0.2.0rc1",
                 "--manifest", tmp_path / "inventory.json")
    assert result.returncode != 0
    assert "wheel metadata tag differs from filename" in result.stderr


@pytest.mark.parametrize(("sha", "tag", "message"), [
    ("ac94fd9", "", "source SHA must be a full"),
    ("0" * 40, "", "checked-out source differs from requested SHA"),
    ("0" * 40, "v0.2.0", "release tag must equal"),
])
def test_release_rejects_invalid_source_or_tag(sha, tag, message):
    result = cli("validate", "--source-dir", ROOT, "--version", "0.2.0rc1",
                 "--source-sha", sha, "--tag", tag)
    assert result.returncode != 0
    assert message in result.stderr
