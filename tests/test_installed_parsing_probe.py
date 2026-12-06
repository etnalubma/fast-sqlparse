"""Installed probes must distinguish execution from compatible owned results."""

import pytest

import fast_sqlparse
from scripts import probe_native_parsing as probe


def test_probe_observes_public_calls_and_lazy_native_to_owned_transition():
    report = probe.run()
    assert report["default"]["parse"]["tokens"]["native"] > 0
    assert report["default"]["parsestream"]["tokens"]["owned"] == 0
    assert report["lazy_change"]["token_types"] == [("Name",), ("Keyword",)]
    assert report["lazy_change"]["route"]["tokens"]["owned"] > 0
    assert all(item["backend"] == "owned" for item in report["owned"].values())
    assert report["grouping_kernel"]["calls"] == {
        "native": 3, "owned_fallback": 0
    }
    from fast_sqlparse.engine import grouping

    assert (report["grouping_kernel"]["default_enabled"]
            is grouping._NATIVE_GROUP_CLUSTER_ENABLED)


def test_probe_rejects_correct_output_with_native_dispatch_disabled(monkeypatch):
    monkeypatch.setattr(fast_sqlparse, "_NATIVE_PARSE_ENABLED", False)
    with pytest.raises(AssertionError, match="bypassed native token delivery"):
        probe.public_call("parse", "SELECT 1;")


def test_probe_restores_observer_and_configuration_on_failure(monkeypatch):
    original = fast_sqlparse._native_token_stream

    current = fast_sqlparse.lexer.Lexer.get_default_instance()
    add_keywords = current.add_keywords

    def fail(keywords):
        add_keywords(keywords)
        if "BRIDGEWITNESS" in keywords:
            raise RuntimeError("failed after lexer customization")

    monkeypatch.setattr(current, "add_keywords", fail)
    with pytest.raises(RuntimeError, match="lexer customization"):
        probe.check_lazy_change()
    assert fast_sqlparse._native_token_stream is original
    assert fast_sqlparse._default_configuration()


def test_installed_kernel_probe_restores_dispatch_after_native_error(monkeypatch):
    from fast_sqlparse.engine import grouping

    setting = grouping._NATIVE_GROUP_CLUSTER_ENABLED
    def unexpected(*_args):
        raise RuntimeError("failed experimental grouping")

    monkeypatch.setattr(fast_sqlparse._native, "group_cluster_candidate", unexpected)
    with pytest.raises(RuntimeError, match="failed experimental grouping"):
        probe.check_grouping_kernel()
    assert fast_sqlparse._native.group_cluster_candidate is unexpected
    assert grouping._NATIVE_GROUP_CLUSTER_ENABLED is setting
