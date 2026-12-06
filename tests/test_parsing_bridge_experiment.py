"""Regression checks for the experimental bridge, not a public parse API."""

import json
import subprocess
import sys

import pytest
import sqlparse
from sqlparse import tokens as T

from benchmarks import parsing_bridge as experiment


def test_bridge_preserves_tokens_and_statement_whitespace():
    sql = "SELECT '🐙;'; -- comment\n SELECT (2);  "
    result = experiment.compare(sql)
    assert result["matched"] and result["timable"]
    assert all(result["retained_leaf_identity"]["bridge"]["value"])
    reference = result["parses"]["reference"]["value"]
    assert reference["statements"] == [
        str(statement) for statement in sqlparse.parse(sql)
    ]
    assert reference["statements"] != result["split_then_retokenize"]["value"]
    assert result["tokens"]["bridge"]["value"][0] == ["Token.Keyword.DML", "SELECT"]
    assert reference["trees"][0][0] == "Statement"


def test_bridge_exposes_unsupported_inputs_and_custom_configuration():
    result = experiment.input_checks()
    assert result["surrogate"]["direct_native"]["exception"] == "UnicodeEncodeError"
    assert result["bytes_invalid"]["reference"]["statements"] == ["SELECT ÿ;"]
    assert result["invalid"]["reference"]["exception"] == "TypeError"
    assert result["custom_keyword"]["bridge"]["exception"] == "RuntimeError"
    assert experiment.bridge("SELECT 1;")


def test_comparison_reports_token_mismatch(monkeypatch):
    monkeypatch.setattr(
        experiment.fast_sqlparse, "_tokenize_native", lambda sql: [(T.Name, sql)]
    )
    result = experiment.compare("SELECT 1;")
    assert not result["matched"] and not result["timable"]
    witness = result["differences"]["tokens"]
    assert witness == {
        "path": ["value", 0, 0],
        "reference": "Token.Keyword.DML",
        "bridge": "Token.Name",
    }
    assert (
        result["parses"]["reference"]["value"]["trees"]
        != (result["parses"]["bridge"]["value"]["trees"])
    )


def test_comparison_saves_exception_mismatch_and_returns_failure(monkeypatch, tmp_path):
    def fail(_sql):
        raise ValueError("bridge witness")

    monkeypatch.setattr(experiment, "bridge", fail)
    monkeypatch.setattr(experiment, "CASES", {"witness": "SELECT 1;"})
    sample = {"tokens": {"sha256": "same"}, "statements_and_trees": {"sha256": "same"}}
    monkeypatch.setattr(
        experiment.subprocess,
        "check_output",
        lambda *args, **kwargs: (
            "test-head\n" if args[0][0] == "git" else json.dumps(sample)
        ),
    )
    output = tmp_path / "report.json"
    monkeypatch.setattr("sys.argv", ["parsing_bridge", "--output", str(output)])
    with pytest.raises(SystemExit) as error:
        experiment.main()
    assert error.value.code == 1
    report = json.loads(output.read_text())
    result = report["comparisons"]["witness"]
    assert result["parses"]["bridge"]["exception"] == {
        "type": "builtins.ValueError",
        "message": "bridge witness",
    }
    assert report["measurements"]["witness"]["skipped"]


def test_matching_exceptions_are_recorded_but_not_timed(monkeypatch):
    def fail(_sql):
        raise ValueError("same failure")

    monkeypatch.setattr(experiment, "bridge", fail)
    monkeypatch.setattr(experiment.sqlparse, "parse", fail)
    result = experiment.compare("SELECT 1;")
    assert result["matched"] and not result["timable"]
    assert result["parses"]["reference"]["exception"]["message"] == "same failure"


def test_experiment_import_does_not_require_resource():
    code = """
import builtins
real_import = builtins.__import__
def import_without_resource(name, *args, **kwargs):
    if name == 'resource':
        raise ModuleNotFoundError('resource')
    return real_import(name, *args, **kwargs)
builtins.__import__ = import_without_resource
import benchmarks.parsing_bridge
"""
    subprocess.run([sys.executable, "-c", code], check=True)


@pytest.mark.parametrize("mutation", ["add_keywords", "same_size"])
def test_bridge_rejects_reference_customization_before_import(mutation):
    code = f"""
from sqlparse import keywords, lexer, tokens
instance = lexer.Lexer.get_default_instance()
original = keywords.KEYWORDS['BEGIN']
if {mutation!r} == 'add_keywords':
    instance.add_keywords({{'BRIDGEWITNESS': tokens.Keyword}})
else:
    keywords.KEYWORDS['BEGIN'] = tokens.Name
import benchmarks.parsing_bridge as bridge
try:
    try:
        bridge.bridge('BEGIN SELECT 1; SELECT 2; END;')
    except RuntimeError as error:
        assert 'reference lexer configuration is not default' in str(error)
    else:
        raise AssertionError('custom reference configuration was accepted')
finally:
    keywords.KEYWORDS['BEGIN'] = original
    instance.default_initialization()
assert bridge.bridge('SELECT 1;')
"""
    subprocess.run([sys.executable, "-c", code], check=True)


@pytest.mark.parametrize("case", ["unicode", "multi", "malformed", "difficult"])
def test_representative_cases(case):
    result = experiment.compare(experiment.CASES[case])
    assert result["matched"] and result["timable"]
