"""One-time explicit export from original experiment files, keeping only small data.

Also verifies the report's hashes before exporting. Never fetches or builds.
"""

import argparse
import json
from pathlib import Path

from common import FAST_REV, HERE, UPSTREAM_REV, digest, save
from summarize_final import compact

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--original-dir", required=True, type=Path)
parser.add_argument("--output-dir", required=True, type=Path)
args = parser.parse_args()
original = args.original_dir
validation = json.loads((original / "final-evidence-validation.json").read_text())
for name, expected in validation["hashes"].items():
    path = original / name
    if name in ("sqlparse-reuse-harness", "splitter_probe"):
        path = original / "target/release" / name
    assert digest(path) == expected, name
data = json.loads((original / "results-approved-canonical.json").read_text())
probe = json.loads((original / "splitter-probe-results.json").read_text())
summary, witnesses = compact(data, probe)
if args.output_dir.exists() and any(args.output_dir.iterdir()):
    parser.error("output directory must be new or empty")
args.output_dir.mkdir(exist_ok=True)
save(args.output_dir / "summary.json", summary)
save(args.output_dir / "witnesses.json", witnesses)
save(
    args.output_dir / "frozen.json",
    json.loads((original / "frozen-approved-complete.json").read_text()),
)
save(args.output_dir / "original-validation.json", validation)
save(
    args.output_dir / "provenance.json",
    {
        "report": "docs/sqlparse-rs-reuse-audit.md",
        "date": "2026-11-02",
        "upstream": {"url": "https://github.com/xxf098/sqlparse", "revision": UPSTREAM_REV},
        "fast": {"url": "https://github.com/etnalubma/fast-sqlparse", "revision": FAST_REV},
        "oracle": {"version": "0.6.0", "revision": "2f40da99b50d81135aecf96f6b08fcfa338a96de"},
        "original_hashes": validation["hashes"],
        "original_adapter_source_hashes": {
            str(p.relative_to(original)): digest(p)
            for p in sorted((original / "src").rglob("*.rs"))
        },
        "original_validator_hashes": {p.name: digest(p) for p in sorted(original.glob("*.py"))},
        "baseline_native_source_sha256": (
            "e655a27e8cafd2e7efef89ecf18c601de81ecb1d1512a701a42978fbff70f9ce"
        ),
        "baseline_extension_sha256": (
            "4102cf002385d310eeb556421c4873e1a6f3b7e2d44d5f55ffe239b0f3ec884c"
        ),
        "baseline_original_build_profile": "unknown",
        "transformations": [
            "audit.py: same extraction/comparisons; explicit paths/runtime verification/output",
            "frozen.py: explicit paths/cases, incremental JSONL, remove inventory printing",
            "splitter_probe.py: explicit paths; same token/transition comparisons",
            "Rust adapters: same behavior; splitter path substituted in standalone build directory",
            "validators: compact exact projections; offline provenance checks",
            "No upstream implementation vendored; splitter included unchanged from pinned clone",
        ],
        "retained_source_sha256": {
            str(p.relative_to(HERE)): digest(p)
            for pattern in ("*.py", "*.in", "Cargo.lock", "src/**/*.rs", "*.md", "LICENSE-*")
            for p in sorted(HERE.glob(pattern))
        },
    },
)
print("Retained summaries, 12 selected witnesses, frozen rows, original validation and provenance.")
