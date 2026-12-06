"""Issue 52: reproducible, reference-only formatting feasibility experiment.

Run as a module; the JSON output must be a new path. This is not an acceptance
benchmark and the independently assembled stack uses the same upstream filters.
"""

import argparse
import cProfile
import hashlib
import json
import os
import platform
import pstats
import resource
import statistics
import subprocess
import sys
import time
from pathlib import Path

import sqlparse
from sqlparse import engine, filters, formatter

SQL = (
    "select café, amount+2, 'abcdefghij' as label from orders -- note\n"
    "where id=1;\nselect name from t where id=2;"
)
CASES = {
    "lexical": {
        "keyword_case": "upper",
        "identifier_case": "lower",
        "truncate_strings": 6,
    },
    "grouped": {
        "keyword_case": "upper",
        "reindent": True,
        "use_space_around_operators": True,
        "strip_comments": True,
        "wrap_after": 30,
    },
}
GOLDEN = {
    "lexical": "SELECT café, amount+2, 'abcdef[...]' AS label FROM orders -- note\nWHERE id=1;\n"
    "SELECT name FROM t WHERE id=2;",
    "grouped": "SELECT café, amount + 2,\n       'abcdefghij' AS label\n"
    "FROM orders\nWHERE id = 1;\n\n\n"
    "SELECT name\nFROM t\nWHERE id = 2;",
}
FAILURES = [
    ({"right_margin": 20}, "NotImplementedError", ""),
    ({"keyword_case": "sideways"}, "SQLParseError", "Invalid value for keyword_case: 'sideways'"),
    ({"right_margin": 5}, "SQLParseError", "right_margin requires an integer > 10"),
]
SIZES = (1, 40, 400)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def workload(size):
    return "\n".join([SQL] * size)


def assembled(sql, options):
    """Assemble the documented upstream stack, independent of format's wrapper."""
    stack = engine.FilterStack()
    formatter.build_filter_stack(stack, formatter.validate_options(dict(options)))
    stack.postprocess.append(filters.SerializerUnicode())
    return "".join(stack.run(sql))


def observed(call, sql, options):
    try:
        return {"output": call(sql, **options)}
    except Exception as exc:  # Record the actual reference failure, including its message.
        return {"exception": type(exc).__name__, "message": str(exc)}


def assembled_call(sql, **options):
    return assembled(sql, options)


def preflight():
    witnesses = []
    errors = []
    hashes = {}
    for name, options in CASES.items():
        for size in SIZES:
            sql = workload(size)
            public = observed(sqlparse.format, sql, options)
            stack = observed(assembled_call, sql, options)
            if public != stack or "output" not in public:
                errors.append(
                    {
                        "case": name,
                        "size": size,
                        "input": sql,
                        "options": options,
                        "public": public,
                        "stack": stack,
                    }
                )
                continue
            output = public["output"]
            if size == 1 and output != GOLDEN[name]:
                errors.append(
                    {
                        "case": name,
                        "input": sql,
                        "options": options,
                        "expected": GOLDEN[name],
                        "actual": output,
                    }
                )
            hashes[f"{name}-{size}"] = digest(output)
            witnesses.append(
                {
                    "case": name,
                    "repetitions": size,
                    "statements": size * 2,
                    "input_bytes": len(sql.encode()),
                    "input_sha256": digest(sql),
                    "output_bytes": len(output.encode()),
                    "output_sha256": digest(output),
                    **({"input": sql, "output": output} if size == 1 else {}),
                }
            )
    for options, kind, message in FAILURES:
        public = observed(sqlparse.format, SQL, options)
        stack = observed(assembled_call, SQL, options)
        expected = {"exception": kind, "message": message}
        witness = {
            "input": SQL,
            "options": options,
            "expected": expected,
            "public": public,
            "stack": stack,
        }
        witnesses.append(witness)
        if public != expected or stack != expected:
            errors.append(witness)
    return witnesses, errors, hashes


def rss_bytes():
    # Linux resets VmHWM on exec; getrusage can retain the pre-exec parent's peak.
    if sys.platform == "linux":
        for line in Path("/proc/self/status").read_text().splitlines():
            if line.startswith("VmHWM:"):
                return int(line.split()[1]) * 1024
        raise RuntimeError("/proc/self/status has no VmHWM")
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value if sys.platform == "darwin" else value * 1024


def child(name, size, expected):
    sql = workload(size)
    # Warm lexer initialization outside timing; keep baseline and peak in the same process.
    sqlparse.format("select 1;")
    baseline = rss_bytes()
    start = time.perf_counter()
    result = sqlparse.format(sql, **CASES[name])
    elapsed = time.perf_counter() - start
    record = {
        "seconds": elapsed,
        "baseline_rss_bytes": baseline,
        "peak_rss_bytes": rss_bytes(),
        "output_sha256": digest(result),
    }
    if record["output_sha256"] != expected:
        record["mismatch_output"] = result
    return record


def profile(name, size):
    profiler = cProfile.Profile()
    profiler.runcall(sqlparse.format, workload(size), **CASES[name])
    categories = {
        key: 0.0 for key in ("lexer", "grouping", "objects", "filters", "splitter", "other")
    }
    for (filename, _line, _function), (_cc, _nc, self_time, _cum, _callers) in pstats.Stats(
        profiler
    ).stats.items():
        path = filename.replace("\\", "/")
        if path.endswith("/lexer.py"):
            category = "lexer"
        elif path.endswith("/engine/grouping.py"):
            category = "grouping"
        elif path.endswith("/sql.py"):
            category = "objects"
        elif "/filters/" in path:
            category = "filters"
        elif path.endswith("/engine/statement_splitter.py"):
            category = "splitter"
        else:
            category = "other"
        categories[category] += self_time
    return {
        "repetitions": size,
        "exclusive_seconds": categories,
        "note": "cProfile perturbs execution; builtins and rendering may appear in other.",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--child", choices=CASES)
    parser.add_argument("--size", type=int, choices=SIZES)
    parser.add_argument("--expected")
    args = parser.parse_args()
    if sqlparse.__version__ != "0.6.1":
        raise SystemExit("requires sqlparse 0.6.1")
    if args.child:
        if args.size is None or args.expected is None:
            parser.error("--child requires --size and --expected")
        print(json.dumps(child(args.child, args.size, args.expected)))
        return
    if args.output is None or args.repeat < 1:
        parser.error("--output and a positive --repeat are required")
    if args.output.exists():
        raise SystemExit("output already exists; choose a fresh path")
    witnesses, errors, hashes = preflight()
    package = Path(sqlparse.__file__).parent
    package_hashes = {
        str(p.relative_to(package)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(package.rglob("*.py"))
    }
    result = {
        "command": sys.argv,
        "cwd": os.getcwd(),
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "reference_version": sqlparse.__version__,
        "reference_path": str(package),
        "reference_python_sha256": package_hashes,
        "harness_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "source_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "options": CASES,
        "witnesses": witnesses,
        "preflight_errors": errors,
        "measurements": [],
        "profiles": {},
    }
    if not errors:
        for name in CASES:
            for size in SIZES:
                runs = []
                for _ in range(args.repeat):
                    proc = subprocess.run(
                        [
                            sys.executable,
                            "-m",
                            "benchmarks.formatting_feasibility",
                            "--child",
                            name,
                            "--size",
                            str(size),
                            "--expected",
                            hashes[f"{name}-{size}"],
                        ],
                        check=True,
                        capture_output=True,
                        text=True,
                    )
                    run = json.loads(proc.stdout)
                    if run["output_sha256"] != hashes[f"{name}-{size}"]:
                        errors.append(
                            {
                                "case": name,
                                "size": size,
                                "child": run,
                                "expected_sha256": hashes[f"{name}-{size}"],
                            }
                        )
                    runs.append(run)
                times = [run["seconds"] for run in runs]
                result["measurements"].append(
                    {
                        "case": name,
                        "repetitions": size,
                        "runs": runs,
                        "median_seconds": statistics.median(times),
                        "min_seconds": min(times),
                        "max_seconds": max(times),
                    }
                )
        if not errors:
            result["profiles"] = {name: profile(name, 40) for name in CASES}
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(result, file, indent=2, ensure_ascii=False)
        file.write("\n")
    if errors:
        raise SystemExit(f"comparison failed; witnesses saved in {args.output}")
    print(f"verified {len(witnesses)} observations; saved {args.output}")


if __name__ == "__main__":
    main()
