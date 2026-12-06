"""Run and report the bounded every-PR differential corpus."""

from __future__ import annotations

import json

import sqlparse

import fast_sqlparse
from benchmarks.verification import (
    generated_cases,
    input_for_case,
    minimize_failure,
    retain_crash,
    retain_failure,
    verification_cases,
)


def run() -> dict[str, object]:
    cases = verification_cases()
    seen: set[tuple[str, str]] = set()
    exact_tokens = token_mismatches = token_excluded = 0
    native_splits = fallback_splits = split_checks = 0
    generated_ids = {case.id for case in generated_cases()}
    generated_calls = 0
    fallback_passes = 0
    for case in cases:
        case_key = (case.sql, case.input_mode)
        if case_key not in seen:
            seen.add(case_key)
            case_input = input_for_case(case)
            try:
                tokens, backend = fast_sqlparse._split_with_backend(case_input)
            except Exception as error:
                minimized = retain_crash(
                    case,
                    lambda sql, current_case=case: fast_sqlparse._split_with_backend(
                        input_for_case(current_case, sql)
                    ),
                    repr(error),
                )
                raise AssertionError(
                    f"split crash: {case.id}; minimized SQL: {minimized!r}"
                ) from error
            if tokens != sqlparse.split(input_for_case(case)):
                minimized = minimize_failure(
                    case.sql,
                    lambda sql, current_case=case: (
                        fast_sqlparse.split(input_for_case(current_case, sql))
                        != sqlparse.split(input_for_case(current_case, sql))
                    ),
                )
                retain_failure(case, "split-mismatch", minimized, "default strip mode")
                raise AssertionError(
                    f"split mismatch: {case.id}; minimized SQL: {minimized!r}"
                )
            if backend != case.expected_backend:
                minimized = minimize_failure(
                    case.sql,
                    lambda sql, current_case=case: (
                        fast_sqlparse._split_with_backend(
                            input_for_case(current_case, sql)
                        )[1]
                        != current_case.expected_backend
                    ),
                )
                retain_failure(
                    case, "unexpected-route", minimized, f"backend={backend}"
                )
                raise AssertionError(
                    f"expected {case.expected_backend} route for {case.id}; "
                    f"got {backend}; "
                    f"minimized SQL: {minimized!r}"
                )
            if backend == "native":
                try:
                    token_result = fast_sqlparse._tokenize_native(case.sql)
                except Exception as error:
                    minimized = retain_crash(
                        case, fast_sqlparse._tokenize_native, repr(error)
                    )
                    raise AssertionError(
                        f"tokenizer crash: {case.id}; minimized SQL: {minimized!r}"
                    ) from error
                if [(tuple(t), v) for t, v in token_result] == [
                    (tuple(t), v) for t, v in sqlparse.lexer.tokenize(case.sql)
                ]:
                    exact_tokens += 1
                else:
                    token_mismatches += 1
                    minimized = minimize_failure(
                        case.sql,
                        lambda sql: (
                            [
                                (tuple(t), v)
                                for t, v in fast_sqlparse._tokenize_native(sql)
                            ]
                            != [(tuple(t), v) for t, v in sqlparse.lexer.tokenize(sql)]
                        ),
                    )
                    retain_failure(
                        case, "token-mismatch", minimized, "canonical token pairs"
                    )
                    raise AssertionError(
                        f"token mismatch: {case.id}; minimized SQL: {minimized!r}"
                    )
            else:
                token_excluded += 1
                fallback_passes += 1
        for strip in (False, True):
            expected = sqlparse.split(input_for_case(case), strip_semicolon=strip)
            try:
                actual, backend = fast_sqlparse._split_with_backend(
                    input_for_case(case), strip_semicolon=strip
                )
            except Exception as error:
                minimized = retain_crash(
                    case,
                    lambda sql, strip_mode=strip, current_case=case: (
                        fast_sqlparse._split_with_backend(
                            input_for_case(current_case, sql),
                            strip_semicolon=strip_mode,
                        )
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
                    lambda sql, strip_mode=strip, current_case=case: (
                        fast_sqlparse.split(
                            input_for_case(current_case, sql),
                            strip_semicolon=strip_mode,
                        )
                        != sqlparse.split(
                            input_for_case(current_case, sql),
                            strip_semicolon=strip_mode,
                        )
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
            if backend == case.expected_backend == "native":
                native_splits += 1
            elif backend == case.expected_backend == "owned":
                fallback_splits += 1
            else:
                minimized = minimize_failure(
                    case.sql,
                    lambda sql, current_case=case, strip_mode=strip: (
                        (
                            fast_sqlparse._split_with_backend(
                                input_for_case(current_case, sql),
                                strip_semicolon=strip_mode,
                            )[1]
                        )
                        != current_case.expected_backend
                    ),
                )
                retain_failure(
                    case, "unexpected-route", minimized, f"strip_semicolon={strip}"
                )
                raise AssertionError(
                    f"expected {case.expected_backend} route: {case.id}, "
                    f"strip={strip}; "
                    f"got {backend}; minimized SQL: {minimized!r}"
                )
            generated_calls += case.id in generated_ids
    if token_mismatches:
        raise AssertionError(f"{token_mismatches} native canonical-token mismatches")
    return {
        "reference": f"sqlparse {sqlparse.__version__}",
        "case_ids": len(cases),
        "unique_inputs": len(seen),
        "split_checks": split_checks,
        "native_split_passes": native_splits,
        "fallback_split_passes": fallback_splits,
        "fallback_compatibility_passes": fallback_passes,
        "fallback_compatibility_exclusions": 0,
        "exact_token_passes": exact_tokens,
        "native_token_mismatches": token_mismatches,
        "fallback_token_exclusions": token_excluded,
        "generated_case_ids": len(generated_ids),
        "generated_split_checks": generated_calls,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
