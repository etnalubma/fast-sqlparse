"""Public native-format routing and supported extension/integration boundaries."""

import io
import sys

import pytest
import sqlparse

import fast_sqlparse
from fast_sqlparse import cli, filters, lexer, tokens
from fast_sqlparse.engine import FilterStack, StatementSplitter, grouping

SQL = "select id from items where id=1;"
OPTIONS = {"reindent": True, "keyword_case": "upper"}


@pytest.fixture
def native_enabled(monkeypatch):
    monkeypatch.setattr(fast_sqlparse, "_NATIVE_FORMAT_ENABLED", True)


def native_spy(monkeypatch):
    calls = []
    original = fast_sqlparse._native.format_simple_select

    def counted(text):
        calls.append(text)
        return original(text)

    monkeypatch.setattr(fast_sqlparse._native, "format_simple_select", counted)
    return calls


def test_public_format_automatically_activates_native(monkeypatch):
    calls = native_spy(monkeypatch)
    assert fast_sqlparse.format(SQL, **OPTIONS) == sqlparse.format(SQL, **OPTIONS)
    assert calls == [SQL]
    assert fast_sqlparse._format_route(SQL, **OPTIONS)["backend"] == "native"


@pytest.mark.parametrize("text", [
    "SELECT id FROM items WHERE id=1",
    "select id+12 as alias_id from items where id=2;",
    "select t.id, t.value+12 as alias_id from app.items t where t.id=2;",
    SQL + "\n" + SQL + "\n" + SQL,
])
def test_accepted_grammar_routes_natively(text, native_enabled):
    assert fast_sqlparse.format(text, **OPTIONS) == sqlparse.format(text, **OPTIONS)
    assert fast_sqlparse._format_route(text, **OPTIONS)["backend"] == "native"


@pytest.mark.parametrize("text", [
    " " + SQL, SQL + "\n", SQL + " ", SQL + "\r\n" + SQL,
    SQL + "\n\n" + SQL, SQL + " " + SQL,
    "select id + 1 from items where id=1;",
    "select id from items where id = 1;",
    "select id alias_id from items where id=1;",
    "select id from items as t where id=1;",
    "select * from items where id=1;",
    "select 1 from items where id=1;",
    "select (id) from items where id=1;",
    "select id from items where id=1 and id=2;",
    'select "id" from items where id=1;',
    "select id /* note */ from items where id=1;",
    "select café from items where id=1;",
])
def test_unsupported_grammar_keeps_owned_output(text, native_enabled):
    assert fast_sqlparse.format(text, **OPTIONS) == sqlparse.format(text, **OPTIONS)
    # Hybrid means a rejecting native probe followed by the owned formatter.
    route = fast_sqlparse._format_route(text, **OPTIONS)
    assert route["backend"] in {"owned", "hybrid"}


@pytest.mark.parametrize("factory,encoding", [
    (lambda: SQL.encode(), None),
    (lambda: io.StringIO(SQL), None),
    (lambda: SQL, "utf-8"),
    (lambda: "select id from items where id=1;\ud800", None),
    (lambda: type("SQLString", (str,), {})(SQL), None),
])
def test_compatibility_inputs_do_not_enter_native(factory, encoding, monkeypatch,
                                                native_enabled):
    calls = native_spy(monkeypatch)
    expected = sqlparse.format(factory(), encoding=encoding, **OPTIONS)
    assert fast_sqlparse.format(factory(), encoding=encoding, **OPTIONS) == expected
    assert calls == []


def test_binary_stream_reference_error_is_preserved(monkeypatch, native_enabled):
    calls = native_spy(monkeypatch)
    with pytest.raises(TypeError) as reference:
        sqlparse.format(io.BytesIO(SQL.encode()), **OPTIONS)
    with pytest.raises(TypeError) as actual:
        fast_sqlparse.format(io.BytesIO(SQL.encode()), **OPTIONS)
    assert actual.value.args == reference.value.args
    assert calls == []


def test_default_lexer_subclass_is_not_bypassed(monkeypatch, native_enabled):
    class CustomLexer(lexer.Lexer):
        def get_tokens(self, text, encoding=None):
            for kind, value in super().get_tokens(text, encoding):
                yield (tokens.Keyword if value == "id" else kind), value

    instance = CustomLexer()
    instance.default_initialization()
    monkeypatch.setattr(lexer.Lexer, "_default_instance", instance)
    calls = native_spy(monkeypatch)
    assert fast_sqlparse.format(SQL, **OPTIONS) == "SELECT ID\nFROM items\nWHERE ID=1;"
    assert calls == []
    assert fast_sqlparse._format_route(SQL, **OPTIONS)["backend"] == "owned"


@pytest.mark.parametrize("attribute", ["get_tokens", "_get_tokens_owned", "is_keyword"])
@pytest.mark.parametrize("on_instance", [True, False])
def test_lexer_callback_customization_is_not_bypassed(attribute, on_instance,
                                                     monkeypatch, native_enabled):
    instance = lexer.Lexer.get_default_instance()
    target = instance if on_instance else lexer.Lexer
    original = getattr(target, attribute)

    def customized(*args, **kwargs):
        result = original(*args, **kwargs)
        if attribute == "is_keyword":
            kind, value = result
            return (tokens.Keyword if value == "id" else kind), value
        return ((tokens.Keyword if value == "id" else kind, value)
                for kind, value in result)

    monkeypatch.setattr(target, attribute, customized)
    calls = native_spy(monkeypatch)
    assert fast_sqlparse.format(SQL, **OPTIONS) == "SELECT ID\nFROM items\nWHERE ID=1;"
    assert calls == []
    assert fast_sqlparse._format_route(SQL, **OPTIONS)["backend"] == "owned"


@pytest.mark.parametrize("component,attribute", [
    (FilterStack, "__init__"), (FilterStack, "run"), (FilterStack, "enable_grouping"),
    (StatementSplitter, "process"), (lexer.Lexer, "get_tokens"),
    (filters.KeywordCaseFilter, "process"), (filters.ReindentFilter, "process"),
    (filters.SerializerUnicode, "process"), (grouping, "group"),
    (grouping, "group_identifier"), (grouping, "_group_with_plan"),
])
def test_custom_pipeline_callbacks_keep_owned_execution(component, attribute,
                                                       monkeypatch, native_enabled):
    original = getattr(component, attribute)
    callbacks = []

    def tracked(*args, **kwargs):
        callbacks.append(True)
        return original(*args, **kwargs)

    replacement = (staticmethod(tracked)
                   if isinstance(vars(component).get(attribute), staticmethod)
                   else tracked)
    monkeypatch.setattr(component, attribute, replacement)
    native_calls = native_spy(monkeypatch)
    assert fast_sqlparse.format(SQL, **OPTIONS) == sqlparse.format(SQL, **OPTIONS)
    assert callbacks
    assert native_calls == []
    assert fast_sqlparse._format_route(SQL, **OPTIONS)["backend"] == "owned"


def test_nonbuiltin_normalized_option_preserves_reference_semantics(native_enabled):
    class LowerCase(str):
        def __eq__(self, other):
            return other == "upper" or super().__eq__(other)

        __hash__ = str.__hash__

    options = {"reindent": True, "keyword_case": LowerCase("lower")}
    assert fast_sqlparse.format(SQL, **options) == sqlparse.format(SQL, **options)
    assert fast_sqlparse._format_route(SQL, **options)["backend"] == "owned"


def test_filter_factory_without_class_methods_keeps_owned_execution(monkeypatch,
                                                                  native_enabled):
    original = filters.ReindentFilter
    calls = []

    def factory(**options):
        calls.append(options)
        return original(**options)

    monkeypatch.setattr(filters, "ReindentFilter", factory)
    assert fast_sqlparse.format(SQL, **OPTIONS) == sqlparse.format(SQL, **OPTIONS)
    assert len(calls) == 1
    assert fast_sqlparse._format_route(SQL, **OPTIONS)["backend"] == "owned"


def test_equivalent_integer_normalization_keeps_native_bundle(native_enabled):
    options = {**OPTIONS, "indent_width": "2", "wrap_after": "0"}
    assert fast_sqlparse.format(SQL, **options) == sqlparse.format(SQL, **options)
    assert fast_sqlparse._format_route(SQL, **options)["backend"] == "native"


@pytest.mark.parametrize("extra", [{"strip_comments": 0}, {"indent_tabs": False},
                                   {"unused_option": None}])
def test_noncanonical_normalized_bundles_remain_owned(extra, native_enabled):
    options = {**OPTIONS, **extra}
    assert fast_sqlparse.format(SQL, **options) == sqlparse.format(SQL, **options)
    assert fast_sqlparse._format_route(SQL, **options)["backend"] == "owned"


def test_cli_decodes_then_dispatches_the_formatting_bundle(tmp_path, monkeypatch,
                                                         native_enabled):
    source = tmp_path / "query.sql"
    target = tmp_path / "formatted.sql"
    source.write_text(SQL)
    calls = native_spy(monkeypatch)
    assert cli.main([str(source), "-o", str(target), "-r", "-k", "upper"]) == 0
    assert target.read_text() == sqlparse.format(SQL, **OPTIONS)
    assert source.read_text() == SQL
    assert calls == [SQL]


def test_cli_stdin_bundle_dispatches_natively(monkeypatch, capsys, native_enabled):
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(SQL.encode())))
    calls = native_spy(monkeypatch)
    assert cli.main(["-", "-r", "-k", "upper"]) == 0
    assert capsys.readouterr().out == sqlparse.format(SQL, **OPTIONS)
    assert calls == [SQL]


def test_hook_style_multiple_inplace_files_preserve_behavior(tmp_path, monkeypatch,
                                                           native_enabled):
    paths = [tmp_path / name for name in ("first.sql", "second.sql")]
    for path in paths:
        path.write_text(SQL)
    calls = native_spy(monkeypatch)
    assert cli.main(["--in-place", "--reindent", "--keywords", "upper",
                     *map(str, paths)]) == 0
    assert calls == [SQL, SQL]
    assert all(path.read_text() == sqlparse.format(SQL, **OPTIONS) for path in paths)


def test_default_hook_arguments_keep_owned_keyword_case(tmp_path, monkeypatch,
                                                      native_enabled):
    path = tmp_path / "query.sql"
    path.write_text(SQL)
    calls = native_spy(monkeypatch)
    assert cli.main(["--in-place", "--reindent", str(path)]) == 0
    assert path.read_text() == sqlparse.format(SQL, reindent=True)
    assert calls == []


def test_native_cli_failure_does_not_truncate_files(tmp_path, monkeypatch,
                                                  native_enabled):
    source = tmp_path / "query.sql"
    target = tmp_path / "formatted.sql"
    source.write_text(SQL)
    target.write_text("existing output")

    def fail(_text):
        raise RuntimeError("native formatter failure")

    monkeypatch.setattr(fast_sqlparse._native, "format_simple_select", fail)
    with pytest.raises(RuntimeError, match="native formatter failure"):
        cli.main([str(source), "-o", str(target), "-r", "-k", "upper"])
    assert target.read_text() == "existing output"
    assert source.read_text() == SQL
