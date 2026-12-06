"""Shared Milestone 3 owned-operation and route acceptance checks."""

import fast_sqlparse
from benchmarks import issue77_bridge, m3_acceptance


def test_parse_route_reports_each_owned_stage():
    route = fast_sqlparse._parse_route("parsestream", b"SELECT 1;")

    assert route == {
        "operation": "parsestream",
        "backend": "owned",
        "stages": {
            "scan": "owned Python Lexer.get_tokens",
            "token_mapping": "owned Python token types",
            "statement_segmentation": "Python StatementSplitter",
            "grouping": (
                "Python orchestration; native 14-pass cluster requires separate "
                "binding observation"
            ),
            "tree_construction": "Python-owned mutable token/tree objects",
        },
    }


def test_parse_route_reports_native_scan_for_supported_string():
    route = fast_sqlparse._parse_route("parse", "SELECT 1;")

    assert route == {
        "operation": "parse",
        "backend": "hybrid",
        "stages": {
            "scan": "native resumable Rust cursor",
            "token_mapping": "per-token native Kind to Python token type",
            "statement_segmentation": "Python StatementSplitter",
            "grouping": (
                "Python orchestration; native 14-pass cluster requires separate "
                "binding observation"
            ),
            "tree_construction": "Python-owned mutable token/tree objects",
        },
    }


def test_recursive_tree_snapshot_and_digest_retain_mutation_observations():
    statement = fast_sqlparse.parse("SELECT a FROM t;")[0]
    snapshot = m3_acceptance.tree_snapshot(statement)
    before = m3_acceptance.tree_digest([statement])
    first_leaf = next(statement.flatten())
    original_value = first_leaf.value
    try:
        first_leaf.value = original_value + "_changed"
        assert m3_acceptance.tree_digest([statement]) != before
    finally:
        first_leaf.value = original_value

    assert snapshot["class"] == "Statement"
    assert snapshot["value"] == "SELECT a FROM t;"
    assert snapshot["parent_link"] is True
    assert m3_acceptance.tree_digest([statement]) == before


def test_shared_acceptance_passes_owned_baselines_and_detects_eager_witness():
    formatting_enabled = fast_sqlparse._NATIVE_FORMAT_ENABLED
    report = m3_acceptance.build_report(["test_m3_acceptance"])

    assert report["summary"] == {
        "owned_parse_and_stream_match_reference": True,
        "selected_parse_and_stream_match_reference": True,
        "owned_format_matches_reference": True,
        "eager_candidate_parse_matches_owned_static_checks": True,
        "format_candidate_matches_reference": True,
        "known_eager_candidate_mismatch_detected": True,
        "all_checks_passed": True,
    }
    assert report["lazy_configuration_witness"][
        "reference_second_statement_token_type"
    ] == ["Keyword"]
    assert report["lazy_configuration_witness"]["baseline_matches_reference"] is True
    assert report["lazy_configuration_witness"][
        "baseline_second_statement_token_type"
    ] == ["Keyword"]
    assert report["lazy_configuration_witness"][
        "eager_candidate_second_statement_token_type"
    ] == ["Name"]
    assert report["lazy_configuration_witness"]["production_behavior_changed"] is False
    assert all(
        item["equal"]
        and item["selected_equal"]
        and item["owned_route"]["backend"] == "owned"
        and item["route"]["backend"] == "hybrid"
        for item in report["parse_comparisons"]
    )
    assert all(item["equal"] for item in report["format_comparisons"])
    assert all(
        item["equal"] for item in report["candidate_format_comparisons"]
    )
    assert all(
        item["equal"] for item in report["candidate_parse_checks"].values()
    )
    assert any(
        item["route"]["backend"] == "native"
        for item in report["candidate_format_comparisons"]
    )
    assert any(
        item["operation_route"]["backend"] == "hybrid"
        for item in report["candidate_parse_checks"].values()
    )
    assert report["customization"]["route"]["backend"] == "owned"
    assert all(
        item["route"]["backend"] == "owned"
        for item in report["format_comparisons"]
    )
    assert fast_sqlparse._NATIVE_FORMAT_ENABLED is formatting_enabled
    assert fast_sqlparse.lexer.tokenize is issue77_bridge.ORIGINAL
