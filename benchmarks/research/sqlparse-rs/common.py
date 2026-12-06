"""Explicit, offline configuration and provenance for the retained audit."""

import argparse
import hashlib
import importlib
import json
import subprocess
import sys
from pathlib import Path

UPSTREAM_REV = "d0f12f2b4f72db1ad830d80c8508dffa9d5ad763"
FAST_REV = "05415dd36aace218b6d24630c6469686cd538d48"
HERE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_checkout(path, revision):
    path = Path(path).resolve(strict=True)
    actual = subprocess.check_output(
        ["git", "-C", str(path), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual != revision:
        raise ValueError(f"{path}: expected {revision}, got {actual}")
    dirty = subprocess.check_output(
        ["git", "-C", str(path), "status", "--porcelain", "--untracked-files=no"],
        text=True,
    )
    if dirty:
        raise ValueError(f"{path}: tracked checkout is modified: {dirty}")
    return path


def arguments(description, *, input=False, cases=False):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--fast-root", required=True, type=Path)
    parser.add_argument("--upstream-root", required=True, type=Path)
    parser.add_argument("--bin-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    if input:
        parser.add_argument("--input", required=True, type=Path)
    if cases:
        parser.add_argument("--case", action="append", help="Frozen case ID; repeatable")
    args = parser.parse_args()
    args.fast_root = verify_checkout(args.fast_root, FAST_REV)
    args.upstream_root = verify_checkout(args.upstream_root, UPSTREAM_REV)
    args.bin_dir = args.bin_dir.resolve(strict=True)
    if args.output.exists():
        parser.error(f"output already exists: {args.output}")
    return args


def runtime(args):
    # Work regardless of cwd, and reject an installed package from another checkout.
    sys.path[:0] = [str(args.fast_root / "python"), str(args.fast_root)]
    fast = importlib.import_module("fast_sqlparse")
    oracle = importlib.import_module("sqlparse")
    verification = importlib.import_module("benchmarks.verification")
    corpus = importlib.import_module("benchmarks.corpus")
    if oracle.__version__ != "0.6.0":
        raise ValueError(f"expected sqlparse 0.6.0, got {oracle.__version__}")
    if not Path(fast.__file__).resolve().is_relative_to(args.fast_root / "python"):
        raise ValueError(f"wrong fast_sqlparse import: {fast.__file__}")
    if fast._native is None or not Path(fast._native.__file__).resolve().is_relative_to(
        args.fast_root / "python"
    ):
        raise ValueError("native extension must load from the supplied checkout")
    for module in (verification, corpus):
        if not Path(module.__file__).resolve().is_relative_to(args.fast_root):
            raise ValueError(f"wrong benchmark import: {module.__file__}")
    provenance = json.loads(
        (args.fast_root / "benchmarks/acceptance-data/upstream/provenance.json").read_text()
    )
    for item in provenance["files"]:
        path = args.fast_root / "benchmarks/acceptance-data/upstream" / item["path"]
        if digest(path) != item["sha256"]:
            raise ValueError(f"reference inventory hash mismatch: {path}")
    info = {
        "fast_revision": FAST_REV,
        "upstream_revision": UPSTREAM_REV,
        "oracle_version": oracle.__version__,
        "oracle_path": oracle.__file__,
        "fast_path": fast.__file__,
        "extension_path": fast._native.__file__,
        "extension_sha256": digest(fast._native.__file__),
        "native_source_sha256": digest(args.fast_root / "src/lib.rs"),
        "python": sys.version,
        "reference_files_verified": len(provenance["files"]),
    }
    print(json.dumps({"runtime": info}), flush=True)
    return fast, oracle, verification, corpus, info


def tokens_normalized(tokens):
    # Exact flat identity; no parent-category equivalence.
    return [
        [
            str(t)
            .removeprefix("Token.")
            .replace("Text.Whitespace.", "")
            .replace("Text.Whitespace", "Whitespace")
            .replace("Literal.", "")
            .replace(".", "")
            .replace("GenericCommand", "Command"),
            value,
        ]
        for t, value in tokens
    ]


def save(path, data):
    with path.open("x") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
