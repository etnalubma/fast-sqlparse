"""Small-input audit, adapted from the original audit.py (see provenance.json)."""

import ast
import collections
import json
import re
import subprocess

from common import arguments, runtime, save, tokens_normalized

args = arguments(__doc__)
ROOT, UP = args.fast_root, args.upstream_root
fast, sqlparse, verification, _, provenance = runtime(args)
verification_cases = verification.verification_cases
EXE = args.bin_dir / "sqlparse-reuse-harness"


def upstream(payload, timeout=10):
    try:
        p = subprocess.run(
            [str(EXE)],
            input=json.dumps(payload) + "\n",
            text=True,
            capture_output=True,
            timeout=timeout,
            check=True,
        )
        return json.loads(p.stdout)
    except subprocess.TimeoutExpired:
        return {"timeout": timeout}


def compare(case_id, sql, source):
    result = {"id": case_id, "sql": sql, "source": source}
    ref_tokens = list(sqlparse.lexer.tokenize(sql))
    u = upstream({"sql": sql})
    result["upstream"] = u
    result["up_tokens_equal"] = u.get("tokens") == tokens_normalized(ref_tokens)
    result["up_roundtrip"] = "".join(v for _, v in u.get("tokens", [])) == sql
    result["fast_tokens_equal"] = fast._tokenize_native(sql) == ref_tokens
    result["modes"] = []
    for strip in (False, True):
        expected = sqlparse.split(sql, strip_semicolon=strip)
        actual, backend = fast._split_with_backend(sql, strip_semicolon=strip)
        direct = fast._native.split(sql, strip)
        adapted = [
            s.strip().rstrip(";").rstrip() if strip else s.strip() for s in u.get("statements", [])
        ]
        result["modes"].append(
            {
                "strip": strip,
                "expected": expected,
                "up": adapted,
                "up_equal": adapted == expected and "statements" in u,
                "fast": actual,
                "backend": backend,
                "fast_equal": actual == expected,
                "direct": direct,
                "direct_equal": direct == expected,
            }
        )
    return result


def summary(rows):
    modes = [m for r in rows for m in r["modes"]]
    return {
        "inputs": len(rows),
        "mode_comparisons": len(modes),
        **{
            key: sum(r[key] for r in rows)
            for key in ("up_tokens_equal", "up_roundtrip", "fast_tokens_equal")
        },
        "up_panics": sum(bool(r["upstream"].get("panic")) for r in rows),
        "up_timeouts": sum("timeout" in r["upstream"] for r in rows),
        **{key: sum(m[key] for m in modes) for key in ("up_equal", "fast_equal", "direct_equal")},
        "routes": dict(collections.Counter(m["backend"] for m in modes)),
    }


edges = [
    "SELECT !; SELECT 2;",
    "SELECT 🙂; SELECT 2;",
    "SELECT é; SELECT 2;",
    "é🙂",
    "SELECT 名; SELECT 2;",
    "SELECT K; SELECT 2;",
    "SELECT ı; SELECT 2;",
    "SELECT [a;b]; SELECT 2;",
    "SELECT $$a;b$$; SELECT 2;",
    "SELECT 'unterminated; SELECT 2;",
    "SELECT \x00; SELECT 2;",
    "SELECT 1\nGO\nSELECT 2;",
    "SELECT 1\ngo\nSELECT 2;",
    "SELECT 1\nGO 2\nSELECT 2;",
    "SELECT 1; -- c\nSELECT 2;",
    "SELECT 1;\n-- c\nSELECT 2;",
    "SELECT 1; /* c */ SELECT 2;",
    "SELECT 1; --+ h\nSELECT 2;",
    "SELECT 1;\n",
    "\n",
    " \n ",
    "BEGIN SELECT 1; END; SELECT 2;",
    "BEGIN; SELECT 1; COMMIT;",
    "CREATE FUNCTION f() BEGIN FOR x IN y LOOP SELECT 1; END LOOP; END; SELECT 2;",
    "CREATE FUNCTION f() BEGIN IF x THEN SELECT 1; END  IF; END; SELECT 2;",
    "GRANT SELECT ON t TO u;",
    "DROP TABLE x;",
    "SELECT a IN (1);",
    "GROUP\tBY x",
    "SELECT 1e+2;",
    "SELECT 1.2.3;",
    "SELECT a->>b;",
    "SELECT _foo, abcdefghijklmnopqrstuvwxyz123456789;",
    "SELECT a\u0301;",
    "SELECT 1;\u001cSELECT 2;",
]

rows = [compare(c.id, c.sql, c.source) for c in verification_cases()]
edge_rows = [compare(f"edge/{i}", s, "audit source-derived probe") for i, s in enumerate(edges)]

# Supplement only: extract literals, never execute Rust test bodies.
existing = {c.sql for c in verification_cases()}
for p in (
    list((ROOT / "tests").glob("*.py"))
    + list((ROOT / "benchmarks").glob("*.py"))
    + list((ROOT / "benchmarks/acceptance-data/upstream/tests").glob("*.py"))
):
    for n in ast.walk(ast.parse(p.read_text())):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            existing.add(n.value)
literal = re.compile(r'r(?P<h>\#*)"(?P<raw>.*?)"(?P=h)|"(?P<normal>(?:\\.|[^"\\])*)"', re.S)
inventory = []
inputs = {}
for p in sorted((UP / "tests").glob("*.rs")):
    text = p.read_text()
    for binding in re.finditer(r"let sqls?\s*=\s*(.*?);(?=\s*(?:let |for |$))", text, re.S):
        for match in literal.finditer(binding.group(1)):
            if match.group("raw") is not None:
                s = match.group("raw")
            else:
                try:
                    s = ast.literal_eval('"' + match.group("normal").replace("\n", "\\n") + '"')
                except (SyntaxError, ValueError):
                    continue
            if not s:
                continue
            loc = (
                f"{p.relative_to(UP)}:{text[: binding.start(1) + match.start()].count(chr(10)) + 1}"
            )
            inventory.append({"sql": s, "source": loc, "exact_existing_literal": s in existing})
            inputs.setdefault(s, loc)
supplement = [compare(f"rust-literal/{i}", s, loc) for i, (s, loc) in enumerate(inputs.items())]
sequences = []
for seq in [
    ["SELECT 1;", "SELECT 2;"],
    ["(", "SELECT 1; SELECT 2;"],
    ["CREATE FUNCTION f() BEGIN SELECT 1;", "SELECT 2; SELECT 3;"],
]:
    sequences.append(
        {
            "inputs": seq,
            "actual": upstream({"sequence": seq}),
            "fresh": [upstream({"sql": s}).get("statements") for s in seq],
        }
    )
output = {
    "version": sqlparse.__version__,
    "provenance": provenance,
    "summary": {
        k: summary(v)
        for k, v in [("verification", rows), ("edges", edge_rows), ("rust_literals", supplement)]
    },
    "inventory": inventory,
    "verification": rows,
    "edges": edge_rows,
    "rust_literals": supplement,
    "sequences": sequences,
}
save(args.output, output)
print(json.dumps(output["summary"], indent=2))
