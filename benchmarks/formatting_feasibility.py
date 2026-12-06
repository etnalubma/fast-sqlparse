"""Issue 52 formatting experiments, including sized single-statement trees.

The original multi-statement experiment is preserved in the companion module.
All output paths must be new; workers report failures to the parent evidence file.
"""

import argparse
import cProfile
import hashlib
import json
import os
import platform
import pstats
import statistics
import subprocess
import sys
import time
from pathlib import Path

import sqlparse

from benchmarks import formatting_feasibility_original as original

LARGE_SIZES = (2, 128, 512)
LIMIT_SIZE = 1024
LARGE_GOLDEN = (
    "SELECT t.col_0 + 0 AS value_0, t.col_1 + 1 AS value_1\n"
    "FROM orders t\nWHERE t.id = 1;"
)


def large_sql(size):
    columns = ", ".join(f"t.col_{i}+{i} as value_{i}" for i in range(size))
    return f"select {columns} from orders t where t.id=1;"


def case_sql(name, size):
    return large_sql(size) if name == "single_grouped" else original.workload(size)


def options(name):
    return original.CASES["grouped" if name == "single_grouped" else name]


def preflight():
    witnesses, errors, hashes = original.preflight()
    for size in LARGE_SIZES:
        sql = large_sql(size)
        public = original.observed(sqlparse.format, sql, options("single_grouped"))
        stack = original.observed(
            original.assembled_call, sql, options("single_grouped")
        )
        if public != stack or "output" not in public:
            errors.append(
                {
                    "case": "single_grouped",
                    "size": size,
                    "input": sql,
                    "public": public,
                    "stack": stack,
                }
            )
            continue
        output = public["output"]
        if size == 2 and output != LARGE_GOLDEN:
            errors.append(
                {
                    "case": "single_grouped",
                    "input": sql,
                    "expected": LARGE_GOLDEN,
                    "actual": output,
                }
            )
        hashes[f"single_grouped-{size}"] = original.digest(output)
        witnesses.append(
            {
                "case": "single_grouped",
                "columns": size,
                "statements": 1,
                "input_bytes": len(sql.encode()),
                "input_sha256": original.digest(sql),
                "output_bytes": len(output.encode()),
                "output_sha256": original.digest(output),
                **({"input": sql, "output": output} if size == 2 else {}),
            }
        )
    limit_sql = large_sql(LIMIT_SIZE)
    expected = {
        "exception": "SQLParseError",
        "message": "Maximum number of tokens exceeded (10000).",
    }
    public = original.observed(sqlparse.format, limit_sql, options("single_grouped"))
    stack = original.observed(
        original.assembled_call, limit_sql, options("single_grouped")
    )
    witness = {
        "case": "single_grouped_limit",
        "columns": LIMIT_SIZE,
        "input": limit_sql,
        "options": options("single_grouped"),
        "expected": expected,
        "public": public,
        "stack": stack,
    }
    witnesses.append(witness)
    if public != expected or stack != expected:
        errors.append(witness)
    return witnesses, errors, hashes


def child(name, size, expected):
    sql = case_sql(name, size)
    sqlparse.format("select 1;")
    baseline = original.rss_bytes()
    start = time.perf_counter()
    result = sqlparse.format(sql, **options(name))
    elapsed = time.perf_counter() - start
    record = {
        "seconds": elapsed,
        "baseline_rss_bytes": baseline,
        "peak_rss_bytes": original.rss_bytes(),
        "output_sha256": original.digest(result),
    }
    if record["output_sha256"] != expected:
        record["mismatch_output"] = result
    return record


def profile_large(size):
    profiler = cProfile.Profile()
    profiler.runcall(sqlparse.format, large_sql(size), **options("single_grouped"))
    categories = dict.fromkeys(
        ("lexer", "grouping", "objects", "filters", "splitter", "other"), 0.0
    )
    for (filename, _line, _function), (
        _cc,
        _nc,
        self_time,
        _cum,
        _callers,
    ) in pstats.Stats(profiler).stats.items():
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
        "columns": size,
        "exclusive_seconds": categories,
        "note": (
            "cProfile perturbs execution; builtins and rendering may appear in other."
        ),
    }


def run_worker(name, size, expected):
    command = [
        sys.executable,
        "-m",
        "benchmarks.formatting_feasibility",
        "--child",
        name,
        "--size",
        str(size),
        "--expected",
        expected,
    ]
    try:
        proc = subprocess.run(
            command, capture_output=True, text=True, timeout=120, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, {
            "command": command,
            "exception": type(exc).__name__,
            "message": str(exc),
            "stdout": getattr(exc, "stdout", None),
            "stderr": getattr(exc, "stderr", None),
        }
    failure = {
        "command": command,
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }
    if proc.returncode:
        return None, failure
    try:
        run = json.loads(proc.stdout)
        if not isinstance(run, dict) or any(
            key not in run
            for key in (
                "seconds",
                "baseline_rss_bytes",
                "peak_rss_bytes",
                "output_sha256",
            )
        ):
            raise ValueError("worker output is missing required fields")
    except (ValueError, TypeError) as exc:
        failure["exception"] = type(exc).__name__
        failure["message"] = str(exc)
        return None, failure
    if run["output_sha256"] != expected:
        failure["expected_sha256"] = expected
        failure["message"] = "worker output differs from preflight"
        return None, failure
    return run, None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--child", choices=(*original.CASES, "single_grouped"))
    parser.add_argument("--size", type=int)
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
    result = {
        "command": sys.argv,
        "cwd": os.getcwd(),
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "reference_version": sqlparse.__version__,
        "reference_path": str(package),
        "reference_python_sha256": {
            str(p.relative_to(package)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(package.rglob("*.py"))
        },
        "harness_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "original_harness_sha256": hashlib.sha256(
            Path(original.__file__).read_bytes()
        ).hexdigest(),
        "source_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "options": original.CASES | {"single_grouped": options("single_grouped")},
        "witnesses": witnesses,
        "errors": errors,
        "measurements": [],
        "profiles": {},
    }
    if not errors:
        for name, sizes in (
            ("lexical", original.SIZES),
            ("grouped", original.SIZES),
            ("single_grouped", LARGE_SIZES),
        ):
            for size in sizes:
                runs = []
                for _ in range(args.repeat):
                    run, failure = run_worker(name, size, hashes[f"{name}-{size}"])
                    if failure is not None:
                        errors.append({"case": name, "size": size, "worker": failure})
                        break
                    runs.append(run)
                if errors:
                    if runs:
                        result["measurements"].append(
                            {
                                "case": name,
                                "size": size,
                                "runs": runs,
                                "incomplete": True,
                            }
                        )
                    break
                times = [run["seconds"] for run in runs]
                result["measurements"].append(
                    {
                        "case": name,
                        "size": size,
                        "runs": runs,
                        "median_seconds": statistics.median(times),
                        "min_seconds": min(times),
                        "max_seconds": max(times),
                    }
                )
            if errors:
                break
        if not errors:
            result["profiles"] = {
                name: original.profile(name, 40) for name in original.CASES
            }
            result["profiles"]["single_grouped"] = profile_large(128)
    # TimeoutExpired may carry bytes even with text=True.
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(
            result,
            file,
            indent=2,
            ensure_ascii=False,
            default=lambda value: (
                value.decode(errors="replace")
                if isinstance(value, bytes)
                else str(value)
            ),
        )
        file.write("\n")
    if errors:
        raise SystemExit(f"experiment failed; witnesses saved in {args.output}")
    print(f"verified {len(witnesses)} observations; saved {args.output}")


if __name__ == "__main__":
    main()
