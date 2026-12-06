"""Prepare a standalone Cargo harness at an explicitly supplied NEW directory.

Does not fetch, install, or build anything. Build commands are in README.md.
"""

import argparse
import json
from pathlib import Path

from common import HERE, UPSTREAM_REV, verify_checkout

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--upstream-root", required=True, type=Path)
parser.add_argument("--build-dir", required=True, type=Path)
args = parser.parse_args()
upstream = verify_checkout(args.upstream_root, UPSTREAM_REV)
build = args.build_dir.resolve()
if build.exists():
    parser.error("build directory must be new; existing evidence is never overwritten")
if not build.parent.is_dir():
    parser.error("build directory parent must already exist")
build.mkdir()
(build / "src/bin").mkdir(parents=True)
(build / "Cargo.toml").write_text(
    (HERE / "Cargo.toml.in").read_text().replace("@UPSTREAM_PATH@", json.dumps(str(upstream)))
)
(build / "Cargo.lock").write_bytes((HERE / "Cargo.lock").read_bytes())
(build / "src/main.rs").write_bytes((HERE / "src/main.rs").read_bytes())
(build / "src/bin/splitter_probe.rs").write_text(
    (HERE / "src/bin/splitter_probe.rs")
    .read_text()
    .replace('"@SPLITTER_PATH@"', json.dumps(str(upstream / "src/engine/splitter.rs")))
)
print(build / "Cargo.toml")
