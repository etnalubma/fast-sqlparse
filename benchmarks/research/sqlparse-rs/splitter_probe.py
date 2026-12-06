"""Feed exact reference tokens to the unchanged upstream splitter (no lexer)."""

import json
import subprocess

from common import arguments, runtime, save, tokens_normalized

args = arguments(__doc__, input=True)
fast, sqlparse, _, _, provenance = runtime(args)
data = json.loads(args.input.read_text())
rows, payloads = [], []
for family in ("verification", "edges", "rust_literals"):
    for row in data[family]:
        tokens = list(sqlparse.lexer.tokenize(row["sql"]))
        assert fast._tokenize_native(row["sql"]) == tokens
        rows.append({"family": family, "id": row["id"], "sql": row["sql"]})
        payloads.append(json.dumps(tokens_normalized(tokens)))
proc = subprocess.run(
    [str(args.bin_dir / "splitter_probe")],
    input="\n".join(payloads) + "\n",
    text=True,
    capture_output=True,
    check=True,
    timeout=30,
)
outputs = [json.loads(line) for line in proc.stdout.splitlines()]
assert len(outputs) == len(rows)
for row, output in zip(rows, outputs, strict=True):
    row["modes"] = []
    for strip in (False, True):
        actual = [s.strip().rstrip(";").rstrip() if strip else s.strip() for s in output]
        expected = sqlparse.split(row["sql"], strip_semicolon=strip)
        row["modes"].append(
            {"strip": strip, "equal": actual == expected, "actual": actual, "expected": expected}
        )
summary = {}
for family in ("verification", "edges", "rust_literals"):
    modes = [m for r in rows if r["family"] == family for m in r["modes"]]
    summary[family] = {"comparisons": len(modes), "equal": sum(m["equal"] for m in modes)}
save(args.output, {"summary": summary, "rows": rows, "provenance": provenance})
print(json.dumps(summary, indent=2))
