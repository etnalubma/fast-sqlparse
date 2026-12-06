"""Lossless publication preparation rejects incomplete or unsafe inventories."""

import gzip
import hashlib
import json
import shutil

import pytest

from benchmarks import evidence_archive, evidence_publish


def test_prepare_packages_large_files_and_restores_exact_bytes(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    raw = b"line with exact bytes\r\n" * 1000
    (source / "observer.log").write_bytes(raw)
    (source / "empty.txt").write_bytes(b"")
    archive, output = tmp_path / "archive", tmp_path / "restored"
    result = evidence_publish.prepare(
        source, archive, output, limit=1000, archive_id="test-bundle"
    )
    packed = archive / "observer.log.gz"
    assert gzip.decompress(packed.read_bytes()) == raw
    assert (output / "observer.log").read_bytes() == raw
    assert (output / "empty.txt").read_bytes() == b""
    assert result["files"] == 2
    publication = json.loads(
        (archive / "manifests/test-bundle-publication.json").read_text()
    )
    assert publication["files"][0]["original_sha256"]
    assert (archive / "manifests/test-bundle-bundle.json").is_file()
    assert (archive / "manifests/test-bundle.json").is_file()
    candidate = evidence_publish.index_candidate(
        archive,
        "test-bundle",
        "example/evidence",
        "a" * 40,
        result["bundle_manifest_sha256"],
    )
    assert candidate["entry"]["commit"] is None
    assert evidence_archive.verify(archive, candidate["entry"]) == 4


@pytest.mark.parametrize("failure", ["corrupt", "missing", "extra"])
def test_restore_rejects_bad_inventory_without_output(tmp_path, failure):
    source = tmp_path / "source"
    source.mkdir()
    (source / "capture").write_bytes(b"captured data" * 200)
    archive, output = tmp_path / "archive", tmp_path / "restored"
    result = evidence_publish.prepare(
        source, archive, output, limit=1500, archive_id="bad-bundle"
    )
    shutil.rmtree(output)
    stored = archive / "capture.gz"
    if failure == "corrupt":
        stored.write_bytes(stored.read_bytes() + b"x")
    elif failure == "missing":
        stored.unlink()
    else:
        (archive / "extra").write_text("extra")
    with pytest.raises((ValueError, OSError)):
        evidence_publish.restore(
            archive,
            output,
            "bad-bundle",
            result["repository_manifest_sha256"],
        )
    assert not output.exists()


def test_prepare_refuses_reused_destinations_and_source_symlinks(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "capture").write_text("data")
    archive, output = tmp_path / "archive", tmp_path / "output"
    evidence_publish.prepare(source, archive, output, limit=1500)
    with pytest.raises(ValueError, match="fresh"):
        evidence_publish.prepare(source, archive, output, limit=100)


def test_generated_manifests_are_subject_to_size_limit(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "capture").write_text("x")
    with pytest.raises(ValueError, match="file exceeds size limit"):
        evidence_publish.prepare(
            source, tmp_path / "archive", tmp_path / "restored", limit=32
        )


@pytest.mark.parametrize(
    "manifest_name", ["manifest-check-bundle.json", "manifest-check.json"]
)
def test_corrupted_manifests_fail_against_pinned_digest(tmp_path, manifest_name):
    source = tmp_path / "source"
    source.mkdir()
    (source / "capture").write_text("retained")
    archive, output = tmp_path / "archive", tmp_path / "restored"
    result = evidence_publish.prepare(
        source, archive, output, limit=2000, archive_id="manifest-check"
    )
    (archive / "manifests" / manifest_name).write_text("{}\n")
    shutil.rmtree(output)
    with pytest.raises(ValueError, match="checksum"):
        evidence_publish.restore(
            archive,
            output,
            "manifest-check",
            result["repository_manifest_sha256"],
        )
    assert not output.exists()


def test_prepare_preserves_a_verified_prior_bundle(tmp_path):
    old_source = tmp_path / "old-source"
    old_source.mkdir()
    (old_source / "benchmarks/old/capture.json").parent.mkdir(parents=True)
    old_bytes = b"original retained evidence\r\n"
    (old_source / "benchmarks/old/capture.json").write_bytes(old_bytes)
    old_archive, old_output = tmp_path / "old-archive", tmp_path / "old-output"
    old = evidence_publish.prepare(
        old_source, old_archive, old_output, 2000, "old-bundle"
    )
    prior_entry = {
        "manifest": "manifests/old-bundle.json",
        "manifest_sha256": old["repository_manifest_sha256"],
    }
    old_inventory = {
        path.relative_to(old_archive).as_posix(): path.read_bytes()
        for path in old_archive.rglob("*")
        if path.is_file()
    }

    new_source = tmp_path / "new-source"
    new_source.mkdir()
    (new_source / "benchmarks/new/capture.json").parent.mkdir(parents=True)
    (new_source / "benchmarks/new/capture.json").write_bytes(b"new evidence")
    new_archive, new_output = tmp_path / "new-archive", tmp_path / "new-output"
    new = evidence_publish.prepare(
        new_source,
        new_archive,
        new_output,
        2000,
        "new-bundle",
        old_archive,
        prior_entry,
    )
    new_entry = {
        "manifest": "manifests/new-bundle.json",
        "manifest_sha256": new["repository_manifest_sha256"],
    }
    assert evidence_archive.verify(new_archive, new_entry) == len(old_inventory) + 3
    assert (new_archive / "benchmarks/old/capture.json").read_bytes() == old_bytes
    assert {
        path.relative_to(old_archive).as_posix(): path.read_bytes()
        for path in old_archive.rglob("*")
        if path.is_file()
    } == old_inventory


def test_new_workflow_restores_a_legacy_retained_bundle(tmp_path):
    archive = tmp_path / "legacy-archive"
    bundle = archive / "benchmarks/issue-115-20261125"
    bundle.mkdir(parents=True)
    raw = b"historical capture\r\n"
    payload = gzip.compress(raw, mtime=0)
    stored_path = "reports/evidence/capture.log.gz"
    stored_file = bundle / stored_path
    stored_file.parent.mkdir(parents=True)
    stored_file.write_bytes(payload)
    publication = {
        "schema": 1,
        "original_files": [
            {
                "path": "reports/evidence/capture.log",
                "sha256": hashlib.sha256(raw).hexdigest(),
                "bytes": len(raw),
                "stored_path": stored_path,
                "stored_sha256": hashlib.sha256(payload).hexdigest(),
                "encoding": "gzip",
            }
        ],
    }
    (bundle / "publication.json").write_text(json.dumps(publication))
    relative_files = [
        {
            "path": file.relative_to(archive).as_posix(),
            "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
        }
        for file in bundle.rglob("*")
        if file.is_file()
    ]
    manifest = archive / "manifests/issue-115.json"
    manifest.parent.mkdir()
    manifest_bytes = json.dumps({"schema": 1, "files": relative_files}).encode()
    manifest.write_bytes(manifest_bytes)
    entry = {
        "manifest": "manifests/issue-115.json",
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
    }
    destination = tmp_path / "restored"
    assert evidence_publish.restore_existing_bundle(
        archive,
        "benchmarks/issue-115-20261125",
        destination,
        entry,
    ) == 1
    assert (destination / "reports/evidence/capture.log").read_bytes() == raw
