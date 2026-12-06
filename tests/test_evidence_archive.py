"""Archive retrieval verifies pinned bytes without requiring GitHub in CI."""

import hashlib
import io
import json
import subprocess
import tarfile

import pytest

from benchmarks import evidence_archive


def test_private_index_must_be_supplied_explicitly(capsys):
    with pytest.raises(SystemExit) as error:
        evidence_archive.main(["verify", "witness"])
    assert error.value.code == 2
    assert "--index" in capsys.readouterr().err


def archived_witness(tmp_path):
    directory = tmp_path / "evidence"
    snapshot = directory / "benchmarks/run/source.py.txt"
    snapshot.parent.mkdir(parents=True)
    snapshot.write_bytes(b"# measured source\r\nSELECT = 'original'\r\n")
    stderr = directory / "benchmarks/run/worker.stderr.txt"
    stderr.write_bytes(b"")
    manifest = directory / "manifests/witness.json"
    manifest.parent.mkdir()
    manifest.write_text(json.dumps({
        "schema": 1,
        "files": [
            {"path": str(path.relative_to(directory)),
             "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            for path in (snapshot, stderr)
        ],
    }))
    entry = {
        "repository": "example/evidence", "commit": "a" * 40,
        "manifest": "manifests/witness.json",
        "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
    }
    index = tmp_path / "index.json"
    index.write_text(json.dumps({"schema": 1, "archives": {"witness": entry}}))
    return index, directory, snapshot


def test_offline_verification_preserves_source_bytes_and_empty_captures(tmp_path):
    index, directory, snapshot = archived_witness(tmp_path)
    assert evidence_archive.main([
        "verify", "witness", "--index", str(index), "--directory", str(directory)
    ]) == 0
    assert snapshot.read_bytes() == b"# measured source\r\nSELECT = 'original'\r\n"
    assert (snapshot.parent / "worker.stderr.txt").read_bytes() == b""


def test_fetch_uses_the_pinned_revision_and_publishes_verified_bytes(
    tmp_path, monkeypatch
):
    index, directory, _ = archived_witness(tmp_path)
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as archive:
        archive.add(directory, arcname="github-tarball-root")

    def github(command, *, stdout, check, timeout):
        assert command == [
            "gh", "api", "repos/example/evidence/tarball/" + "a" * 40
        ]
        stdout.write(data.getvalue())

    monkeypatch.setattr(subprocess, "run", github)
    destination = tmp_path / "downloads/witness"
    assert evidence_archive.main([
        "fetch", "witness", "--index", str(index), "--directory", str(destination)
    ]) == 0
    assert (destination / "benchmarks/run/source.py.txt").read_bytes() == (
        b"# measured source\r\nSELECT = 'original'\r\n"
    )
    assert evidence_archive.main([
        "verify", "witness", "--index", str(index), "--directory", str(destination)
    ]) == 0


@pytest.mark.parametrize("alteration", ["changed", "missing", "extra", "manifest"])
def test_verification_rejects_modified_or_incomplete_archives(tmp_path, alteration):
    index, directory, snapshot = archived_witness(tmp_path)
    if alteration == "changed":
        snapshot.write_bytes(b"changed measured source\n")
    elif alteration == "missing":
        (snapshot.parent / "worker.stderr.txt").unlink()
    elif alteration == "extra":
        (directory / "unexpected.txt").write_text("not in the inventory")
    else:
        (directory / "manifests/witness.json").write_text("{}")
    assert evidence_archive.main([
        "verify", "witness", "--index", str(index), "--directory", str(directory)
    ]) == 1


@pytest.mark.parametrize("alteration", ["changed", "traversal", "symlink", "duplicate"])
def test_failed_fetch_leaves_no_published_or_escaping_files(
    tmp_path, monkeypatch, alteration
):
    index, directory, snapshot = archived_witness(tmp_path)
    if alteration == "changed":
        snapshot.write_bytes(b"changed measured source\n")
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as archive:
        archive.add(directory, arcname="root")
        if alteration == "traversal":
            archive.addfile(tarfile.TarInfo("root/../escape"))
        elif alteration == "symlink":
            link = tarfile.TarInfo("root/link")
            link.type = tarfile.SYMTYPE
            link.linkname = "../../escape"
            archive.addfile(link)
        elif alteration == "duplicate":
            archive.add(snapshot, arcname="root/benchmarks/run/source.py.txt")

    def github(_command, *, stdout, **_kwargs):
        stdout.write(data.getvalue())

    monkeypatch.setattr(subprocess, "run", github)
    destination = tmp_path / "downloads/witness"
    assert evidence_archive.main([
        "fetch", "witness", "--index", str(index), "--directory", str(destination)
    ]) == 1
    assert not destination.exists()
    assert not (destination.parent / "escape").exists()
    assert not list(destination.parent.iterdir())


def test_fetch_does_not_overwrite_an_existing_capture(tmp_path):
    index, directory, snapshot = archived_witness(tmp_path)
    assert evidence_archive.main([
        "fetch", "witness", "--index", str(index), "--directory", str(directory)
    ]) == 1
    assert snapshot.read_bytes() == b"# measured source\r\nSELECT = 'original'\r\n"


def test_a_moving_branch_is_not_an_archive_pin(tmp_path):
    index, directory, _ = archived_witness(tmp_path)
    data = json.loads(index.read_text())
    data["archives"]["witness"]["commit"] = "master"
    index.write_text(json.dumps(data))
    assert evidence_archive.main([
        "fetch", "witness", "--index", str(index), "--directory", str(directory)
    ]) == 1


def test_authentication_failure_does_not_publish_a_partial_capture(
    tmp_path, monkeypatch
):
    index, _, _ = archived_witness(tmp_path)

    def denied(command, **_kwargs):
        raise subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(subprocess, "run", denied)
    destination = tmp_path / "downloads/witness"
    assert evidence_archive.main([
        "fetch", "witness", "--index", str(index), "--directory", str(destination)
    ]) == 1
    assert not destination.exists()
    assert not list(destination.parent.iterdir())
