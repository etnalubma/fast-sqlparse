"""Compare a fresh reproduction to retained summaries and exact small witnesses."""

import argparse
import json
from pathlib import Path

from common import HERE, digest
from summarize_final import compact

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--audit", required=True, type=Path)
parser.add_argument("--probe", required=True, type=Path)
parser.add_argument("--frozen", type=Path, help="Optional full or selected frozen JSONL run")
args = parser.parse_args()
provenance = json.loads((HERE / "evidence/provenance.json").read_text())
for name, expected in provenance["retained_source_sha256"].items():
    assert digest(HERE / name) == expected, f"retained source changed: {name}"
summary, witnesses = compact(json.loads(args.audit.read_text()), json.loads(args.probe.read_text()))
assert summary == json.loads((HERE / "evidence/summary.json").read_text())
assert witnesses == json.loads((HERE / "evidence/witnesses.json").read_text())
if args.frozen:
    expected = {r["id"]: r for r in json.loads((HERE / "evidence/frozen.json").read_text())}
    rows = [json.loads(line) for line in args.frozen.read_text().splitlines()]
    assert rows and len({r["id"] for r in rows}) == len(rows)
    for row in rows:
        assert row == expected[row["id"]], row["id"]
    print(f"Frozen rows equal: {len(rows)}/12 (timeouts are machine-dependent)")
print(
    "All 547 inputs / 1094 mode comparisons, inventory, sequences, selected witnesses, "
    "and isolated splitter summaries match retained evidence."
)
