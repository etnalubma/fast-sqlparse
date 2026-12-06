"""Shared Milestone 3 complete-operation correctness and route checks."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import platform
import statistics
import subprocess
import sys
from pathlib import Path
from typing import Any

from benchmarks import m3_b_formatting
from benchmarks.evidence_capture import new_output_path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = m3_b_formatting.MANIFEST_PATH
PARSE_OPERATIONS = ("parse", "parsestream")
FORMAT_OPTIONS = {"reindent": True, "keyword_case": "upper"}
PARSE_EDGE_CASES = (
    ("malformed_quote", "SELECT 'unterminated; SELECT 2;"),
    ("malformed_comment", "SELECT /* unterminated; SELECT 2;"),
    ("malformed_parenthesis", "SELECT (1; SELECT 2;"),
    ("procedural_block", "BEGIN; SELECT 1; SELECT 2; END; SELECT 3;"),
    ("resource_depth_110", "SELECT " + "(" * 110 + "1" + ")" * 110),
    (
        "resource_tokens_5000",
        "SELECT " + ", ".join(f"c{index}" for index in range(5000)) + " FROM t;",
    ),
)
FORMAT_EDGE_CASES = (
    ("malformed_quote", "SELECT 'unterminated; SELECT 2;", FORMAT_OPTIONS),
    ("malformed_comment", "SELECT /* unterminated; SELECT 2;", FORMAT_OPTIONS),
    ("malformed_parenthesis", "SELECT (1; SELECT 2;", FORMAT_OPTIONS),
    (
        "resource_right_margin_error",
        "select id from items where id=1;",
        {"right_margin": 20},
    ),
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def token_type_path(token: Any) -> list[str] | None:
    return list(token.ttype) if token.ttype is not None else None


def tree_snapshot(token: Any, parent: Any | None = None) -> dict[str, Any]:
    """Capture the complete recursive public tree, including parent relations."""
    return {
        "class": type(token).__qualname__,
        "type": token_type_path(token),
        "value_type": type(token.value).__qualname__,
        "value": token.value,
        "parent_link": token.parent is parent,
        "children": [tree_snapshot(child, token) for child in token.tokens]
        if token.is_group
        else None,
    }


def _parent_links_valid(token: Any, parent: Any | None = None) -> bool:
    return token.parent is parent and all(
        _parent_links_valid(child, token) for child in token.tokens
    ) if token.is_group else token.parent is parent


def _hash_field(hasher: Any, value: Any) -> None:
    encoded = json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode(
        "ascii"
    )
    hasher.update(len(encoded).to_bytes(8, "big"))
    hasher.update(encoded)


def _hash_tree_node(hasher: Any, token: Any, parent: Any | None) -> None:
    _hash_field(hasher, type(token).__qualname__)
    _hash_field(hasher, token_type_path(token))
    _hash_field(hasher, type(token.value).__qualname__)
    _hash_field(hasher, token.value)
    _hash_field(hasher, token.parent is parent)
    _hash_field(hasher, "group" if token.is_group else "leaf")
    if token.is_group:
        _hash_field(hasher, len(token.tokens))
        for child in token.tokens:
            _hash_tree_node(hasher, child, token)


def tree_digest(statements: tuple[Any, ...] | list[Any]) -> str:
    """Hash complete ordered trees without materializing a second tree copy."""
    hasher = hashlib.sha256()
    _hash_field(hasher, len(statements))
    for statement in statements:
        _hash_tree_node(hasher, statement, None)
    return hasher.hexdigest()


def mutation_checks(statements: tuple[Any, ...] | list[Any]) -> dict[str, Any]:
    """Exercise retained tree/leaf identity, value mutation and child-list mutation."""
    if not statements:
        return {
            "applicable": False,
            "statement_identity_retained": True,
            "leaf_identity_retained": True,
            "value_mutation_visible": True,
            "child_list_mutable": True,
            "parent_links_valid_after_restore": True,
        }

    statement = statements[0]
    leaves_before = list(statement.flatten())
    statement_identity = id(statement)
    value_visible = False
    leaf_identity_retained = True
    if leaves_before:
        leaf = leaves_before[0]
        original_value = leaf.value
        original_text = str(statement)
        try:
            leaf.value = original_value + "__m3d_mutation_probe__"
            value_visible = str(statement) != original_text
            leaf_identity_retained = any(
                current is leaf for current in statement.flatten()
            )
        finally:
            leaf.value = original_value
        leaf_identity_retained = leaf_identity_retained and all(
            before is after
            for before, after in zip(
                leaves_before, statement.flatten(), strict=True
            )
        )

    child_list = statement.tokens
    original_children = list(child_list)
    try:
        child_list.reverse()
        child_list_mutable = statement.tokens is child_list
    finally:
        child_list[:] = original_children
    child_list_mutable = child_list_mutable and all(
        original is current
        for original, current in zip(
            original_children, child_list, strict=True
        )
    )
    return {
        "applicable": bool(leaves_before),
        "statement_identity_retained": id(statement) == statement_identity,
        "leaf_identity_retained": leaf_identity_retained,
        "value_mutation_visible": value_visible,
        "child_list_mutable": child_list_mutable,
        "parent_links_valid_after_restore": _parent_links_valid(statement),
    }


def observe_parse_call(
    package: Any,
    operation: str,
    sql: str,
    *,
    native_parse: bool | None = None,
) -> dict[str, Any]:
    """Observe one complete public parse/parsestream call and its returned trees."""
    if operation not in PARSE_OPERATIONS:
        raise ValueError(f"unsupported parse operation: {operation!r}")
    original_native_parse = None
    if native_parse is not None and hasattr(package, "_NATIVE_PARSE_ENABLED"):
        original_native_parse = package._NATIVE_PARSE_ENABLED
        package._NATIVE_PARSE_ENABLED = native_parse
    try:
        try:
            call = getattr(package, operation)
            raw_result = call(sql)
            if operation == "parsestream":
                stream_is_lazy_iterator = iter(raw_result) is raw_result
                statements = list(raw_result)
            else:
                stream_is_lazy_iterator = None
                statements = list(raw_result)
            mutations = mutation_checks(statements)
            return {
                "result_container": type(raw_result).__qualname__,
                "stream_is_lazy_iterator": stream_is_lazy_iterator,
                "statement_count": len(statements),
                "tree_sha256": tree_digest(statements),
                "parent_links_valid": all(
                    _parent_links_valid(statement) for statement in statements
                ),
                "mutation_checks": mutations,
            }
        except Exception as error:  # preserve the public error type and message
            return {
                "exception": {
                    "type": type(error).__qualname__,
                    "message": str(error),
                }
            }
    finally:
        if original_native_parse is not None:
            package._NATIVE_PARSE_ENABLED = original_native_parse


def compare_parse_call(
    package: Any, reference: Any, operation: str, sql: str
) -> dict[str, Any]:
    """Compare one complete owned public operation with the pinned reference."""
    owned = observe_parse_call(package, operation, sql, native_parse=False)
    selected = observe_parse_call(package, operation, sql)
    expected = observe_parse_call(reference, operation, sql)
    return {
        "operation": operation,
        "fast_sqlparse": owned,
        "selected_fast_sqlparse": selected,
        "reference": expected,
        "equal": owned == expected,
        "selected_equal": selected == expected,
    }


def _parse_workload_cases(
    fast_sqlparse: Any,
    reference: Any,
    cases: dict[str, dict[str, Any]],
    manifest: dict[str, Any],
) -> list[dict[str, Any]]:
    case_ids = manifest["bundles"]["primary_reindent_upper"]["cases"]
    inputs = [
        {
            "id": case_id,
            "family": cases[case_id]["spec"]["family"],
            "kind": cases[case_id]["spec"]["kind"],
            "sql": cases[case_id]["sql"],
            "input_bytes": cases[case_id]["input_bytes"],
            "input_sha256": cases[case_id]["input_sha256"],
        }
        for case_id in case_ids
    ]
    inputs.extend(
        {
            "id": case_id,
            "family": "malformed_or_resource",
            "kind": "bounded acceptance witness",
            "sql": sql,
            "input_bytes": len(sql.encode("utf-8")),
            "input_sha256": digest(sql.encode("utf-8")),
        }
        for case_id, sql in PARSE_EDGE_CASES
    )
    results = []
    for case in inputs:
        for operation in PARSE_OPERATIONS:
            comparison = compare_parse_call(
                fast_sqlparse, reference, operation, case["sql"]
            )
            comparison.update(
                {
                    "case": case["id"],
                    "family": case["family"],
                    "input_kind": case["kind"],
                    "input_bytes": case["input_bytes"],
                    "input_sha256": case["input_sha256"],
                    "owned_route": fast_sqlparse._parse_route(
                        operation, case["sql"], native_parse=False
                    ),
                    "route": fast_sqlparse._parse_route(operation, case["sql"]),
                }
            )
            results.append(comparison)
    return results


def _customization_check(fast_sqlparse: Any, reference: Any) -> dict[str, Any]:
    from fast_sqlparse import lexer as owned_lexer, tokens as owned_tokens

    reference_lexer = importlib.import_module("sqlparse.lexer")
    reference_tokens = importlib.import_module("sqlparse.tokens")
    owned_instance = owned_lexer.Lexer.get_default_instance()
    reference_instance = reference_lexer.Lexer.get_default_instance()
    sql = "SELECT M3DCUSTOMWORD;"
    try:
        owned_instance.default_initialization()
        reference_instance.default_initialization()
        owned_instance.add_keywords({"M3DCUSTOMWORD": owned_tokens.Keyword})
        reference_instance.add_keywords({
            "M3DCUSTOMWORD": reference_tokens.Keyword,
        })
        comparison = compare_parse_call(fast_sqlparse, reference, "parse", sql)
        comparison.update(
            {
                "case": "custom_lexer_keyword",
                "route": fast_sqlparse._parse_route("parse", sql),
            }
        )
        return comparison
    finally:
        owned_instance.default_initialization()
        reference_instance.default_initialization()


def _lazy_configuration_witness(fast_sqlparse: Any) -> dict[str, Any]:
    from benchmarks import issue77_bridge
    from fast_sqlparse import lexer, tokens

    reference = importlib.import_module("sqlparse")
    reference_lexer = importlib.import_module("sqlparse.lexer")
    reference_tokens = importlib.import_module("sqlparse.tokens")
    instance = lexer.Lexer.get_default_instance()
    reference_instance = reference_lexer.Lexer.get_default_instance()

    def second_statement_kind(mode: str) -> list[str] | None:
        instance.default_initialization()
        try:
            with issue77_bridge.route(mode):
                statements = fast_sqlparse.parsestream(
                    "SELECT 1; SELECT bridgewitness;"
                )
                next(statements)
                instance.add_keywords({"BRIDGEWITNESS": tokens.Keyword})
                second = next(statements)
                token_type = next(
                    token.ttype
                    for token in second.flatten()
                    if token.value == "bridgewitness"
                )
                return list(token_type)
        finally:
            instance.default_initialization()

    reference_instance.default_initialization()
    try:
        reference_statements = reference.parsestream(
            "SELECT 1; SELECT bridgewitness;"
        )
        next(reference_statements)
        reference_instance.add_keywords(
            {"BRIDGEWITNESS": reference_tokens.Keyword}
        )
        reference_second = next(reference_statements)
        reference_kind = list(
            next(
                token.ttype
                for token in reference_second.flatten()
                if token.value == "bridgewitness"
            )
        )
    finally:
        reference_instance.default_initialization()

    original_native_parse = fast_sqlparse._NATIVE_PARSE_ENABLED
    fast_sqlparse._NATIVE_PARSE_ENABLED = False
    try:
        baseline = second_statement_kind("baseline")
        native_before = issue77_bridge.COUNTS["native"]
        candidate = second_statement_kind("candidate")
        native_calls = issue77_bridge.COUNTS["native"] - native_before
    finally:
        fast_sqlparse._NATIVE_PARSE_ENABLED = original_native_parse
        instance.default_initialization()
    return {
        "witness": "lexer keyword added between lazy parsestream iterations",
        "reference_second_statement_token_type": reference_kind,
        "baseline_second_statement_token_type": baseline,
        "eager_candidate_second_statement_token_type": candidate,
        "candidate_native_token_calls": native_calls,
        "baseline_matches_reference": baseline == reference_kind,
        "mismatch_detected": baseline != candidate and native_calls > 0,
        "production_behavior_changed": False,
        "candidate_status": "rejected historical eager-token bridge",
    }


def _format_edge_comparisons(
    fast_sqlparse: Any, reference: Any
) -> list[dict[str, Any]]:
    comparisons = []
    for case_id, sql, options in FORMAT_EDGE_CASES:
        owned = m3_b_formatting.observed(fast_sqlparse.format, sql, options)
        expected = m3_b_formatting.observed(reference.format, sql, options)
        comparisons.append(
            {
                "case": case_id,
                "input_bytes": len(sql.encode("utf-8")),
                "input_sha256": digest(sql.encode("utf-8")),
                "options": options,
                "fast_sqlparse_public_call": owned,
                "reference_public_call": expected,
                "equal": owned == expected,
                "route": m3_b_formatting.route_details(
                    fast_sqlparse, sql, options
                ),
            }
        )
    return comparisons


def _candidate_parse_routes(
    comparisons: dict[str, dict[str, Any]], fast_sqlparse: Any
) -> dict[str, dict[str, Any]]:
    owned_stages = fast_sqlparse._parse_route("parse")["stages"]
    return {
        case_id: {
            "operation": "parse",
            "backend": "hybrid" if item["route"] == "native" else "owned",
            "stages":
                {
                    "scanning": "native tokenization, eagerly materialized",
                    "statement_segmentation": "python owned statement splitter",
                    "grouping": "python owned grouping passes",
                    "public_tree_construction": "python owned token and tree objects",
                }
                if item["route"] == "native"
                else owned_stages,
        }
        for case_id, item in comparisons.items()
    }


def _file_hashes(paths: list[Path]) -> dict[str, str]:
    return {
        str(path.relative_to(ROOT)): digest(path.read_bytes())
        for path in paths
    }


def _package_hashes(root: Path) -> dict[str, str]:
    return {
        str(path.relative_to(root)): digest(path.read_bytes())
        for path in sorted(root.rglob("*.py"))
    }


def _provenance(fast_sqlparse: Any, reference: Any) -> dict[str, Any]:
    package_roots = {
        "fast_sqlparse": Path(fast_sqlparse.__file__).resolve().parent,
        "sqlparse": Path(reference.__file__).resolve().parent,
    }
    extension = getattr(fast_sqlparse, "_native", None)
    extension_path = Path(extension.__file__).resolve() if extension else None
    python_sources = {
        label: _package_hashes(root)
        for label, root in package_roots.items()
    }
    build_inputs = [
        ROOT / name
        for name in (
            "Cargo.toml",
            "Cargo.lock",
            "pyproject.toml",
            "rust-toolchain.toml",
        )
        if (ROOT / name).is_file()
    ]
    rust_sources = sorted((ROOT / "src").rglob("*.rs"))
    return {
        "source_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "reference_version": reference.__version__,
        "fast_sqlparse_package": str(package_roots["fast_sqlparse"]),
        "sqlparse_package": str(package_roots["sqlparse"]),
        "python_source_sha256": python_sources,
        "harness_sha256": _file_hashes(
            [
                Path(__file__).resolve(),
                Path(m3_b_formatting.__file__).resolve(),
                MANIFEST_PATH.resolve(),
                (ROOT / "benchmarks/issue77_bridge.py").resolve(),
                (ROOT / "benchmarks/issue77_profile.py").resolve(),
            ]
        ),
        "rust_source_sha256": _file_hashes(rust_sources),
        "build_input_sha256": _file_hashes(build_inputs),
        "native_extension": str(extension_path) if extension_path else None,
        "native_extension_sha256": digest(extension_path.read_bytes())
        if extension_path
        else None,
        "build_profile": os.environ.get("FAST_SQLPARSE_BUILD_PROFILE", "unknown"),
        "rustc": subprocess.check_output(["rustc", "--version"], text=True).strip(),
    }


def _parse_contracts_passed(comparisons: list[dict[str, Any]]) -> bool:
    for comparison in comparisons:
        for key in ("fast_sqlparse", "selected_fast_sqlparse"):
            observation = comparison.get(key)
            if observation is None or "exception" in observation:
                continue
            if not observation["parent_links_valid"]:
                return False
            if comparison["operation"] == "parse":
                if observation["result_container"] != "tuple":
                    return False
            elif (
                observation["result_container"] != "generator"
                or observation["stream_is_lazy_iterator"] is not True
            ):
                return False
            mutations = observation["mutation_checks"]
            if mutations["applicable"] and not all(
                mutations[name]
                for name in (
                    "statement_identity_retained",
                    "leaf_identity_retained",
                    "value_mutation_visible",
                    "child_list_mutable",
                    "parent_links_valid_after_restore",
                )
            ):
                return False
    return True


def _rss_kib() -> int:
    if not sys.platform.startswith("linux"):
        raise RuntimeError("isolated parse memory checks require Linux VmHWM")
    for line in Path("/proc/self/status").read_text(encoding="ascii").splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1])
    raise RuntimeError("/proc/self/status has no VmHWM")


def _parse_memory_worker(
    backend: str, case_id: str, expected_tree_sha256: str
) -> dict[str, Any]:
    if backend not in {"owned", "candidate"}:
        raise ValueError(f"unknown parse memory backend: {backend!r}")
    from benchmarks import issue77_bridge

    fast_sqlparse = importlib.import_module("fast_sqlparse")
    manifest, _raw = m3_b_formatting.read_manifest()
    case_spec = next(case for case in manifest["cases"] if case["id"] == case_id)
    route_name = "candidate" if backend == "candidate" else "baseline"
    original_native_parse = fast_sqlparse._NATIVE_PARSE_ENABLED
    fast_sqlparse._NATIVE_PARSE_ENABLED = False
    try:
        with issue77_bridge.route(route_name):
            fast_sqlparse.parse("SELECT 1;")
            warmed_peak = _rss_kib()
            sql = m3_b_formatting.make_input(case_spec, manifest)
            input_peak = _rss_kib()
            before_native_calls = issue77_bridge.COUNTS["native"]
            statements = fast_sqlparse.parse(sql)
            call_peak = _rss_kib()
            native_calls = issue77_bridge.COUNTS["native"] - before_native_calls
            actual_tree_sha256 = tree_digest(statements)
            parent_links_valid = all(
                _parent_links_valid(statement) for statement in statements
            )
            route = (
                {
                    "operation": "parse",
                    "backend": "hybrid",
                    "stages": {
                        "scanning": "native tokenization, eagerly materialized",
                        "statement_segmentation": "python owned statement splitter",
                        "grouping": "python owned grouping passes",
                        "public_tree_construction": (
                            "python owned token and tree objects"
                        ),
                    },
                }
                if native_calls
                else fast_sqlparse._parse_route(
                    "parse", sql, native_parse=False
                )
            )
    finally:
        fast_sqlparse._NATIVE_PARSE_ENABLED = original_native_parse
    return {
        "case": case_id,
        "backend": backend,
        "input_bytes": len(sql.encode("utf-8")),
        "input_sha256": digest(sql.encode("utf-8")),
        "statement_count": len(statements),
        "expected_tree_sha256": expected_tree_sha256,
        "actual_tree_sha256": actual_tree_sha256,
        "output_matches_reference": actual_tree_sha256 == expected_tree_sha256,
        "parent_links_valid": parent_links_valid,
        "native_tokenizer_calls": native_calls,
        "route": route,
        "warmed_peak_rss_kib": warmed_peak,
        "input_built_peak_rss_kib": input_peak,
        "complete_call_peak_rss_kib": call_peak,
        "input_incremental_peak_rss_kib": max(0, input_peak - warmed_peak),
        "call_incremental_peak_rss_kib": max(0, call_peak - input_peak),
        "large_call_raised_high_water": call_peak > input_peak,
    }


def build_parse_memory_report(repeat: int = 5) -> dict[str, Any]:
    if repeat < 1:
        raise ValueError("repeat must be positive")
    fast_sqlparse = importlib.import_module("fast_sqlparse")
    reference = importlib.import_module("sqlparse")
    manifest, raw_manifest = m3_b_formatting.read_manifest()
    cases = m3_b_formatting.build_cases(manifest)
    measurements = []
    all_outputs_match = True
    for case_id in m3_b_formatting.MEMORY_CASES:
        sql = cases[case_id]["sql"]
        expected = tree_digest(reference.parse(sql))
        records = []
        for cycle in range(repeat):
            order = (
                ("owned", "candidate", "control")
                if cycle % 2 == 0
                else ("control", "candidate", "owned")
            )
            for requested_backend in order:
                backend = (
                    "owned" if requested_backend == "control" else requested_backend
                )
                command = [
                    sys.executable,
                    "-m",
                    "benchmarks.m3_acceptance",
                    "--memory-worker",
                    backend,
                    case_id,
                    expected,
                ]
                completed = subprocess.run(
                    command,
                    cwd=ROOT,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=300,
                    env=os.environ.copy(),
                )
                if completed.returncode:
                    raise RuntimeError(
                        "parse memory worker failed: "
                        f"{completed.stderr.strip()}"
                    )
                record = json.loads(completed.stdout)
                record.update(
                    {"requested_backend": requested_backend, "cycle": cycle}
                )
                records.append(record)
                all_outputs_match = all_outputs_match and record[
                    "output_matches_reference"
                ] and record["parent_links_valid"]

        median_peaks = {
            mode: float(
                statistics.median(
                    record["complete_call_peak_rss_kib"]
                    for record in records
                    if record["requested_backend"] == mode
                )
            )
            for mode in ("owned", "candidate", "control")
        }
        measurements.append(
            {
                "case": case_id,
                "input_bytes": cases[case_id]["input_bytes"],
                "input_sha256": cases[case_id]["input_sha256"],
                "expected_tree_sha256": expected,
                "records": records,
                "median_complete_call_peak_rss_kib": median_peaks,
                "candidate_to_owned_peak_ratio": (
                    median_peaks["candidate"] / median_peaks["owned"]
                ),
                "control_to_owned_peak_ratio": (
                    median_peaks["control"] / median_peaks["owned"]
                ),
                "median_call_incremental_peak_rss_kib": {
                    mode: float(
                        statistics.median(
                            record["call_incremental_peak_rss_kib"]
                            for record in records
                            if record["requested_backend"] == mode
                        )
                    )
                    for mode in ("owned", "candidate", "control")
                },
                "all_large_calls_raised_high_water": all(
                    record["large_call_raised_high_water"] for record in records
                ),
            }
        )
    return {
        "schema": 1,
        "command": sys.argv,
        "operation": "complete public fast_sqlparse.parse() call",
        "candidate_status": (
            "diagnostic only: eager token delivery fails the lazy-configuration witness"
        ),
        "repeat_per_backend_and_case": repeat,
        "sampling_order": (
            "owned/candidate/control alternating with control/candidate/owned"
        ),
        "memory_protocol": (
            "fresh process per backend/case/repeat; warm a short complete parse; "
            "record VmHWM; build the large input; record VmHWM; execute parse; "
            "record VmHWM before tree hashing"
        ),
        "workload_manifest": str(MANIFEST_PATH.relative_to(ROOT)),
        "workload_manifest_sha256": digest(raw_manifest),
        "environment": {
            "python": sys.version,
            "executable": sys.executable,
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
        },
        "provenance": _provenance(fast_sqlparse, reference),
        "measurements": measurements,
        "summary": {
            "all_outputs_match_reference": all_outputs_match,
            "memory_probes_conclusive": all(
                item["all_large_calls_raised_high_water"] for item in measurements
            ),
            "performance_gate_evaluated": False,
        },
    }


def build_report(command: list[str] | None = None) -> dict[str, Any]:
    fast_sqlparse = importlib.import_module("fast_sqlparse")
    reference = importlib.import_module("sqlparse")
    manifest, _raw_manifest = m3_b_formatting.read_manifest()
    cases = m3_b_formatting.build_cases(manifest)
    original_candidate_state = fast_sqlparse._NATIVE_FORMAT_ENABLED
    fast_sqlparse._NATIVE_FORMAT_ENABLED = False
    try:
        format_comparisons = m3_b_formatting.compare_set(
            fast_sqlparse, reference, cases, manifest
        )
        format_comparisons.extend(
            _format_edge_comparisons(fast_sqlparse, reference)
        )
        parse_comparisons = _parse_workload_cases(
            fast_sqlparse, reference, cases, manifest
        )
        customization = _customization_check(fast_sqlparse, reference)

        fast_sqlparse._NATIVE_FORMAT_ENABLED = True
        candidate_format_comparisons = m3_b_formatting.compare_set(
            fast_sqlparse, reference, cases, manifest
        )
        candidate_format_comparisons.extend(
            _format_edge_comparisons(fast_sqlparse, reference)
        )

        from benchmarks import issue77_bridge

        original_parse_state = fast_sqlparse._NATIVE_PARSE_ENABLED
        fast_sqlparse._NATIVE_PARSE_ENABLED = False
        try:
            candidate_parse_checks = issue77_bridge.check()
        finally:
            fast_sqlparse._NATIVE_PARSE_ENABLED = original_parse_state
        lazy_witness = _lazy_configuration_witness(fast_sqlparse)
    finally:
        fast_sqlparse._NATIVE_FORMAT_ENABLED = original_candidate_state

    parse_passed = (
        all(
            item["equal"] and item["selected_equal"]
            for item in parse_comparisons
        )
        and _parse_contracts_passed(parse_comparisons)
        and customization["equal"]
        and customization["selected_equal"]
        and _parse_contracts_passed([customization])
    )
    format_passed = all(item["equal"] for item in format_comparisons)
    candidate_parse_passed = all(
        item["equal"] for item in candidate_parse_checks.values()
    )
    candidate_format_passed = all(
        item["equal"] for item in candidate_format_comparisons
    )
    witness_passed = (
        lazy_witness["baseline_matches_reference"]
        and lazy_witness["mismatch_detected"]
    )
    route_case_id = manifest["bundles"]["primary_reindent_upper"]["cases"][0]
    route_sql = cases[route_case_id]["sql"]
    report = {
        "schema": 1,
        "command": command or sys.argv,
        "scope": (
            "complete-operation correctness and route checks; no new timing claim"
        ),
        "environment": {
            "python": sys.version,
            "executable": sys.executable,
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
        },
        "provenance": _provenance(fast_sqlparse, reference),
        "workload": {
            "manifest": str(MANIFEST_PATH.relative_to(ROOT)),
            "manifest_sha256": digest(MANIFEST_PATH.read_bytes()),
            "format_case_count": len(format_comparisons),
            "parse_input_count": len(parse_comparisons) // len(PARSE_OPERATIONS),
            "parse_operation_count": len(parse_comparisons),
            "parse_operations": list(PARSE_OPERATIONS),
            "format_operation": "format",
        },
        "parse_routes": {
            operation: fast_sqlparse._parse_route(operation, route_sql)
            for operation in PARSE_OPERATIONS
        },
        "parse_comparisons": parse_comparisons,
        "customization": customization,
        "candidate_parse_checks": {
            case_id: {
                **result,
                "operation_route": _candidate_parse_routes(
                    {case_id: result}, fast_sqlparse
                )[case_id],
            }
            for case_id, result in candidate_parse_checks.items()
        },
        "lazy_configuration_witness": lazy_witness,
        "format_comparisons": format_comparisons,
        "candidate_format_comparisons": candidate_format_comparisons,
        "summary": {
            "owned_parse_and_stream_match_reference": parse_passed,
            "selected_parse_and_stream_match_reference": all(
                item["selected_equal"] for item in parse_comparisons
            )
            and customization["selected_equal"],
            "owned_format_matches_reference": format_passed,
            "eager_candidate_parse_matches_owned_static_checks": candidate_parse_passed,
            "format_candidate_matches_reference": candidate_format_passed,
            "known_eager_candidate_mismatch_detected": witness_passed,
            "all_checks_passed": (
                parse_passed
                and format_passed
                and candidate_parse_passed
                and candidate_format_passed
                and witness_passed
            ),
        },
    }
    return report


def write_report(path: Path, report: dict[str, Any]) -> None:
    if path.exists():
        raise SystemExit(f"refusing to overwrite evidence: {path}")
    path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("check", "parse-memory"), default="check")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument(
        "--memory-worker",
        nargs=3,
        metavar=("BACKEND", "CASE", "EXPECTED_TREE_SHA256"),
        help=argparse.SUPPRESS,
    )
    args = parser.parse_args()
    if args.memory_worker:
        result = _parse_memory_worker(*args.memory_worker)
        print(json.dumps(result))
        return
    args.output = args.output or new_output_path(f"m3-d-{args.mode}", ".json")
    if args.mode == "parse-memory":
        report = build_parse_memory_report(args.repeat)
    else:
        report = build_report()
    write_report(args.output, report)
    summary = report["summary"]
    if args.mode == "check":
        print(
            "M3-D acceptance: "
            f"parse={summary['owned_parse_and_stream_match_reference']} "
            f"format={summary['owned_format_matches_reference']} "
            f"p-cand={summary['eager_candidate_parse_matches_owned_static_checks']} "
            f"format-candidate={summary['format_candidate_matches_reference']} "
            f"lazy-witness={summary['known_eager_candidate_mismatch_detected']}"
        )
    else:
        print(
            "M3-D parse memory: "
            f"outputs={summary['all_outputs_match_reference']} "
            f"high-water={summary['memory_probes_conclusive']}"
        )
    print(f"wrote acceptance evidence: {args.output}")
    passed = (
        summary["all_checks_passed"]
        if args.mode == "check"
        else summary["all_outputs_match_reference"]
    )
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
