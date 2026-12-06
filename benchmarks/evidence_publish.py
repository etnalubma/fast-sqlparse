"""Prepare and verify lossless, size-bounded evidence archive bundles."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

from benchmarks import evidence_archive

DEFAULT_LIMIT = 100_000_000


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encoded_path(path: Path) -> Path:
    return Path(f"{path}.gz")


def encode_file(raw: bytes, relative: str, limit: int) -> dict:
    original = Path(relative)
    stored = encoded_path(original) if len(raw) > limit else original
    payload = (
        gzip.compress(raw, compresslevel=9, mtime=0)
        if stored != original
        else raw
    )
    if len(payload) > limit:
        raise ValueError(f"losslessly encoded file still exceeds limit: {relative}")
    return {
        "original_path": relative,
        "stored_path": stored.as_posix(),
        "original_bytes": len(raw),
        "stored_bytes": len(payload),
        "original_sha256": digest(raw),
        "stored_sha256": digest(payload),
        "encoding": "gzip" if stored != original else "identity",
        "payload": payload,
    }


def metadata_paths(archive_id: str) -> tuple[Path, Path, Path]:
    evidence_archive.relative_path(f"manifests/{archive_id}.json")
    return (
        Path("manifests") / f"{archive_id}-publication.json",
        Path("manifests") / f"{archive_id}-bundle.json",
        Path("manifests") / f"{archive_id}.json",
    )


def write_limited(path: Path, data: bytes, limit: int) -> None:
    if len(data) > limit:
        raise ValueError(f"generated file exceeds size limit: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def require_disjoint(first: Path, second: Path) -> None:
    first_resolved = first.resolve()
    second_resolved = second.resolve()
    if (
        first_resolved == second_resolved
        or first_resolved in second_resolved.parents
        or second_resolved in first_resolved.parents
    ):
        raise ValueError(f"paths must not overlap: {first} and {second}")


def files_under(source: Path) -> list[Path]:
    if not source.is_dir() or source.is_symlink():
        raise ValueError("source must be an existing, non-symlink directory")
    paths = sorted(source.rglob("*"))
    if any(path.is_symlink() for path in paths):
        raise ValueError("source contains symbolic links")
    return [path for path in paths if path.is_file()]


def plan(source: Path, limit: int) -> list[dict]:
    if limit <= 0:
        raise ValueError("file-size limit must be positive")
    entries = []
    for path in files_under(source):
        relative = path.relative_to(source).as_posix()
        evidence_archive.relative_path(relative)
        entry = encode_file(path.read_bytes(), relative, limit)
        entry.pop("payload")
        entries.append(entry)
    if not entries:
        raise ValueError("source inventory is empty")
    return entries


def prepare(
    source: Path,
    archive: Path,
    output: Path,
    limit: int,
    archive_id: str = "bundle",
    prior_archive: Path | None = None,
    prior_entry: dict | None = None,
) -> dict:
    if (
        archive.exists()
        or archive.is_symlink()
        or output.exists()
        or output.is_symlink()
    ):
        raise ValueError("archive and fresh-output destinations must not already exist")
    require_disjoint(source, archive)
    require_disjoint(source, output)
    require_disjoint(archive, output)
    inventory = plan(source, limit)
    publication_rel, bundle_rel, repository_rel = metadata_paths(archive_id)
    if (prior_archive is None) != (prior_entry is None):
        raise ValueError(
            "prior archive and its pinned index entry must be supplied together"
        )
    prior_files = {}
    if prior_archive is not None and prior_entry is not None:
        require_disjoint(prior_archive, archive)
        require_disjoint(prior_archive, output)
        require_disjoint(prior_archive, source)
        evidence_archive.verify(prior_archive, prior_entry)
        prior_files = {
            path.relative_to(prior_archive).as_posix(): path.read_bytes()
            for path in prior_archive.rglob("*")
            if path.is_file()
        }
    for metadata_path in (publication_rel, bundle_rel, repository_rel):
        if metadata_path.as_posix() in prior_files:
            raise ValueError(f"archive ID already exists: {metadata_path.as_posix()}")
    reserved_paths = {
        publication_rel.as_posix(),
        bundle_rel.as_posix(),
        repository_rel.as_posix(),
    }

    payloads = {}
    bundle_files = []
    for item in inventory:
        relative = item["stored_path"]
        if relative in reserved_paths:
            raise ValueError(
                f"source path conflicts with generated metadata: {relative}"
            )
        if relative in prior_files:
            raise ValueError(
                f"new bundle path collides with retained archive: {relative}"
            )
        encoded = encode_file(
            (source / item["original_path"]).read_bytes(),
            item["original_path"],
            limit,
        )
        if (
            encoded["stored_path"] != item["stored_path"]
            or encoded["stored_sha256"] != item["stored_sha256"]
        ):
            raise ValueError(f"source changed after preflight: {item['original_path']}")
        payloads[relative] = encoded["payload"]
        bundle_files.append(
            {"path": relative, "sha256": item["stored_sha256"]}
        )

    publication_bytes = (
        json.dumps({"schema": 1, "files": inventory}, indent=2, sort_keys=True)
        + "\n"
    ).encode()
    bundle_bytes = (
        json.dumps({"schema": 1, "files": bundle_files}, indent=2, sort_keys=True)
        + "\n"
    ).encode()
    new_bytes = {
        **payloads,
        publication_rel.as_posix(): publication_bytes,
        bundle_rel.as_posix(): bundle_bytes,
    }
    all_file_bytes = {**prior_files, **new_bytes}
    for relative, content in all_file_bytes.items():
        if len(content) > limit:
            raise ValueError(f"archive file exceeds size limit: {relative}")
    repository_files = [
        {"path": relative, "sha256": digest(content)}
        for relative, content in sorted(all_file_bytes.items())
    ]
    repository_bytes = (
        json.dumps(
            {"schema": 1, "files": repository_files},
            indent=2,
            sort_keys=True,
        )
        + "\n"
    ).encode()
    if len(repository_bytes) > limit:
        raise ValueError(f"generated file exceeds size limit: {repository_rel}")

    try:
        if prior_archive is not None:
            shutil.copytree(prior_archive, archive, symlinks=True)
        else:
            archive.mkdir(parents=True)
        for relative, content in new_bytes.items():
            write_limited(archive / relative, content, limit)
        write_limited(archive / repository_rel, repository_bytes, limit)
        repository_hash = digest(repository_bytes)
        restored = restore(archive, output, archive_id, repository_hash)
        return {
            "files": len(inventory),
            "original_bytes": sum(item["original_bytes"] for item in inventory),
            "archive": str(archive),
            "output": str(output),
            "restored_files": restored,
            "bundle_manifest_sha256": digest(bundle_bytes),
            "repository_manifest_sha256": repository_hash,
        }
    except BaseException:
        shutil.rmtree(archive, ignore_errors=True)
        shutil.rmtree(output, ignore_errors=True)
        raise


def restore(
    archive: Path,
    destination: Path,
    archive_id: str,
    expected_manifest_sha256: str,
) -> int:
    if destination.exists() or destination.is_symlink():
        raise ValueError("restoration destination must be fresh")
    require_disjoint(archive, destination)
    if archive.is_symlink() or any(path.is_symlink() for path in archive.rglob("*")):
        raise ValueError("stored archive must not contain symbolic links")
    publication_rel, bundle_rel, repository_rel = metadata_paths(archive_id)
    repository_entry = {
        "manifest": repository_rel.as_posix(),
        "manifest_sha256": expected_manifest_sha256,
    }
    evidence_archive.verify(archive, repository_entry)
    publication_path = archive / publication_rel
    publication = json.loads(publication_path.read_text())
    if publication.get("schema") != 1 or not publication.get("files"):
        raise ValueError("unsupported or empty publication inventory")
    records = publication["files"]
    originals: set[str] = set()
    stored: set[str] = set()
    decoded: list[tuple[Path, bytes]] = []
    for item in records:
        original = evidence_archive.relative_path(item["original_path"])
        stored_path = evidence_archive.relative_path(item["stored_path"])
        if item["original_path"] in originals or item["stored_path"] in stored:
            raise ValueError("duplicate original or stored path")
        originals.add(item["original_path"])
        stored.add(item["stored_path"])
        payload = (archive / stored_path).read_bytes()
        if (
            len(payload) != item["stored_bytes"]
            or digest(payload) != item["stored_sha256"]
        ):
            raise ValueError(f"stored bytes mismatch: {stored_path}")
        raw = gzip.decompress(payload) if item["encoding"] == "gzip" else payload
        if len(raw) != item["original_bytes"] or digest(raw) != item["original_sha256"]:
            raise ValueError(f"original bytes mismatch: {original}")
        decoded.append((original, raw))
    bundle_manifest = json.loads((archive / bundle_rel).read_text())
    expected_bundle = {
        "schema": 1,
        "files": [
            {"path": item["stored_path"], "sha256": item["stored_sha256"]}
            for item in records
        ],
    }
    if bundle_manifest != expected_bundle:
        raise ValueError("bundle manifest differs from publication inventory")
    destination.mkdir(parents=True)
    for relative, raw in decoded:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    return len(decoded)


def restore_existing_bundle(
    archive: Path,
    bundle_path: str,
    destination: Path,
    entry: dict,
) -> int:
    """Verify an indexed historical repository and restore its original bundle files."""
    evidence_archive.verify(archive, entry)
    bundle_root = archive / evidence_archive.relative_path(bundle_path)
    require_disjoint(archive, destination)
    publication = json.loads((bundle_root / "publication.json").read_text())
    if publication.get("schema") != 1 or not publication.get("original_files"):
        raise ValueError("unsupported or empty historical publication inventory")
    records = publication["original_files"]
    decoded = []
    originals: set[str] = set()
    for item in records:
        original = evidence_archive.relative_path(item["path"])
        stored = evidence_archive.relative_path(item["stored_path"])
        if item["path"] in originals:
            raise ValueError(f"duplicate original path: {original}")
        originals.add(item["path"])
        payload = (bundle_root / stored).read_bytes()
        if digest(payload) != item["stored_sha256"]:
            raise ValueError(f"historical stored checksum mismatch: {stored}")
        raw = gzip.decompress(payload) if item["encoding"] == "gzip" else payload
        if (
            len(raw) != item["bytes"]
            or digest(raw) != item["sha256"]
        ):
            raise ValueError(f"historical original checksum mismatch: {original}")
        decoded.append((original, raw))
    if destination.exists() or destination.is_symlink():
        raise ValueError("restoration destination must be fresh")
    destination.mkdir(parents=True)
    for relative, raw in decoded:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    return len(decoded)


def index_candidate(
    archive: Path,
    archive_id: str,
    repository: str,
    source_revision: str,
    bundle_manifest_sha256: str | None = None,
) -> dict:
    _publication, _bundle, repository_relative = metadata_paths(archive_id)
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repository):
        raise ValueError("repository must use owner/name form")
    if not re.fullmatch(r"[0-9a-f]{40}", source_revision):
        raise ValueError("measured-source revision must be a full commit SHA")
    manifest = archive / repository_relative
    raw = manifest.read_bytes()
    bundle_relative = metadata_paths(archive_id)[1]
    bundle_hash = digest((archive / bundle_relative).read_bytes())
    if bundle_manifest_sha256 and bundle_manifest_sha256 != bundle_hash:
        raise ValueError("bundle manifest checksum differs from the candidate input")
    evidence_archive.verify(
        archive,
        {
            "manifest": repository_relative.as_posix(),
            "manifest_sha256": digest(raw),
        },
    )
    return {
        "schema": 1,
        "archive_id": archive_id,
        "entry": {
            "repository": repository,
            "commit": None,
            "manifest": repository_relative.as_posix(),
            "manifest_sha256": digest(raw),
            "bundle_manifest_sha256": bundle_hash,
            "source_revision": source_revision,
            "source_note": (
                "Candidate only: replace commit after authorized publication; "
                "per-run measured-source fingerprints remain authoritative."
            ),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("plan", "prepare", "verify"):
        child = sub.add_parser(command)
        child.add_argument("--source", type=Path, required=True)
        child.add_argument("--archive", type=Path, required=command != "plan")
        child.add_argument("--output", type=Path, required=command != "plan")
        child.add_argument("--max-file-bytes", type=int, default=DEFAULT_LIMIT)
        child.add_argument("--archive-id", default="bundle")
        if command == "prepare":
            child.add_argument("--prior-archive", type=Path)
            child.add_argument("--prior-index", type=Path)
            child.add_argument("--prior-id")
        if command == "verify":
            child.add_argument("--manifest-sha256", required=True)
    candidate = sub.add_parser("index-candidate")
    candidate.add_argument("--archive", type=Path, required=True)
    candidate.add_argument("--archive-id", required=True)
    candidate.add_argument("--repository", required=True)
    candidate.add_argument("--source-revision", required=True)
    candidate.add_argument("--bundle-manifest-sha256")
    candidate.add_argument("--output", type=Path, required=True)
    historical = sub.add_parser("restore-existing")
    historical.add_argument("--index", type=Path, required=True)
    historical.add_argument("--archive-id", required=True)
    historical.add_argument("--bundle-path", required=True)
    historical.add_argument("--directory", type=Path, required=True)
    historical.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "index-candidate":
            if args.output.exists() or args.output.is_symlink():
                raise ValueError("candidate output must be fresh")
            require_disjoint(args.archive, args.output)
            candidate = index_candidate(
                args.archive,
                args.archive_id,
                args.repository,
                args.source_revision,
                args.bundle_manifest_sha256,
            )
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(
                json.dumps(candidate, indent=2, sort_keys=True) + "\n"
            )
            print(json.dumps(candidate, indent=2))
        elif args.command == "restore-existing":
            entry = evidence_archive.read_entry(args.index, args.archive_id)
            restored = restore_existing_bundle(
                args.directory,
                args.bundle_path,
                args.output,
                entry,
            )
            print(f"Restored {restored} historical original files into {args.output}")
        elif args.command == "plan":
            print(
                json.dumps(
                    {"files": plan(args.source, args.max_file_bytes)}, indent=2
                )
            )
        elif args.command == "prepare":
            prior_values = (args.prior_archive, args.prior_index, args.prior_id)
            if any(prior_values) and not all(prior_values):
                raise ValueError(
                    "prior archive, index and archive ID must be provided together"
                )
            prior_entry = (
                evidence_archive.read_entry(args.prior_index, args.prior_id)
                if args.prior_index
                else None
            )
            print(
                json.dumps(
                    prepare(
                        args.source,
                        args.archive,
                        args.output,
                        args.max_file_bytes,
                        args.archive_id,
                        args.prior_archive,
                        prior_entry,
                    ),
                    indent=2,
                )
            )
        else:
            if args.output.exists() or args.output.is_symlink():
                raise ValueError("verification output must be fresh")
            require_disjoint(args.source, args.output)
            records = plan(args.source, args.max_file_bytes)
            count = restore(
                args.archive,
                args.output,
                args.archive_id,
                args.manifest_sha256,
            )
            if records != plan(args.output, args.max_file_bytes):
                raise ValueError(
                    "restored source inventory differs from requested source"
                )
            print(f"Verified and restored {count} original files into {args.output}")
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        EOFError,
        gzip.BadGzipFile,
    ) as error:
        print(f"evidence publication: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
