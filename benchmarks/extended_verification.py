"""Reproducible larger differential and stable-configuration concurrency run."""

from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor

import sqlparse

import fast_sqlparse
from benchmarks.verification import (
    EXTENDED_CASES_PER_SEED,
    EXTENDED_SEEDS,
    Case,
    fallback_cases,
    generated_cases,
    input_for_case,
    minimize_failure,
    regression_cases,
    retain_crash,
    retain_failure,
)

CONCURRENCY_CASES = len(EXTENDED_SEEDS)
CONCURRENCY_REPETITIONS = 16
CONCURRENCY_WORKERS = 8


def replay_regression_case(case: Case) -> dict[str, int]:
    """Verify and account for every supported seam in one retained regression."""
    split_checks = {"native": 0, "owned": 0}
    token_checks = 0

    for strip in (False, True):
        expected = sqlparse.split(input_for_case(case), strip_semicolon=strip)
        try:
            actual, backend = fast_sqlparse._split_with_backend(
                input_for_case(case), strip_semicolon=strip
            )
        except Exception as error:
            minimized = retain_crash(
                case,
                lambda sql, strip_mode=strip, regression=case: (
                    fast_sqlparse._split_with_backend(
                        input_for_case(regression, sql), strip_semicolon=strip_mode
                    )
                ),
                repr(error),
            )
            raise AssertionError(
                f"regression split crash: {case.id}, strip={strip}; "
                f"minimized SQL: {minimized!r}"
            ) from error

        if actual != expected or backend != case.expected_backend:

            def reproduces(sql: str, strip_mode: bool = strip) -> bool:
                candidate = input_for_case(case, sql)
                try:
                    candidate_actual, candidate_backend = (
                        fast_sqlparse._split_with_backend(
                            candidate, strip_semicolon=strip_mode
                        )
                    )
                    candidate_expected = sqlparse.split(
                        input_for_case(case, sql), strip_semicolon=strip_mode
                    )
                except Exception:
                    return False
                return (
                    candidate_actual != candidate_expected
                    or candidate_backend != case.expected_backend
                )

            minimized = minimize_failure(case.sql, reproduces)
            kind = "split-mismatch" if actual != expected else "unexpected-route"
            retain_failure(
                case,
                kind,
                minimized,
                f"strip_semicolon={strip}; expected backend={case.expected_backend}; "
                f"got {backend}",
            )
            raise AssertionError(
                f"regression replay failed: {case.id}, strip={strip}; "
                f"expected {case.expected_backend}, got {backend}; "
                f"minimized SQL: {minimized!r}"
            )

        split_checks[backend] += 1

    if case.expected_backend == "native":
        try:
            actual_tokens = fast_sqlparse._tokenize_native(case.sql)
        except Exception as error:
            minimized = retain_crash(case, fast_sqlparse._tokenize_native, repr(error))
            raise AssertionError(
                f"regression tokenizer crash: {case.id}; minimized SQL: {minimized!r}"
            ) from error
        actual_tokens = [(tuple(t), v) for t, v in actual_tokens]
        expected_tokens = [(tuple(t), v) for t, v in sqlparse.lexer.tokenize(case.sql)]
        if actual_tokens != expected_tokens:

            def token_mismatch_reproduces(sql: str) -> bool:
                try:
                    return [
                        (tuple(t), v) for t, v in fast_sqlparse._tokenize_native(sql)
                    ] != [(tuple(t), v) for t, v in sqlparse.lexer.tokenize(sql)]
                except Exception:
                    return False

            minimized = minimize_failure(case.sql, token_mismatch_reproduces)
            retain_failure(case, "token-mismatch", minimized, "canonical token pairs")
            raise AssertionError(
                f"regression token mismatch: {case.id}; minimized SQL: {minimized!r}"
            )
        token_checks = 1

    return {
        "native_split_checks": split_checks["native"],
        "owned_split_checks": split_checks["owned"],
        "exact_token_checks": token_checks,
    }


def run() -> dict[str, object]:
    cases = generated_cases(EXTENDED_SEEDS, EXTENDED_CASES_PER_SEED)
    split_checks = token_checks = fallback_splits = native_splits = 0
    token_failures: list[str] = []
    started = time.perf_counter()
    for case in cases:
        try:
            token_actual = fast_sqlparse._tokenize_native(case.sql)
        except Exception as error:
            minimized = retain_crash(case, fast_sqlparse._tokenize_native, repr(error))
            raise AssertionError(
                f"tokenizer crash: {case.id}; minimized SQL: {minimized!r}"
            ) from error
        token_actual = [(tuple(t), v) for t, v in token_actual]
        token_expected = [(tuple(t), v) for t, v in sqlparse.lexer.tokenize(case.sql)]
        token_checks += 1
        if token_actual != token_expected:
            token_failures.append(case.id)
            minimized = minimize_failure(
                case.sql,
                lambda sql: (
                    [(tuple(t), v) for t, v in fast_sqlparse._tokenize_native(sql)]
                    != [(tuple(t), v) for t, v in sqlparse.lexer.tokenize(sql)]
                ),
            )
            retain_failure(case, "token-mismatch", minimized, "canonical token pairs")
            raise AssertionError(
                f"token mismatch: {case.id}; minimized SQL: {minimized!r}"
            )
        for strip in (False, True):
            expected = sqlparse.split(case.sql, strip_semicolon=strip)
            try:
                actual, backend = fast_sqlparse._split_with_backend(
                    case.sql, strip_semicolon=strip
                )
            except Exception as error:
                minimized = retain_crash(
                    case,
                    lambda sql, strip_mode=strip: fast_sqlparse._split_with_backend(
                        sql, strip_semicolon=strip_mode
                    ),
                    repr(error),
                )
                raise AssertionError(
                    f"split crash: {case.id}, strip={strip}; "
                    f"minimized SQL: {minimized!r}"
                ) from error
            if actual != expected:
                minimized = minimize_failure(
                    case.sql,
                    lambda sql, strip_mode=strip: (
                        fast_sqlparse.split(sql, strip_semicolon=strip_mode)
                        != sqlparse.split(sql, strip_semicolon=strip_mode)
                    ),
                )
                retain_failure(
                    case, "split-mismatch", minimized, f"strip_semicolon={strip}"
                )
                raise AssertionError(
                    f"split mismatch: {case.id}, strip={strip}; "
                    f"minimized SQL: {minimized!r}"
                )
            split_checks += 1
            if backend == "native":
                native_splits += 1
            else:
                fallback_splits += 1
                minimized = minimize_failure(
                    case.sql,
                    lambda sql, strip_mode=strip: (
                        fast_sqlparse._split_with_backend(
                            sql, strip_semicolon=strip_mode
                        )[1]
                        != "native"
                    ),
                )
                retain_failure(
                    case, "unexpected-route", minimized, f"strip_semicolon={strip}"
                )
                raise AssertionError(
                    f"expected native route: {case.id}, strip={strip}; got {backend}; "
                    f"minimized SQL: {minimized!r}"
                )

    regression_native_splits = regression_reference_splits = regression_tokens = 0
    regression_fallback_token_exclusions = 0
    for case in regression_cases():
        counts = replay_regression_case(case)
        regression_native_splits += counts["native_split_checks"]
        regression_reference_splits += counts["owned_split_checks"]
        regression_tokens += counts["exact_token_checks"]
        if case.expected_backend == "owned":
            regression_fallback_token_exclusions += 1

    concurrent = [
        Case(
            f"concurrency/{index}", generated_cases((seed,), 1)[0].sql, "stable config"
        )
        for index, seed in enumerate(EXTENDED_SEEDS[:CONCURRENCY_CASES])
    ]
    calls = [
        (case, strip)
        for _ in range(CONCURRENCY_REPETITIONS)
        for case in concurrent
        for strip in (False, True)
    ]

    def compare(call: tuple[Case, bool]) -> str:
        case, strip = call
        sql = case.sql
        expected = sqlparse.split(sql, strip_semicolon=strip)
        try:
            actual, backend = fast_sqlparse._split_with_backend(
                sql, strip_semicolon=strip
            )
        except Exception as error:
            minimized = retain_crash(
                case,
                lambda candidate: fast_sqlparse._split_with_backend(
                    candidate, strip_semicolon=strip
                ),
                repr(error),
            )
            raise AssertionError(
                f"concurrent split crash: {case.id}; minimized SQL: {minimized!r}"
            ) from error
        if actual != expected:
            minimized = minimize_failure(
                sql,
                lambda candidate, strip_mode=strip: (
                    fast_sqlparse.split(candidate, strip_semicolon=strip_mode)
                    != sqlparse.split(candidate, strip_semicolon=strip_mode)
                ),
            )
            retain_failure(
                case, "concurrent-split-mismatch", minimized, f"strip_semicolon={strip}"
            )
            raise AssertionError(
                f"concurrent split mismatch: {case.id}, strip={strip}; "
                f"minimized SQL: {minimized!r}"
            )
        if backend != "native":
            minimized = minimize_failure(
                sql,
                lambda candidate: (
                    fast_sqlparse._split_with_backend(candidate, strip_semicolon=strip)[
                        1
                    ]
                    != "native"
                ),
            )
            retain_failure(
                case,
                "concurrent-unexpected-route",
                minimized,
                f"strip_semicolon={strip}",
            )
            raise AssertionError(
                f"expected native concurrent route: {case.id}; got {backend}; "
                f"minimized SQL: {minimized!r}"
            )
        return backend

    with ThreadPoolExecutor(max_workers=CONCURRENCY_WORKERS) as pool:
        concurrent_routes = list(pool.map(compare, calls))
    fallback_passes = 0
    for case in fallback_cases():
        fallback_passes += replay_regression_case(case)["owned_split_checks"]
    if token_failures:
        raise AssertionError(
            f"{len(token_failures)}/{token_checks} generated native token mismatches; "
            f"first cases: {token_failures[:10]}"
        )
    return {
        "reference": f"sqlparse {sqlparse.__version__}",
        "seeds": EXTENDED_SEEDS,
        "cases_per_seed": EXTENDED_CASES_PER_SEED,
        "generated_cases": len(cases),
        "strip_modes": 2,
        "split_checks": split_checks,
        "native_split_routes": native_splits,
        "fallback_split_routes": fallback_splits,
        "exact_token_checks": token_checks,
        "token_mismatches": len(token_failures),
        "concurrency_workers": CONCURRENCY_WORKERS,
        "concurrency_repetitions": CONCURRENCY_REPETITIONS,
        "concurrency_cases": len(concurrent),
        "concurrency_split_checks": len(concurrent_routes),
        "concurrency_native_routes": concurrent_routes.count("native"),
        "concurrency_fallback_routes": concurrent_routes.count("owned"),
        "fallback_compatibility_passes": fallback_passes,
        "fallback_compatibility_checks": fallback_passes,
        "fallback_compatibility_exclusions": 0,
        "regression_cases": len(regression_cases()),
        "regression_native_split_checks": regression_native_splits,
        "regression_native_split_passes": regression_native_splits,
        "regression_owned_split_checks": regression_reference_splits,
        "regression_owned_split_passes": regression_reference_splits,
        "regression_exact_token_checks": regression_tokens,
        "regression_fallback_token_exclusions": regression_fallback_token_exclusions,
        "elapsed_seconds": round(time.perf_counter() - started, 3),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print(json.dumps(run(), indent=2, sort_keys=True))
