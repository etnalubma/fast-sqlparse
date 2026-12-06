"""Issue 51: experimental native-token-stream to Python-tree comparison.

This is a research harness, not a successor API. It deliberately uses sqlparse's
objects, statement splitter, and grouping on both sides.
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import io
import json
import os
import platform
import statistics
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path

import sqlparse
from sqlparse import keywords as reference_keywords, lexer, tokens as T
from sqlparse.engine import grouping
from sqlparse.engine.statement_splitter import StatementSplitter
from sqlparse.exceptions import SQLParseError
from sqlparse.sql import Token

import fast_sqlparse
from fast_sqlparse import keywords as owned_keywords

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "short": "select a, b from t where a = 1;",
    "large": "SELECT " + ", ".join(f"c{i}" for i in range(300)) + " FROM tab;",
    "large_multi": "SELECT a, b FROM tab WHERE a = 123;\n" * 120,
    "unicode": "SELECT café, '🐙;漢字', e\u0301 FROM 表; -- fin\nSELECT 'á';",
    "multi": "SELECT 1; -- attached\n SELECT (2; 3);\nGO\nSELECT 4;  ",
    "malformed": "SELECT 'unterminated; /* no end\n SELECT (1;",
    "difficult": "CREATE FUNCTION f() RETURNS int AS $$BEGIN RETURN 1; END$$;\n"
    "BEGIN TRANSACTION; SELECT 'x;''y'; COMMIT;",
}
MEMORY_SQL = "SELECT a, b FROM tab WHERE a = 123;\n" * 5000


def reference_configuration():
    current = lexer.Lexer.get_default_instance()
    regex = tuple(
        (matcher.__self__.pattern, matcher.__self__.flags, action)
        for matcher, action in current._SQL_REGEX
    )
    return regex, [dictionary.copy() for dictionary in current._keywords]


# The reference singleton and its module dictionaries may already be customized
# when this research module is imported. The owned pristine snapshot is captured
# before callers can access the owned lexer, independently of upstream state.
_REFERENCE_DEFAULT = (
    tuple(
        (
            pattern,
            flags,
            reference_keywords.PROCESS_AS_KEYWORD
            if action is owned_keywords.PROCESS_AS_KEYWORD
            else action,
        )
        for pattern, flags, action in fast_sqlparse._PRISTINE_REGEX
    ),
    fast_sqlparse._PRISTINE_KEYWORDS,
)


def reference_pairs(pairs):
    """Translate owned canonical paths into the reference objects used here."""
    for kind, value in pairs:
        reference_kind = T.Token
        for component in kind:
            reference_kind = getattr(reference_kind, component)
        yield reference_kind, value


def bridge(sql: str) -> tuple:
    """Use native lexical pairs, preserving them through Python segmentation."""
    try:
        if reference_configuration() != _REFERENCE_DEFAULT:
            raise RuntimeError("reference lexer configuration is not default")
        tokens = reference_pairs(fast_sqlparse._tokenize_native(sql))
        return tuple(grouping.group(s) for s in StatementSplitter().process(tokens))
    except RecursionError as err:
        raise SQLParseError("Maximum recursion depth exceeded") from err


def tree(token):
    children = [tree(child) for child in token.tokens] if token.is_group else None
    return [type(token).__name__, str(token.ttype), token.value, children]


def parent_links(parent):
    links = []
    for i, child in enumerate(parent.tokens):
        links.append(child.parent is parent and parent.token_index(child) == i)
        if child.is_group:
            links.extend(parent_links(child))
    return links


def observations(statements):
    """Capture navigation, relationships, identity and a mutation, per statement."""
    output = []
    for statement in statements:
        leaves = list(statement.flatten())
        links = parent_links(statement)
        first = leaves[0] if leaves else None
        nav = statement.token_next(-1)
        retained = first is not None and statement.get_token_at_offset(0) is first
        before = str(statement)
        extra = Token(T.Comment.Single, "--bridge-probe")
        statement.tokens.append(extra)
        mutation = [
            str(statement),
            extra.parent is None,
            first is list(statement.flatten())[0],
        ]
        statement.tokens.pop()
        if first is not None:
            original = first.value
            first.value = original + "_probe"
            value_mutation = [str(statement), statement.get_token_at_offset(0) is first]
            first.value = original
        else:
            value_mutation = None
        output.append(
            {
                "links_ok": all(links),
                "first_at_offset_identity": retained,
                "navigation": [
                    nav[0],
                    type(nav[1]).__name__ if nav[1] else None,
                    str(nav[1]) if nav[1] else None,
                ],
                "direct_append": mutation,
                "leaf_value_mutation": value_mutation,
                "restored": str(statement) == before,
            }
        )
    return output


def capture(fn):
    try:
        return {"value": fn()}
    except Exception as exc:
        return {
            "exception": {
                "type": f"{type(exc).__module__}.{type(exc).__qualname__}",
                "message": str(exc),
            }
        }


def first_difference(left, right, path=None):
    """Return a JSON-serializable path and values for the first difference."""
    path = [] if path is None else path
    if type(left) is not type(right):
        return {"path": path, "reference": left, "bridge": right}
    if isinstance(left, list):
        for index, (a, b) in enumerate(zip(left, right, strict=False)):
            difference = first_difference(a, b, [*path, index])
            if difference:
                return difference
        if len(left) != len(right):
            return {
                "path": [*path, "length"],
                "reference": len(left),
                "bridge": len(right),
            }
    elif isinstance(left, dict):
        if left.keys() != right.keys():
            return {
                "path": [*path, "keys"],
                "reference": sorted(left),
                "bridge": sorted(right),
            }
        for key in left:
            difference = first_difference(left[key], right[key], [*path, key])
            if difference:
                return difference
    elif left != right:
        return {"path": path, "reference": left, "bridge": right}
    return None


def parse_observation(parse, sql):
    statements = parse(sql)
    return {
        "statements": [str(s) for s in statements],
        "trees": [tree(s) for s in statements],
        "observations": observations(statements),
    }


def compare(sql):
    def reference_tokens():
        return [[str(kind), value] for kind, value in lexer.tokenize(sql)]

    def native_tokens():
        return [
            [str(kind), value] for kind, value in fast_sqlparse._tokenize_native(sql)
        ]

    tokens = {"reference": capture(reference_tokens), "bridge": capture(native_tokens)}
    parses = {
        "reference": capture(lambda: parse_observation(sqlparse.parse, sql)),
        "bridge": capture(lambda: parse_observation(bridge, sql)),
    }
    identity = {
        "reference": capture(lambda: retained_identity(lexer.tokenize(sql))),
        "bridge": capture(
            lambda: retained_identity(
                reference_pairs(fast_sqlparse._tokenize_native(sql))
            )
        ),
    }
    differences = {
        "tokens": first_difference(tokens["reference"], tokens["bridge"]),
        "parse": first_difference(parses["reference"], parses["bridge"]),
        "identity": first_difference(identity["reference"], identity["bridge"]),
    }
    split_reparse = capture(
        lambda: [str(s) for part in sqlparse.split(sql) for s in sqlparse.parse(part)]
    )
    matched = not any(differences.values())
    timable = (
        matched
        and "value" in parses["reference"]
        and "value" in tokens["reference"]
        and "value" in identity["reference"]
    )
    encoded = sql.encode("utf-8", errors="surrogatepass")
    return {
        "input": sql,
        "bytes_utf8_surrogatepass": len(encoded),
        "sha256": hashlib.sha256(encoded).hexdigest(),
        "tokens": tokens,
        "parses": parses,
        "differences": differences,
        "matched": matched,
        "timable": timable,
        "retained_leaf_identity": identity,
        "split_then_retokenize": split_reparse,
    }


def retained_identity(pairs):
    results = []
    for statement in StatementSplitter().process(pairs):
        before = list(statement.flatten())
        grouping.group(statement)
        after = list(statement.flatten())
        results.append(
            len(before) == len(after)
            and all(left is right for left, right in zip(before, after, strict=False))
        )
    return results


def input_checks():
    def outcome(fn, arg):
        try:
            return {"statements": [str(s) for s in fn(arg)]}
        except Exception as exc:
            return {"exception": type(exc).__name__, "message": str(exc)}

    inputs = {
        "surrogate": "SELECT '\ud800';",
        "bytes_utf8": b"SELECT 1;",
        "bytes_invalid": b"SELECT \xff;",
        "stream": io.StringIO("SELECT 1;"),
        "invalid": 42,
    }
    results = {}
    for name, value in inputs.items():
        ref = outcome(sqlparse.parse, value)
        if name == "stream":
            value = io.StringIO("SELECT 1;")
        results[name] = {"reference": ref, "bridge": outcome(bridge, value)}
    results["explicit_utf8_invalid_bytes"] = {
        "reference": outcome(
            lambda value: sqlparse.parse(value, encoding="utf-8"), b"SELECT \xff;"
        ),
        "bridge": outcome(
            lambda value: bridge(value, encoding="utf-8"), b"SELECT \xff;"
        ),
    }
    try:
        fast_sqlparse._native.tokenize("SELECT '\ud800';")
    except Exception as exc:
        results["surrogate"]["direct_native"] = {
            "exception": type(exc).__name__,
            "message": str(exc),
        }

    lex = lexer.Lexer.get_default_instance()
    lex.add_keywords({"BRIDGEWITNESS": T.Keyword})
    try:
        sql = "select bridgewitness;"
        results["custom_keyword"] = {
            "reference_tokens": repr(list(lexer.tokenize(sql))),
            "bridge": outcome(bridge, sql),
        }
    finally:
        lex.default_initialization()
    return results


def timed(fn, repeats):
    samples = []
    for _ in range(repeats):
        gc.collect()
        start = time.perf_counter_ns()
        value = fn()
        samples.append((time.perf_counter_ns() - start) / 1e6)
        del value
    return {"samples_ms": samples, "median_ms": statistics.median(samples)}


def worker(case, route, repeats):
    sql = CASES[case]
    parse = sqlparse.parse if route == "python" else bridge
    tokenize = (
        (lambda: list(lexer.tokenize(sql)))
        if route == "python"
        else (lambda: list(reference_pairs(fast_sqlparse._tokenize_native(sql))))
    )
    pairs = tokenize()

    def phase():
        return tuple(grouping.group(s) for s in StatementSplitter().process(pairs))

    parse(sql)  # Warm up and verify the requested callable runs before timing.
    result = {
        "route": route,
        "full": timed(lambda: parse(sql), repeats),
        "tokenize_materialize": timed(tokenize, repeats),
        "allocate_tokens_only": timed(
            lambda: [Token(t, value) for t, value in pairs], repeats
        ),
        "segment_allocate_group": timed(phase, repeats),
    }
    if route == "native":
        result["native_raw_pairs"] = timed(
            lambda: fast_sqlparse._native.tokenize(sql), repeats
        )
    gc.collect()
    tracemalloc.start()
    parsed = parse(sql)
    result["python_tracemalloc_peak_bytes"] = tracemalloc.get_traced_memory()[1]
    result["python_live_traced_blocks"] = sum(
        stat.count for stat in tracemalloc.take_snapshot().statistics("filename")
    )
    tracemalloc.stop()
    result["statement_count"] = len(parsed)
    return result


def digest_records(records):
    digest = hashlib.sha256()
    count = 0
    for record in records:
        data = json.dumps(record, ensure_ascii=True, separators=(",", ":")).encode()
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
        count += 1
    return {"count": count, "sha256": digest.hexdigest()}


def memory_worker(case, route):
    import resource

    sql = MEMORY_SQL if case == "memory_large" else CASES[case]
    parse = sqlparse.parse if route == "python" else bridge
    # Initialize both reference and native lexer gates before the RSS baseline.
    sqlparse.parse("SELECT 1;")
    bridge("SELECT 1;")
    gc.collect()
    baseline = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    parsed = parse(sql)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    to_bytes = 1 if sys.platform == "darwin" else 1024
    tokenize = lexer.tokenize if route == "python" else fast_sqlparse._tokenize_native
    return {
        "baseline_peak_rss_bytes": baseline * to_bytes,
        "process_peak_rss_bytes": peak * to_bytes,
        "statements_and_trees": digest_records(tree(statement) for statement in parsed),
        "tokens": digest_records([str(kind), value] for kind, value in tokenize(sql)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--memory-repeats", type=int, default=3)
    parser.add_argument("--worker", nargs=2, metavar=("CASE", "ROUTE"))
    parser.add_argument("--memory-worker", nargs=2, metavar=("CASE", "ROUTE"))
    args = parser.parse_args()
    if args.repeats < 1 or args.memory_repeats < 1:
        parser.error("repeats must be positive")
    if args.worker:
        print(json.dumps(worker(*args.worker, args.repeats)))
        return
    if args.memory_worker:
        print(json.dumps(memory_worker(*args.memory_worker)))
        return
    if not args.output or args.output.exists():
        parser.error("--output must name a new file")
    if (
        Path(fast_sqlparse.__file__).resolve()
        != ROOT / "python/fast_sqlparse/__init__.py"
    ):
        raise RuntimeError("wrong checkout")
    if fast_sqlparse._native is None or Path(
        fast_sqlparse._native.__file__
    ).resolve().parent != (ROOT / "python/fast_sqlparse"):
        raise RuntimeError("wrong or missing extension")
    # Launch before collecting detailed trees: Linux inherits the parent's peak RSS
    # across exec, so a large parent-side preflight would contaminate every child.
    memory = {
        "input_bytes": len(MEMORY_SQL.encode()),
        "input_sha256": hashlib.sha256(MEMORY_SQL.encode()).hexdigest(),
        "routes": {},
    }
    if os.name == "nt":
        memory["skipped"] = "resource unavailable"
    else:
        for route in ("python", "native"):
            command = [
                sys.executable,
                "-m",
                "benchmarks.parsing_bridge",
                "--memory-worker",
                "memory_large",
                route,
            ]
            memory["routes"][route] = [
                json.loads(subprocess.check_output(command, cwd=ROOT, text=True))
                for _ in range(args.memory_repeats)
            ]
        samples = memory["routes"]["python"] + memory["routes"]["native"]
        memory["verified"] = all(
            (sample["tokens"], sample["statements_and_trees"])
            == (samples[0]["tokens"], samples[0]["statements_and_trees"])
            for sample in samples
        )
    comparisons = {name: compare(sql) for name, sql in CASES.items()}
    results = {}
    for name in CASES:
        results[name] = {}
        comparison = comparisons[name]
        if not comparison["timable"]:
            results[name]["skipped"] = "mismatched or exceptional preflight"
            continue
        for route in ("python", "native"):
            cmd = [
                sys.executable,
                "-m",
                "benchmarks.parsing_bridge",
                "--worker",
                name,
                route,
                "--repeats",
                str(args.repeats),
            ]
            results[name][route] = json.loads(
                subprocess.check_output(cmd, cwd=ROOT, text=True)
            )
            if os.name == "nt":
                results[name][route]["isolated_memory"] = {
                    "skipped": "resource unavailable"
                }
            else:
                mem_cmd = [
                    sys.executable,
                    "-m",
                    "benchmarks.parsing_bridge",
                    "--memory-worker",
                    name,
                    route,
                ]
                results[name][route]["isolated_memory"] = json.loads(
                    subprocess.check_output(mem_cmd, cwd=ROOT, text=True)
                )
    report = {
        "provenance": {
            "python": sys.version,
            "platform": platform.platform(),
            "processor": platform.processor(),
            "sqlparse": sqlparse.__version__,
            "reference_path": sqlparse.__file__,
            "wrapper": fast_sqlparse.__file__,
            "extension": fast_sqlparse._native.__file__,
            "harness_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "wrapper_sha256": hashlib.sha256(
                Path(fast_sqlparse.__file__).read_bytes()
            ).hexdigest(),
            "uv_lock_sha256": hashlib.sha256(
                (ROOT / "uv.lock").read_bytes()
            ).hexdigest(),
            "cargo_lock_sha256": hashlib.sha256(
                (ROOT / "Cargo.lock").read_bytes()
            ).hexdigest(),
            "extension_sha256": hashlib.sha256(
                Path(fast_sqlparse._native.__file__).read_bytes()
            ).hexdigest(),
            "rust_source_sha256": {
                str(path.relative_to(ROOT)): hashlib.sha256(
                    path.read_bytes()
                ).hexdigest()
                for path in sorted((ROOT / "src").glob("*.rs"))
            },
            "build_profile_declared": os.getenv(
                "FAST_SQLPARSE_BUILD_PROFILE", "unknown"
            ),
            "git_head": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
            ).strip(),
            "repeats": args.repeats,
        },
        "comparisons": comparisons,
        "input_checks": input_checks(),
        "measurements": results,
        "large_memory": memory,
    }
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n")
    print(f"Wrote {args.output}; {len(CASES)} cases; python and native workers")
    if (
        any(not comparison["matched"] for comparison in comparisons.values())
        or memory.get("verified") is False
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
