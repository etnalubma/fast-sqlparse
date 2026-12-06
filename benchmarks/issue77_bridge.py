"""Isolated research bridge; never installed in the public parser."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

import fast_sqlparse as fast
from benchmarks.issue77_profile import CASES, ROOT, sha, tree
from fast_sqlparse import lexer, tokens

ORIGINAL = lexer.tokenize
COUNTS = {"native": 0, "owned": 0}


def experimental_tokens(text, encoding=None):
    """Materialize native pairs on ordinary defaults; otherwise use owned lexer."""
    if isinstance(text, str):
        try:
            pairs = fast._tokenize_native(text)
        except (RuntimeError, UnicodeEncodeError):
            pass
        else:
            COUNTS["native"] += 1
            return iter(pairs)
    COUNTS["owned"] += 1
    return ORIGINAL(text, encoding)


@contextlib.contextmanager
def route(name):
    lexer.tokenize = experimental_tokens if name == "candidate" else ORIGINAL
    try:
        yield
    finally:
        lexer.tokenize = ORIGINAL


def observation(text, encoding=None):
    try:
        result = fast.parse(text, encoding)
        shapes = [tree(s) for s in result]
        links = []
        for statement in result:
            leaves = list(statement.flatten())
            for group in [
                statement,
                *[t for t in descendants(statement) if t.is_group],
            ]:
                links.extend(child.parent is group for child in group.tokens)
            if leaves:
                first = leaves[0]
                before = first.value
                first.value += "_probe"
                assert list(statement.flatten())[0] is first
                mutation = str(statement)
                first.value = before
                links.append(bool(mutation))
        return {"trees": shapes, "links": links}
    except Exception as exc:
        return {"error": [type(exc).__qualname__, str(exc)]}


def descendants(token):
    for child in token.tokens:
        yield child
        if child.is_group:
            yield from descendants(child)


def check():
    witnesses = [(name, lambda text=text: (text, None)) for name, text in CASES.items()]
    witnesses += [
        ("bytes", lambda: (b"SELECT \xff;", None)),
        ("bad-encoding", lambda: (b"SELECT \xff;", "utf-8")),
        ("stream", lambda: (io.StringIO("SELECT 1;"), None)),
        ("surrogate", lambda: ("SELECT '\ud800';", None)),
        ("invalid-input", lambda: (42, None)),
    ]
    checks = {}
    for name, make in witnesses:
        with route("baseline"):
            left = observation(*make())
        before = COUNTS.copy()
        with route("candidate"):
            right = observation(*make())
        if left != right or not all(left.get("links", [])):
            raise SystemExit(f"candidate mismatch or broken parent link: {name}")
        checks[name] = {
            "equal": left == right,
            "route": "native" if COUNTS["native"] > before["native"] else "owned",
        }
    instance = lexer.Lexer.get_default_instance()
    instance.add_keywords({"BRIDGEWITNESS": tokens.Keyword})
    try:
        with route("baseline"):
            left = observation("SELECT bridgewitness;")
        before = COUNTS.copy()
        with route("candidate"):
            right = observation("SELECT bridgewitness;")
        if left != right or COUNTS["owned"] != before["owned"] + 1:
            raise SystemExit("customized lexer mismatch or wrong route")
        checks["custom-lexer"] = {"equal": True, "route": "owned"}
    finally:
        instance.default_initialization()
    return checks


def rss():
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1])
    raise RuntimeError("VmHWM unavailable")


def worker(case, mode):
    text = CASES[case]
    with route(mode):
        fast.parse(text)
        before = rss()
        samples = []
        for _ in range(7):
            start = time.perf_counter_ns()
            result = fast.parse(text)
            samples.append(time.perf_counter_ns() - start)
        peak = rss()
        digest = hashlib.sha256(
            json.dumps([tree(item) for item in result], ensure_ascii=True).encode()
        ).hexdigest()
    return {
        "samples_ns": samples,
        "median_ns": statistics.median(samples),
        "baseline_rss_kib": before,
        "peak_rss_kib": peak,
        "tree_sha256": digest,
        "route_counts": COUNTS.copy(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--worker", nargs=2, metavar=("CASE", "MODE"))
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(worker(*args.worker)))
        return
    if args.output is None or args.output.exists():
        raise SystemExit("specify a fresh --output path")
    checks = check()
    report = {
        "command": sys.argv,
        "python": sys.version,
        "platform": platform.platform(),
        "revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "extension": str(Path(fast._native.__file__).resolve()),
        "extension_sha256": sha(Path(fast._native.__file__)),
        "package": str(Path(fast.__file__).resolve().parent),
        "source_sha256": {
            str(path.relative_to(ROOT)): sha(path)
            for path in sorted(Path(fast.__file__).resolve().parent.rglob("*.py"))
        },
        "cpu": next(
            (
                line
                for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")
            ),
            "unavailable",
        ),
        "rustc": subprocess.check_output(["rustc", "--version"], text=True).strip(),
        "maturin": subprocess.check_output(
            [str(Path(sys.executable).parent / "maturin"), "--version"], text=True
        ).strip(),
        "build_profile": os.environ.get("FAST_SQLPARSE_BUILD_PROFILE", "unknown"),
        "harness_sha256": sha(Path(__file__)),
        "profile_harness_sha256": sha(ROOT / "benchmarks/issue77_profile.py"),
        "preflight": checks,
        "sampling": (
            "5 fresh processes per route/case; 7 warm calls each; "
            "alternating order; baseline repeated as control"
        ),
        "cases": {},
    }
    for case in CASES:
        records = []
        for cycle in range(5):
            modes = (
                ("baseline", "candidate", "control")
                if cycle % 2 == 0
                else ("control", "candidate", "baseline")
            )
            for mode in modes:
                actual_mode = "baseline" if mode == "control" else mode
                cmd = [
                    sys.executable,
                    "-m",
                    "benchmarks.issue77_bridge",
                    "--worker",
                    case,
                    actual_mode,
                ]
                output = subprocess.check_output(
                    cmd, cwd=ROOT, text=True, timeout=120, env=os.environ.copy()
                )
                record = json.loads(output)
                record.update({"mode": mode, "cycle": cycle})
                if actual_mode == "candidate" and record["route_counts"]["native"] != 8:
                    raise SystemExit(f"candidate did not use native tokens: {case}")
                records.append(record)
        if len({item["tree_sha256"] for item in records}) != 1:
            raise SystemExit(f"tree digest mismatch: {case}")
        medians = {
            mode: statistics.median(
                item["median_ns"] for item in records if item["mode"] == mode
            )
            for mode in ("baseline", "candidate", "control")
        }
        peaks = {
            mode: statistics.median(
                item["peak_rss_kib"] for item in records if item["mode"] == mode
            )
            for mode in ("baseline", "candidate", "control")
        }
        report["cases"][case] = {
            "records": records,
            "median_ns": medians,
            "median_peak_rss_kib": peaks,
        }
        print(
            f"{case}: time ratio {medians['candidate'] / medians['baseline']:.3f}; "
            f"control {medians['control'] / medians['baseline']:.3f}; "
            f"RSS ratio {peaks['candidate'] / peaks['baseline']:.3f}"
        )
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2)
        output.write("\n")
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
