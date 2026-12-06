"""Profile Python dispatch versus the native binding on frozen and short inputs."""

from __future__ import annotations

import argparse
from pathlib import Path

import pyperf
import sqlparse

import fast_sqlparse
from benchmarks.acceptance import provenance
from benchmarks.corpus import OPTIONS, digest, load_case, load_manifest
from fast_sqlparse import lexer

SHORT_INPUTS = {
    "simple": "SELECT 1;",
    "join": "SELECT a.id FROM a JOIN b ON a.id = b.id;",
    "subquery": "SELECT id FROM t WHERE id IN (SELECT id FROM u);",
    "comments": "SELECT 1 /* note; */; -- attached\n",
    "unicode": "SELECT café, '値;';",
    "procedural": "BEGIN SELECT 'a;b'; END;",
}

_PRISTINE = lexer.Lexer()
_PRISTINE.default_initialization()
_PRISTINE_REGEX, _PRISTINE_KEYWORDS = fast_sqlparse._snapshot_lexer(_PRISTINE)
_SORTED_KEYWORDS = tuple(
    tuple(sorted(dictionary.items(), key=lambda item: item[0]))
    for dictionary in _PRISTINE_KEYWORDS
)


def sorted_configuration_snapshot() -> bool:
    """Reproduce the pre-optimization per-call sorted snapshot for comparison."""
    current = lexer.Lexer.get_default_instance()
    regex, dictionaries = fast_sqlparse._snapshot_lexer(current)
    sorted_dictionaries = tuple(
        tuple(sorted(dictionary.items(), key=lambda item: item[0]))
        for dictionary in dictionaries
    )
    return (regex, sorted_dictionaries) == (_PRISTINE_REGEX, _SORTED_KEYWORDS)


def sorted_split_baseline(sql: str) -> list[str]:
    """Public-call comparator using the original sorted configuration check."""
    if fast_sqlparse._has_surrogate(sql) or not sorted_configuration_snapshot():
        return fast_sqlparse._split_owned(sql, None, False)
    result = fast_sqlparse._native.split_if_supported(sql, False)
    if result is None:
        return fast_sqlparse._split_owned(sql, None, False)
    return result


def surrogate_scan_baseline(sql: str) -> list[str]:
    """Reproduce the pre-issue-20 public wrapper, including its routing seam."""
    return _surrogate_scan_with_backend(sql, None, False)[0]


def _surrogate_scan_with_backend(
    sql: str, encoding: str | None, strip_semicolon: bool
) -> tuple[list[str], str]:
    # Same control flow as 9554b6b's public split -> _split_with_backend;
    # reuse the current warmed owned-lexer gate and native binding.
    if (
        fast_sqlparse._native is None
        or not isinstance(sql, str)
        or fast_sqlparse._has_surrogate(sql)
        or type(strip_semicolon) is not bool
        or not fast_sqlparse._default_configuration()
    ):
        return fast_sqlparse._split_owned(
            sql, encoding, strip_semicolon
        ), "owned"
    result = fast_sqlparse._native.split_if_supported(sql, bool(strip_semicolon))
    if result is None:
        return fast_sqlparse._split_owned(
            sql, encoding, strip_semicolon
        ), "owned"
    return result, "native"


def main() -> None:
    runner = pyperf.Runner(
        program_args=("-m", "benchmarks.dispatch_profile"),
        add_cmdline_args=worker_arguments,
    )
    runner.argparser.add_argument(
        "--case",
        action="append",
        help="profile only this frozen case ID or short-input name (repeatable)",
    )
    args = runner.parse_args()
    # pyperf filters worker environments; workers collect their own provenance.
    args.inherit_environ = list(args.inherit_environ or []) + [
        "FAST_SQLPARSE_BUILD_PROFILE",
        # setup-python's interpreter may need this to locate libpython when
        # pyperf starts a worker with its filtered environment.
        "LD_LIBRARY_PATH",
    ]
    if args.track_memory or args.tracemalloc:
        runner.argparser.error("dispatch profile requires elapsed-time measurements")
    if fast_sqlparse._native is None:
        raise RuntimeError("native extension is required")

    runner.metadata.update(
        {
            **provenance(),
            "sqlparse": sqlparse.__version__,
            "wrapper_sha256": digest(Path(fast_sqlparse.__file__).read_bytes()),
            "profile_harness_sha256": digest(Path(__file__).read_bytes()),
            "wrapper_path": str(Path(fast_sqlparse.__file__).resolve()),
            "extension_path": str(Path(fast_sqlparse._native.__file__).resolve()),
            "profile_scope": (
                "Python split wrapper and per-call lexer configuration gate "
                "versus direct PyO3 split binding; direct binding includes Rust "
                "scanning, splitting, and "
                "Python result allocation."
            ),
        }
    )

    operations: list[tuple[str, str]] = []
    for case in load_manifest()["cases"]:
        sql, expected = load_case(case)
        # The parent always checks the full collection. Filtered workers only
        # repeat checks for their selected inputs, outside the timed operation.
        if not args.worker or not args.case or case["id"] in args.case:
            actual, backend = fast_sqlparse._split_with_backend(sql, **OPTIONS)
            if actual != expected or backend != "native":
                raise RuntimeError(
                    f"frozen case failed preflight: {case['id']} ({backend})"
                )
            if sorted_split_baseline(sql) != expected:
                raise RuntimeError(f"sorted baseline failed preflight: {case['id']}")
            if surrogate_scan_baseline(sql) != expected:
                raise RuntimeError(
                    f"surrogate-scan baseline failed preflight: {case['id']}"
                )
        operations.append((case["id"], sql))

    for name, sql in SHORT_INPUTS.items():
        expected = sqlparse.split(sql, **OPTIONS)
        actual, backend = fast_sqlparse._split_with_backend(sql, **OPTIONS)
        if actual != expected or backend != "native":
            raise RuntimeError(f"short case failed preflight: {name} ({backend})")
        if sorted_split_baseline(sql) != expected:
            raise RuntimeError(f"sorted baseline failed preflight: short_{name}")
        if surrogate_scan_baseline(sql) != expected:
            raise RuntimeError(
                f"surrogate-scan baseline failed preflight: short_{name}"
            )
        operations.append((f"short_{name}", sql))

    if args.case:
        available = {name for name, _ in operations}
        unknown = set(args.case) - available
        if unknown:
            runner.argparser.error(
                f"unknown profile case(s): {', '.join(sorted(unknown))}"
            )
        selected = set(args.case)
        operations = [(name, sql) for name, sql in operations if name in selected]

    runner.bench_func(
        "python_dispatch_configuration_snapshot", fast_sqlparse._default_configuration
    )
    runner.bench_func(
        "python_dispatch_configuration_sorted_baseline", sorted_configuration_snapshot
    )
    simple_case = next(
        case for case in load_manifest()["cases"] if case["id"] == "simple_1000"
    )
    simple_input, _ = load_case(simple_case)
    runner.bench_func(
        "python_dispatch_surrogate_scan_simple_1000",
        fast_sqlparse._has_surrogate,
        simple_input,
    )

    native_split = fast_sqlparse._native.split_if_supported
    for name, sql in operations:
        runner.bench_func(f"public_{name}", fast_sqlparse.split, sql)
        runner.bench_func(f"sorted_baseline_{name}", sorted_split_baseline, sql)
        runner.bench_func(
            f"surrogate_scan_baseline_{name}", surrogate_scan_baseline, sql
        )
        runner.bench_func(f"native_binding_{name}", native_split, sql, False)


def worker_arguments(command: list[str], args: argparse.Namespace) -> None:
    """Keep worker task indices aligned with the parent's selected cases."""
    for case in args.case or []:
        command.extend(("--case", case))


if __name__ == "__main__":
    main()
