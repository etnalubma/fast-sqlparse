"""Acquire/check unmodified upstream sources; never execute vendored test code."""

from __future__ import annotations

import argparse
import io
import json
import tarfile
import urllib.request
from pathlib import Path

from benchmarks.corpus import DATA, UPSTREAM_COMMIT, digest, json_bytes

ROOT = DATA / "upstream"
ACTIVE_ROOT = DATA.parent / "reference-0.6.1" / "upstream"
ACTIVE_COMMIT = "09dbe1eec31ed1b3cd05366748865f11ba427d32"
ACTIVE_TAG = "b47c49f8f776f890f74648c8e4602adb4f1326f1"
ACTIVE_PROVENANCE_SHA256 = (
    "07a158d984812f6122ab523e037a9f015e7fa9e4d09b8efc5f2e142dbecbe040"
)
PROVENANCE_SHA256 = "85324d43332795bed4adcb20e76ea1fbda3fa9be1e90b16de43d8a1431b2d517"
URL = f"https://codeload.github.com/andialbrecht/sqlparse/tar.gz/{UPSTREAM_COMMIT}"
SOURCES = (
    "LICENSE",
    "sqlparse/lexer.py",
    "sqlparse/keywords.py",
    "sqlparse/engine/statement_splitter.py",
    "tests/test_tokenize.py",
    "tests/test_keywords.py",
    "tests/test_split.py",
    "tests/test_regressions.py",
    "tests/test_dos_prevention.py",
    "tests/conftest.py",
)


def acquire(*, active: bool = False) -> None:
    root = ACTIVE_ROOT if active else ROOT
    commit = ACTIVE_COMMIT if active else UPSTREAM_COMMIT
    url = f"https://codeload.github.com/andialbrecht/sqlparse/tar.gz/{commit}"
    if root.exists():
        raise FileExistsError("upstream sources already acquired; use check")
    with urllib.request.urlopen(url, timeout=60) as response:
        archive = response.read()
    files = []
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as source:
        for member in source.getmembers():
            relative = member.name.partition("/")[2]
            if not member.isfile() or not (
                relative in SOURCES or relative.startswith("tests/files/")
            ):
                continue
            path = Path(relative)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(f"unsafe upstream path: {relative}")
            with source.extractfile(member) as stream:
                raw = stream.read()
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            files.append({"path": relative, "bytes": len(raw), "sha256": digest(raw)})
    missing = set(SOURCES) - {entry["path"] for entry in files}
    if missing:
        raise ValueError(f"missing upstream sources: {missing}")
    (root / "provenance.json").write_bytes(
        json_bytes(
            {
                "project": "https://github.com/andialbrecht/sqlparse",
                "version": "0.6.1" if active else "0.6.0",
                "tag_object": ACTIVE_TAG
                if active
                else "5172fd0b3c5fec4a4587c2c14a29c53225c9915d",
                "commit": commit,
                "archive_url": url,
                "archive_sha256": digest(archive),
                "license": "BSD-3-Clause; see unmodified LICENSE",
                "files": sorted(files, key=lambda entry: entry["path"]),
            }
        )
    )
    check()


def check_inventory(root: Path, version: str, commit: str, expected_hash: str) -> None:
    raw = (root / "provenance.json").read_bytes()
    if digest(raw) != expected_hash:
        raise ValueError("upstream inventory drift")
    manifest = json.loads(raw)
    if manifest["commit"] != commit or manifest["version"] != version:
        raise ValueError("upstream version drift")
    for entry in manifest["files"]:
        raw = (root / entry["path"]).read_bytes()
        if digest(raw) != entry["sha256"] or len(raw) != entry["bytes"]:
            raise ValueError(f"upstream source drift: {entry['path']}")


def check() -> None:
    check_inventory(ROOT, "0.6.0", UPSTREAM_COMMIT, PROVENANCE_SHA256)
    check_inventory(ACTIVE_ROOT, "0.6.1", ACTIVE_COMMIT, ACTIVE_PROVENANCE_SHA256)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("acquire", "check"))
    parser.add_argument(
        "--active", action="store_true", help="acquire the 0.6.1 source inventory"
    )
    args = parser.parse_args()
    acquire(active=args.active) if args.command == "acquire" else check()


if __name__ == "__main__":
    main()
