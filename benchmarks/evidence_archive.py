"""Explicit retrieval and offline integrity checks for commit-pinned evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]


def relative_path(value: str) -> Path:
    path = PurePosixPath(value)
    if (not path.parts or path.is_absolute() or ".." in path.parts
            or "\\" in value or str(path) != value):
        raise ValueError(f"invalid archive path: {value!r}")
    return Path(*path.parts)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_entry(index: Path, archive_id: str) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", archive_id):
        raise ValueError("invalid archive ID")
    data = json.loads(index.read_text(encoding="utf-8"))
    if data["schema"] != 1:
        raise ValueError("unsupported evidence index schema")
    entry = data["archives"][archive_id]
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", entry["repository"]):
        raise ValueError("invalid evidence repository")
    if not re.fullmatch(r"[0-9a-f]{40}", entry["commit"]):
        raise ValueError("evidence revision must be a full commit SHA")
    relative_path(entry["manifest"])
    return entry


def manifest_files(raw: bytes, entry: dict) -> dict[Path, str]:
    if sha256(raw) != entry["manifest_sha256"]:
        raise ValueError("archive manifest checksum mismatch")
    manifest = json.loads(raw)
    if manifest["schema"] != 1 or not manifest["files"]:
        raise ValueError("unsupported or empty archive manifest")
    files = {}
    for item in manifest["files"]:
        path = relative_path(item["path"])
        if path in files or path == relative_path(entry["manifest"]):
            raise ValueError(f"duplicate or self-referencing manifest path: {path}")
        if not re.fullmatch(r"[0-9a-f]{64}", item["sha256"]):
            raise ValueError(f"invalid file checksum: {path}")
        files[path] = item["sha256"]
    return files


def verify(directory: Path, entry: dict) -> int:
    if directory.is_symlink():
        raise ValueError("archive directory must not be a symbolic link")
    paths = list(directory.rglob("*"))
    if any(path.is_symlink() for path in paths):
        raise ValueError("archive contains symbolic links")
    manifest = relative_path(entry["manifest"])
    files = manifest_files((directory / manifest).read_bytes(), entry)
    actual = {path.relative_to(directory) for path in paths if path.is_file()}
    if actual != set(files) | {manifest}:
        raise ValueError("archive file inventory differs from the manifest")
    for relative, expected in files.items():
        if sha256((directory / relative).read_bytes()) != expected:
            raise ValueError(f"archive file checksum mismatch: {relative}")
    return len(files)


def unpack(tarball: Path, directory: Path, entry: dict) -> int:
    """Extract only a complete pinned inventory, without following archive links."""
    with tarfile.open(tarball) as archive:
        roots = set()
        files = {}
        for member in archive:
            path = relative_path(member.name.rstrip("/"))
            roots.add(path.parts[0])
            if member.isdir():
                continue
            if not member.isfile() or len(path.parts) < 2:
                raise ValueError("archive must contain regular files under one root")
            relative = Path(*path.parts[1:])
            if relative in files:
                raise ValueError(f"duplicate archive file: {relative}")
            files[relative] = member
        if len(roots) != 1:
            raise ValueError("archive must have exactly one root")
        manifest = relative_path(entry["manifest"])
        if manifest not in files:
            raise ValueError("archive is missing its manifest")
        with archive.extractfile(files[manifest]) as stream:
            expected = manifest_files(stream.read(), entry)
        if set(files) != set(expected) | {manifest}:
            raise ValueError("archive file inventory differs from the manifest")
        for relative, member in files.items():
            target = directory / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(member) as source, target.open("xb") as output:
                shutil.copyfileobj(source, output)
    return verify(directory, entry)


def fetch(directory: Path, entry: dict) -> int:
    if directory.exists() or directory.is_symlink():
        raise ValueError(f"fetch requires a fresh directory: {directory}")
    directory.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory.parent, prefix=".evidence-") as temp:
        temporary = Path(temp)
        tarball = temporary / "archive.tar.gz"
        with tarball.open("xb") as output:
            subprocess.run(
                ["gh", "api", f"repos/{entry['repository']}/tarball/{entry['commit']}"],
                stdout=output, check=True, timeout=300,
            )
        staging = temporary / "verified"
        count = unpack(tarball, staging, entry)
        staging.rename(directory)
    return count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("fetch", "verify"))
    parser.add_argument("archive_id")
    parser.add_argument(
        "--index", type=Path, required=True,
        help="Maintainer-supplied private evidence index (not distributed here)",
    )
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args(argv)
    try:
        entry = read_entry(args.index, args.archive_id)
        directory = args.directory or ROOT / "reports/evidence" / args.archive_id
        count = (fetch if args.command == "fetch" else verify)(directory, entry)
    except (OSError, ValueError, KeyError, TypeError, tarfile.TarError,
            subprocess.SubprocessError) as error:
        print(f"evidence archive: {error}", file=sys.stderr)
        return 1
    print(f"Verified {count} archived files: {directory}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
