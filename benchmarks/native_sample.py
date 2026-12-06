"""Sample direct native split leaf frames with GDB on Linux."""

from __future__ import annotations

import argparse
import contextlib
import datetime
import json
import math
import os
import platform
import signal
import subprocess
import sys
from collections import Counter
from pathlib import Path

import sqlparse

import fast_sqlparse
from benchmarks.acceptance import provenance, require_reference
from benchmarks.corpus import digest, load_case, load_manifest
from benchmarks.dispatch_profile import SHORT_INPUTS
from benchmarks.evidence_capture import write_json

ROOT = Path(__file__).resolve().parents[1]
MARKER = "NATIVE_SAMPLE_COUNTS="


def workload(case_id: str) -> str:
    if case_id.startswith("short_") and case_id[6:] in SHORT_INPUTS:
        return SHORT_INPUTS[case_id[6:]]
    for case in load_manifest()["cases"]:
        if case["id"] == case_id:
            return load_case(case)[0]
    raise ValueError(f"unknown case: {case_id}")


def preflight(case_id: str) -> str:
    require_reference()
    if fast_sqlparse._native is None:
        raise RuntimeError("native extension is required")
    sql = workload(case_id)
    if fast_sqlparse._tokenize_native(sql) != list(sqlparse.lexer.tokenize(sql)):
        raise RuntimeError(f"native token mismatch: {case_id}")
    for strip in (False, True):
        expected = sqlparse.split(sql, strip_semicolon=strip)
        if not strip and not case_id.startswith("short_"):
            case = next(c for c in load_manifest()["cases"] if c["id"] == case_id)
            if expected != load_case(case)[1]:
                raise RuntimeError(f"frozen reference output drift: {case_id}")
        actual, backend = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
        if backend != "native" or actual != expected:
            raise RuntimeError(f"split preflight failed: {case_id}, strip={strip}")
        if fast_sqlparse._native.split_if_supported(sql, strip) != expected:
            raise RuntimeError(f"binding preflight failed: {case_id}, strip={strip}")
    return sql


def gdb_script(samples: int) -> str:
    # Count only SIGALRM stops; a crash or early exit must not look like a profile.
    program = f'''import collections, json, gdb
counts = collections.Counter()
for index in range({samples}):
    if "SIGALRM" not in gdb.execute("info program", to_string=True):
        raise RuntimeError("inferior did not stop on SIGALRM")
    counts[gdb.newest_frame().name() or "<unknown>"] += 1
    if index + 1 < {samples}:
        gdb.execute("continue", to_string=True)
gdb.write({MARKER!r} + json.dumps(dict(counts), sort_keys=True) + "\\n")
'''
    return f"python exec({program!r})"


def parse_counts(log: str, samples: int) -> dict[str, int]:
    records = [
        line[len(MARKER) :] for line in log.splitlines() if line.startswith(MARKER)
    ]
    if len(records) != 1:
        raise ValueError("GDB did not emit exactly one completed sample record")
    counts = json.loads(records[0])
    if (
        not isinstance(counts, dict)
        or not all(
            isinstance(k, str) and type(v) is int and v > 0 for k, v in counts.items()
        )
        or sum(counts.values()) != samples
    ):
        raise ValueError("invalid or incomplete GDB sample counts")
    return dict(Counter(counts).most_common())


def run_gdb(command: list[str], log, timeout: float) -> int:
    """Bound the debugger and its inferior together, including on interruption."""
    with subprocess.Popen(
        command, stdout=log, stderr=subprocess.STDOUT, start_new_session=True
    ) as process:
        try:
            return process.wait(timeout=timeout)
        except BaseException:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            raise


def capture(
    case_id: str, samples: int, interval: float, timeout: float, output: Path
) -> None:
    for protected in (
        ROOT / "benchmarks/acceptance-data",
        ROOT / "benchmarks/reference-0.6.1",
        ROOT / "benchmarks/successor-reference-0.6.1",
    ):
        if output.resolve().is_relative_to(protected.resolve()):
            raise ValueError(f"output must be outside frozen data: {protected}")
    sql = preflight(case_id)
    extension = Path(fast_sqlparse._native.__file__).resolve()
    wrapper = Path(fast_sqlparse.__file__).resolve()
    package = (ROOT / "python/fast_sqlparse").resolve()
    if extension.parent != package or wrapper != package / "__init__.py":
        raise RuntimeError("package or extension is from another checkout")
    version = subprocess.run(
        ("gdb", "--version"), capture_output=True, text=True, check=True, timeout=10
    ).stdout.splitlines()[0]
    metadata = {
        **provenance(),
        "wrapper_path": str(wrapper),
        "wrapper_sha256": digest(wrapper.read_bytes()),
        "extension_path": str(extension),
        "source_files_sha256": {
            str(path.relative_to(ROOT)): digest(path.read_bytes())
            for path in sorted((ROOT / "src").glob("*.rs"))
        },
        "sampler_sha256": digest(Path(__file__).read_bytes()),
        "gdb_version": version,
        "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "case": case_id,
        "input_sha256": digest(sql.encode("utf-8")),
        "input_bytes": len(sql.encode("utf-8")),
        "samples_requested": samples,
        "interval_seconds": interval,
        "timeout_seconds": timeout,
        "preflight": "exact reference tokens and both native split routes",
        "scope": "direct binding, including Python binding and result allocation",
        "limitations": (
            "periodic SIGALRM stops, debugger overhead and inlining; "
            "not CPU-time shares"
        ),
        "command": sys.orig_argv,
        "cwd": str(Path.cwd()),
    }
    command = [
        "gdb", "-q", "--batch",
        "-ex", "set pagination off",
        "-ex", "set debuginfod enabled off",
        "-ex", "handle SIGALRM noprint nopass stop",
        "-ex", "run",
        "-ex", gdb_script(samples),
        "--args", sys.executable, "-m", "benchmarks.native_sample",
        "--inferior", case_id, "--interval", str(interval),
    ]
    metadata["gdb_command"] = command
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "provenance.json", metadata)
    log_path = output / "gdb-output.txt"
    error = None
    counts = None
    returncode = None
    try:
        with log_path.open("x", encoding="utf-8") as log:
            returncode = run_gdb(command, log, timeout)
        if returncode:
            raise RuntimeError(f"GDB exited with status {returncode}")
        counts = parse_counts(log_path.read_text(encoding="utf-8"), samples)
    except (OSError, subprocess.TimeoutExpired, ValueError, RuntimeError) as exc:
        error = str(exc)
    write_json(
        output / "result.json",
        {
            "counts": counts,
            "gdb_exit": returncode,
            "error": error,
            "gdb_output_sha256": (
                digest(log_path.read_bytes()) if log_path.exists() else None
            ),
        },
    )
    if error:
        raise RuntimeError(f"sampling failed: {error}; see {output}")
    print(json.dumps({"output": str(output), "counts": counts}, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", help="short_<name> or frozen case ID")
    parser.add_argument("--samples", type=int, default=300)
    parser.add_argument("--interval", type=float, default=0.005)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--inferior", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.samples < 1 or not math.isfinite(args.interval) or args.interval <= 0:
        parser.error("samples and finite interval must be positive")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("timeout must be finite and positive")
    if Path.cwd().resolve() != ROOT:
        parser.error("run from the checkout root")
    if args.inferior:
        sql = preflight(args.inferior)
        native_split = fast_sqlparse._native.split_if_supported
        signal.setitimer(signal.ITIMER_REAL, args.interval, args.interval)
        while True:
            native_split(sql, False)
    if not args.case or not args.output_dir:
        parser.error("--case and --output-dir are required")
    if not sys.platform.startswith("linux"):
        parser.error("GDB signal sampling requires Linux")
    try:
        capture(args.case, args.samples, args.interval, args.timeout, args.output_dir)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"native_sample: {exc}\n")


if __name__ == "__main__":
    main()
