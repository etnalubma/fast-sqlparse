"""Compact projection of the original artifacts; no imports/builds/network."""

import argparse
import collections
import json
from pathlib import Path

from common import save

FAMILIES = ("verification", "edges", "rust_literals")
WITNESSES = {f"edge/{i}" for i in (1, 5, 7, 11, 12, 18, 19, 21, 23, 24)}


def compact(data, probe):
    summary = {}
    for family in FAMILIES:
        rows = data[family]
        modes = [m for r in rows for m in r["modes"]]
        summary[family] = {
            "inputs": len(rows),
            "mode_comparisons": len(modes),
            **{
                k: sum(r[k] for r in rows)
                for k in ("up_tokens_equal", "up_roundtrip", "fast_tokens_equal")
            },
            "up_panics": sum(bool(r["upstream"].get("panic")) for r in rows),
            "up_timeouts": sum("timeout" in r["upstream"] for r in rows),
            **{k: sum(m[k] for m in modes) for k in ("up_equal", "fast_equal", "direct_equal")},
            "routes": dict(collections.Counter(m["backend"] for m in modes)),
        }
    assert data["summary"] == summary
    probe_summary = {}
    for family in FAMILIES:
        modes = [m for r in probe["rows"] if r["family"] == family for m in r["modes"]]
        probe_summary[family] = {"comparisons": len(modes), "equal": sum(m["equal"] for m in modes)}
    assert probe["summary"] == probe_summary
    inventory = {}
    for source in sorted({r["source"].split(":")[0] for r in data["inventory"]}):
        rows = [r for r in data["inventory"] if r["source"].split(":")[0] == source]
        unique = {r["sql"]: r for r in rows}
        inventory[source] = {
            "occurrences": len(rows),
            "unique": len(unique),
            "duplicate_unique": sum(r["exact_existing_literal"] for r in unique.values()),
        }
    unique = {r["sql"]: r for r in data["inventory"]}
    totals = {
        "occurrences": len(data["inventory"]),
        "unique": len(unique),
        "duplicate_unique": sum(r["exact_existing_literal"] for r in unique.values()),
    }
    selected = [r for r in data["edges"] if r["id"] in WITNESSES]
    selected += [r for r in data["rust_literals"] if not all(m["direct_equal"] for m in r["modes"])]
    ids = {r["id"] for r in selected}
    return {
        "summary": summary,
        "splitter_summary": probe_summary,
        "inventory": inventory,
        "inventory_totals": totals,
        "sequences": data["sequences"],
    }, {
        "description": (
            "Selected original rows, not minimized; both modes and full outputs retained."
        ),
        "comparisons": selected,
        "splitter_rows": [r for r in probe["rows"] if r["id"] in ids],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", required=True, type=Path)
    parser.add_argument("--probe", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    summary, witnesses = compact(
        json.loads(args.audit.read_text()), json.loads(args.probe.read_text())
    )
    args.output_dir.mkdir(exist_ok=False)
    save(args.output_dir / "summary.json", summary)
    save(args.output_dir / "witnesses.json", witnesses)
