#!/usr/bin/env python3
"""Seed S2's owned modules from the retained, hash-verified reference copy.

This is a one-time adoption helper, not a generator for maintained source files.
It refuses to overwrite existing modules.
"""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "benchmarks/successor-reference-0.6.1"
MODULES = ("tokens.py", "exceptions.py", "utils.py", "sql.py")


def main():
    manifest = json.loads((REFERENCE / "source-adoption.json").read_text())
    entries = {entry["reference_path"]: entry for entry in manifest["source_mapping"]}
    output = ROOT / "python/fast_sqlparse"
    sources = {}
    for name in MODULES:
        target = output / name
        if target.exists():
            raise FileExistsError(f"refusing to overwrite {target}")
        reference_path = f"sqlparse/{name}"
        raw = (REFERENCE / "upstream" / reference_path).read_bytes()
        expected = entries[reference_path]["reference_sha256"]
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"reference hash mismatch: {reference_path}")
        raw = raw.replace(b"from sqlparse import", b"from . import")
        sources[target] = raw.replace(
            b"from sqlparse.utils import", b"from .utils import"
        )
    for target, raw in sources.items():
        target.write_bytes(raw)


if __name__ == "__main__":
    main()
