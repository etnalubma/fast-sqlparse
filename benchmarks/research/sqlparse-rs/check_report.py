"""Offline check of the historical report's links, source ranges and headline totals."""

import argparse
import json
import re
from pathlib import Path

from common import FAST_REV, HERE, UPSTREAM_REV, verify_checkout

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--report", required=True, type=Path)
parser.add_argument("--fast-root", required=True, type=Path)
parser.add_argument("--upstream-root", required=True, type=Path)
args = parser.parse_args()
fast = verify_checkout(args.fast_root, FAST_REV)
upstream = verify_checkout(args.upstream_root, UPSTREAM_REV)
text = args.report.read_text()
definitions = dict(re.findall(r"^\[([^\]]+)\]: (\S+)$", text, re.M))
uses = set(re.findall(r"\]\[([^\]]+)\]", text))
assert uses <= definitions.keys(), uses - definitions.keys()
for key, url in definitions.items():
    if key.startswith("u-"):
        root, pin = upstream, UPSTREAM_REV
    elif key.startswith("f-"):
        root, pin = fast, FAST_REV
    else:
        root = fast / "benchmarks/acceptance-data/upstream"
        pin = "2f40da99b50d81135aecf96f6b08fcfa338a96de"
    path, anchor = url.split("/blob/" + pin + "/")[1].split("#")
    last = int(anchor.split("-")[-1].removeprefix("L"))
    assert last <= len((root / path).read_text().splitlines()), (key, last)
data = json.loads((HERE / "evidence/summary.json").read_text())
assert sum(r["mode_comparisons"] for r in data["summary"].values()) == 1094
assert sum(r["inputs"] for r in data["summary"].values()) == 547
assert sum(r["comparisons"] - r["equal"] for r in data["splitter_summary"].values()) == 47
assert all(line.rstrip() == line for line in text.splitlines())
print(f"Validated {len(definitions)} immutable references, source ranges and headline totals.")
