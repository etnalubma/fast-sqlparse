from __future__ import annotations

import gzip
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import sqlparse

import fast_sqlparse
from benchmarks.acceptance import aggregate_ratios, inspect_case, strict_failures
from benchmarks.acceptance_timing import timing_report
from benchmarks.corpus import DATA, FAMILIES, load_case, load_manifest, make_batch
from benchmarks.split import make_batch as historical_batch
from benchmarks.upstream import check as check_upstream
from benchmarks.verification import generated_cases, input_for_case, verification_cases
from tests._native_assertions import assert_native_split_matches


def test_procedural_reference_preserves_following_statement() -> None:
    assert len(FAMILIES) == 6
    statements = sqlparse.split(make_batch("procedural", 1))
    assert len(statements) == 2
    assert statements[0].startswith("CREATE PROCEDURE p_0")
    assert "END LOOP;" in statements[0]
    assert "END IF;" in statements[0]
    assert "END CASE;" in statements[0]
    assert statements[1] == "SELECT 0 AS after_routine;"


def test_fallback_cannot_pass_native_acceptance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(fast_sqlparse, "_native", None)
    report = inspect_case("missing-extension", "SELECT 1;", False, ["SELECT 1;"])
    assert report["split_equal"] is True
    assert report["backend"] == "owned"
    assert report["tokens_equal"] is None
    assert strict_failures([report])


def test_aggregate_requires_exactly_twelve_valid_ratios() -> None:
    from benchmarks.corpus import batch_ids

    ratios = dict.fromkeys(batch_ids(), 4.0)
    assert aggregate_ratios(ratios) == pytest.approx(4.0)
    for invalid in (
        dict(list(ratios.items())[:-1]),
        ratios | {"extra": 4.0},
        ratios | {"simple_1000": float("nan")},
        ratios | {"simple_1000": 0.0},
    ):
        with pytest.raises(ValueError):
            aggregate_ratios(invalid)


def test_frozen_artifact_integrity() -> None:
    check_upstream()
    manifest = load_manifest()
    for case in manifest["cases"]:
        load_case(case)


@pytest.mark.parametrize("case", load_manifest()["cases"], ids=lambda case: case["id"])
@pytest.mark.parametrize("strip", [False, True])
def test_all_frozen_batches_match_exactly_and_route_natively(
    case: dict, strip: bool
) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    sql, frozen = load_case(case)
    expected = frozen if not strip else sqlparse.split(sql, strip_semicolon=True)
    assert_native_split_matches(sql, strip, expected)


@pytest.mark.parametrize("case_id", ["comments_1000", "comments_10000"])
def test_frozen_comment_batches_match_tokens_and_native_splits(case_id: str) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    case = next(item for item in load_manifest()["cases"] if item["id"] == case_id)
    sql, frozen = load_case(case)
    assert fast_sqlparse._tokenize_native(sql) == list(sqlparse.lexer.tokenize(sql))
    assert sqlparse.split(sql) == frozen
    for strip in (False, True):
        expected = sqlparse.split(sql, strip_semicolon=strip)
        assert_native_split_matches(sql, strip, expected)


@pytest.mark.parametrize("case_id", ["procedural_1000", "procedural_10000"])
def test_frozen_procedural_batches_match_tokens_and_native_splits(case_id: str) -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    case = next(item for item in load_manifest()["cases"] if item["id"] == case_id)
    sql, frozen = load_case(case)
    assert fast_sqlparse._tokenize_native(sql) == list(sqlparse.lexer.tokenize(sql))
    assert sqlparse.split(sql) == frozen
    for strip in (False, True):
        expected = sqlparse.split(sql, strip_semicolon=strip)
        assert_native_split_matches(sql, strip, expected)


def test_corrupted_frozen_output_is_rejected(tmp_path: Path) -> None:
    case = load_manifest()["cases"][0]
    (tmp_path / case["outputs"]).write_bytes(gzip.compress(b'["changed"]'))
    with pytest.raises(ValueError, match="frozen artifact drift"):
        load_case(case, tmp_path)


@pytest.mark.parametrize("family", ["simple", "join", "unicode"])
def test_historical_inputs_are_preserved(family: str) -> None:
    assert make_batch(family, 1_000) == historical_batch(1_000, family)


def test_recorded_generated_cases_are_reproducible() -> None:
    report = json.loads((DATA / "baseline.json").read_bytes())
    recorded = {
        case["id"].rsplit("/strip=", 1)[0]: case["sql"]
        for case in report["verification"]
        if case["id"].startswith("generated/")
    }
    assert {case.id: case.sql for case in generated_cases()} == recorded


@pytest.mark.parametrize("strip", [False, True])
def test_bounded_public_split_differential(strip: bool) -> None:
    # Exact public-call compatibility is gating. Token gaps remain explicit diagnostics.
    for case in verification_cases():
        expected = sqlparse.split(input_for_case(case), strip_semicolon=strip)
        actual = fast_sqlparse.split(input_for_case(case), strip_semicolon=strip)
        routed, backend = fast_sqlparse._split_with_backend(
            input_for_case(case), strip_semicolon=strip
        )
        assert actual == expected, case.id
        assert routed == actual, case.id
        assert backend == case.expected_backend, case.id


def test_bounded_native_token_differential_and_route_denominators() -> None:
    native = fallback = exact = excluded = 0
    seen: set[tuple[str, str]] = set()
    for case in verification_cases():
        key = (case.sql, case.input_mode)
        if key in seen:
            continue
        seen.add(key)
        routed, backend = fast_sqlparse._split_with_backend(input_for_case(case))
        assert routed == sqlparse.split(input_for_case(case)), case.id
        assert backend == case.expected_backend, case.id
        if backend == "native":
            native += 1
            actual = fast_sqlparse._tokenize_native(case.sql)
            expected = list(sqlparse.lexer.tokenize(case.sql))
            assert actual == expected, case.id
            exact += 1
        else:
            fallback += 1
            excluded += 1
    assert native + fallback == len(seen)
    assert exact == native
    assert fallback == excluded == 2


def test_stable_configuration_repeated_threaded_calls_match_reference() -> None:
    if fast_sqlparse._native is None:
        pytest.skip("extension is not built")
    cases = [case for case in verification_cases() if case.id.startswith("focused/")][
        :12
    ]
    calls = [
        (case.sql, strip) for _ in range(8) for case in cases for strip in (False, True)
    ]

    def compare(call: tuple[str, bool]) -> tuple[bool, str]:
        sql, strip = call
        expected = sqlparse.split(sql, strip_semicolon=strip)
        actual, backend = fast_sqlparse._split_with_backend(sql, strip_semicolon=strip)
        assert actual == expected, (sql, strip)
        assert backend == "native", (sql, strip, backend)
        return True, backend

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(compare, calls))
    assert len(results) == len(calls)
    assert all(native for native, _ in results)
    assert {backend for _, backend in results} == {"native"}


def test_generated_mismatch_minimizer_retains_failure_predicate() -> None:
    from benchmarks.verification import minimize_failure

    minimized = minimize_failure("SELECT 123;", lambda sql: "123" in sql)
    assert minimized == "123"
    assert "123" in minimized


def test_discovered_failure_is_retained_as_future_verification_case(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from benchmarks import verification

    path = tmp_path / "verification-regressions.json"
    path.write_text("[]\n", encoding="utf-8")
    monkeypatch.setattr(verification, "REGRESSIONS_PATH", path)
    case = verification.Case("generated/7/0", "SELECT 123;", "seed 7, case 0")

    verification.retain_failure(case, "token-mismatch", "123", "canonical token pairs")

    record = json.loads(path.read_text(encoding="utf-8"))[0]
    assert record["sql"] == "123"
    assert record["original_sql"] == case.sql
    assert record["source"] == case.source
    assert any(item.sql == "123" for item in verification.verification_cases())


def test_extended_tier_reloads_durable_regressions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from benchmarks import verification

    path = tmp_path / "verification-regressions.json"
    path.write_text(
        json.dumps(
            [
                {
                    "id": "generated/7/0",
                    "source": "seed 7, case 0",
                    "input_mode": "text",
                    "expected_backend": "native",
                    "kind": "token-mismatch",
                    "sql": "SELECT 123;",
                }
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(verification, "REGRESSIONS_PATH", path)

    regressions = verification.regression_cases()

    assert len(regressions) == 1
    assert regressions[0].id == "regression/0/generated/7/0"
    assert regressions[0].sql == "SELECT 123;"
    assert regressions[0].expected_backend == "native"


def test_extended_regression_replay_reports_each_route_denominator() -> None:
    from benchmarks.extended_verification import replay_regression_case
    from benchmarks.verification import Case

    native_counts = replay_regression_case(
        Case("regression/native", "SELECT 1;", "test", expected_backend="native")
    )
    fallback_counts = replay_regression_case(
        Case(
            "regression/stream",
            "SELECT 1;",
            "test",
            input_mode="stream",
            expected_backend="owned",
        )
    )

    assert native_counts == {
        "native_split_checks": 2,
        "owned_split_checks": 0,
        "exact_token_checks": 1,
    }
    assert fallback_counts == {
        "native_split_checks": 0,
        "owned_split_checks": 2,
        "exact_token_checks": 0,
    }


def test_extended_report_separates_native_and_fallback_regression_denominators(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from benchmarks import extended_verification
    from benchmarks.verification import Case

    def generated(seeds: tuple[int, ...], count: int) -> list[Case]:
        if count == 1:
            return [Case("concurrency/test", "SELECT 1;", "test")]
        return []

    monkeypatch.setattr(extended_verification, "generated_cases", generated)
    monkeypatch.setattr(extended_verification, "fallback_cases", lambda: [])
    monkeypatch.setattr(
        extended_verification,
        "regression_cases",
        lambda: [
            Case("regression/native", "SELECT 1;", "test"),
            Case(
                "regression/stream",
                "SELECT 1;",
                "test",
                input_mode="stream",
                expected_backend="owned",
            ),
        ],
    )
    monkeypatch.setattr(extended_verification, "EXTENDED_SEEDS", (7,))
    monkeypatch.setattr(extended_verification, "CONCURRENCY_REPETITIONS", 1)
    monkeypatch.setattr(extended_verification, "CONCURRENCY_WORKERS", 1)

    report = extended_verification.run()

    assert report["regression_native_split_checks"] == 2
    assert report["regression_native_split_passes"] == 2
    assert report["regression_owned_split_checks"] == 2
    assert report["regression_owned_split_passes"] == 2
    assert report["regression_fallback_token_exclusions"] == 1


def test_extended_regression_second_strip_mismatch_is_minimized_and_retained(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from benchmarks import extended_verification, verification

    path = tmp_path / "verification-regressions.json"
    path.write_text("[]\n", encoding="utf-8")
    monkeypatch.setattr(verification, "REGRESSIONS_PATH", path)
    native_split = extended_verification.fast_sqlparse._split_with_backend

    def mismatch_when_stripping(sql: str, *, strip_semicolon: bool = False):
        if strip_semicolon and "SELECT" in sql:
            return ["incorrect"], "native"
        return native_split(sql, strip_semicolon=strip_semicolon)

    monkeypatch.setattr(
        extended_verification.fast_sqlparse,
        "_split_with_backend",
        mismatch_when_stripping,
    )
    case = verification.Case("regression/second-strip", "SELECT 123;", "test")

    with pytest.raises(AssertionError, match="strip=True"):
        extended_verification.replay_regression_case(case)

    record = json.loads(path.read_text(encoding="utf-8"))[0]
    assert record["kind"] == "split-mismatch"
    assert record["original_sql"] == case.sql
    assert record["sql"] != case.sql
    assert "SELECT" in record["sql"]


def test_extended_regression_second_strip_crash_is_minimized_and_retained(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from benchmarks import extended_verification, verification

    path = tmp_path / "verification-regressions.json"
    path.write_text("[]\n", encoding="utf-8")
    monkeypatch.setattr(verification, "REGRESSIONS_PATH", path)
    native_split = extended_verification.fast_sqlparse._split_with_backend

    def crash_when_stripping(sql: str, *, strip_semicolon: bool = False):
        if strip_semicolon and "SELECT" in sql:
            raise RuntimeError("injected split crash")
        return native_split(sql, strip_semicolon=strip_semicolon)

    monkeypatch.setattr(
        extended_verification.fast_sqlparse,
        "_split_with_backend",
        crash_when_stripping,
    )
    case = verification.Case("regression/second-strip-crash", "SELECT 123;", "test")

    with pytest.raises(AssertionError, match="split crash.*strip=True"):
        extended_verification.replay_regression_case(case)

    record = json.loads(path.read_text(encoding="utf-8"))[0]
    assert record["kind"] == "crash"
    assert record["original_sql"] == case.sql
    assert record["sql"] != case.sql
    assert "SELECT" in record["sql"]


def test_extended_regression_second_strip_route_mismatch_is_retained(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from benchmarks import extended_verification, verification

    path = tmp_path / "verification-regressions.json"
    path.write_text("[]\n", encoding="utf-8")
    monkeypatch.setattr(verification, "REGRESSIONS_PATH", path)
    native_split = extended_verification.fast_sqlparse._split_with_backend

    def fallback_when_stripping(sql: str, *, strip_semicolon: bool = False):
        actual, backend = native_split(sql, strip_semicolon=strip_semicolon)
        if strip_semicolon:
            return actual, "owned"
        return actual, backend

    monkeypatch.setattr(
        extended_verification.fast_sqlparse,
        "_split_with_backend",
        fallback_when_stripping,
    )
    case = verification.Case("regression/second-strip-route", "SELECT 123;", "test")

    with pytest.raises(AssertionError, match="expected native, got owned"):
        extended_verification.replay_regression_case(case)

    record = json.loads(path.read_text(encoding="utf-8"))[0]
    assert record["kind"] == "unexpected-route"
    assert record["original_sql"] == case.sql
    assert record["sql"] != case.sql


def test_extended_regression_token_mismatch_is_minimized_and_retained(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from benchmarks import extended_verification, verification

    path = tmp_path / "verification-regressions.json"
    path.write_text("[]\n", encoding="utf-8")
    monkeypatch.setattr(verification, "REGRESSIONS_PATH", path)
    tokenize = extended_verification.fast_sqlparse._tokenize_native

    def mismatched_tokens(sql: str):
        tokens = tokenize(sql)
        if "SELECT" in sql:
            tokens.append(("Error", "mismatch"))
        return tokens

    monkeypatch.setattr(
        extended_verification.fast_sqlparse,
        "_tokenize_native",
        mismatched_tokens,
    )
    case = verification.Case("regression/token", "SELECT 123;", "test")

    with pytest.raises(AssertionError, match="token mismatch"):
        extended_verification.replay_regression_case(case)

    record = json.loads(path.read_text(encoding="utf-8"))[0]
    assert record["kind"] == "token-mismatch"
    assert record["original_sql"] == case.sql
    assert record["sql"] != case.sql
    assert "SELECT" in record["sql"]


def test_timing_report_rejects_partial_and_unvalidated_suites(tmp_path: Path) -> None:
    import pyperf

    from benchmarks.corpus import MANIFEST_SHA256, batch_ids

    frozen_cases = {case["id"]: case for case in load_manifest()["cases"]}
    suite_count = 0

    def suite(
        backend: str = "native",
        complete: bool = True,
        native_overrides: dict | None = None,
        reference_version: str = "0.6.1",
    ) -> Path:
        nonlocal suite_count
        suite_count += 1
        benchmarks = []
        for case_id in batch_ids() if complete else batch_ids()[:-1]:
            case = frozen_cases[case_id]
            for label, seconds in (("reference", 1.0), ("native", 0.25)):
                run = pyperf.Run(
                    [seconds],
                    collect_metadata=False,
                    metadata={
                        "name": f"{label}_{case_id}",
                        "acceptance_manifest_sha256": MANIFEST_SHA256,
                        "validated_native_backend": backend,
                        "verified_output": 1,
                        "unit": "second",
                        "source_revision": "revision",
                        "native_source_sha256": "source-hash",
                        "extension_sha256": "extension-hash",
                        "extension_build_profile": "release",
                        "rustc": "rustc 1.99.1",
                        "sqlparse": reference_version,
                        "platform": "test-platform",
                        "python_version": "3.12.14",
                        "python_implementation": "cpython",
                        "python_executable": "/test/python",
                        "cpu_model_name": "test-cpu",
                        "cpu_count": 1,
                        "hostname": "test-host",
                        "acceptance_case": case_id,
                        "input_bytes": case["bytes"],
                        "script_repetitions": case["repetitions"],
                        "returned_statements": case["returned_statements"],
                    }
                    | (native_overrides or {} if label == "native" else {}),
                )
                benchmarks.append(pyperf.Benchmark([run]))
        path = tmp_path / f"suite-{suite_count}.json"
        pyperf.BenchmarkSuite(benchmarks).dump(str(path))
        return path

    assert timing_report(suite())["equally_weighted_geometric_mean"] == pytest.approx(
        4.0
    )
    historical = suite(reference_version="0.6.0")
    with pytest.raises(ValueError, match="missing/incompatible provenance"):
        timing_report(historical)
    assert (
        timing_report(historical, reference="0.6.0")["provenance"]["sqlparse"]
        == "0.6.0"
    )
    with pytest.raises(ValueError, match="exactly 24 measurements"):
        timing_report(suite(complete=False))
    with pytest.raises(ValueError, match="validation metadata"):
        timing_report(suite(backend="reference"))
    with pytest.raises(ValueError, match="mixed measurement provenance"):
        timing_report(suite(native_overrides={"extension_sha256": "other-extension"}))
    with pytest.raises(ValueError, match="mixed measurement provenance"):
        timing_report(suite(native_overrides={"wrapper_sha256": "other-wrapper"}))
    with pytest.raises(ValueError, match="mixed measurement provenance"):
        timing_report(
            suite(native_overrides={"timing_harness_sha256": "other-harness"})
        )
    with pytest.raises(ValueError, match="missing/incompatible provenance"):
        timing_report(suite(native_overrides={"sqlparse": "wrong-version"}))
    with pytest.raises(ValueError, match="missing/incompatible provenance"):
        timing_report(suite(native_overrides={"sqlparse": "0.6.0"}))
    with pytest.raises(ValueError, match="missing/incompatible provenance"):
        timing_report(suite(native_overrides={"extension_build_profile": "unknown"}))
    with pytest.raises(ValueError, match="workload metadata drift"):
        timing_report(suite(native_overrides={"returned_statements": 1}))
    with pytest.raises(ValueError, match="timing measurements in seconds"):
        timing_report(suite(native_overrides={"unit": "byte"}))


def test_upstream_inventory_cannot_silently_drop_licensed_sources(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from benchmarks import upstream
    from benchmarks.corpus import UPSTREAM_COMMIT, json_bytes

    (tmp_path / "provenance.json").write_bytes(
        json_bytes(
            {
                "commit": UPSTREAM_COMMIT,
                "version": "0.6.0",
                "files": [],
            }
        )
    )
    monkeypatch.setattr(upstream, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="upstream inventory drift"):
        upstream.check()
