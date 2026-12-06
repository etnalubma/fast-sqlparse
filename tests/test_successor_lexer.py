"""Owned lexer comparisons against separately configured sqlparse 0.6.1."""

import sys
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
from io import BytesIO, StringIO
from pathlib import Path

import pytest
import sqlparse.lexer as upstream_lexer
from sqlparse import keywords as ref_keywords, lexer as ref_lexer, tokens as ref_tokens

import fast_sqlparse
import fast_sqlparse.exceptions as owned_exceptions
import fast_sqlparse.sql as owned_sql
import fast_sqlparse.utils as owned_utils
from fast_sqlparse import keywords, lexer, tokens


def assert_owned_origin(module, package_root):
    origin = Path(module.__file__).resolve()
    assert origin.is_relative_to(package_root)


def signature(pairs, family):
    result = []
    for kind, text in pairs:
        assert type(kind) is family._TokenType
        result.append((tuple(kind), text))
    return result


def initialized(module):
    instance = module.Lexer()
    instance.default_initialization()
    return instance


def test_owned_origins_and_token_identity():
    package = Path(fast_sqlparse.__file__).resolve().parent
    for module in (
        owned_exceptions,
        keywords,
        lexer,
        owned_sql,
        tokens,
        owned_utils,
    ):
        assert_owned_origin(module, package)
    assert lexer.Lexer.__module__ == "fast_sqlparse.lexer"
    assert lexer.Lexer is not ref_lexer.Lexer
    assert lexer.tokenize.__module__ == "fast_sqlparse.lexer"
    assert owned_sql.Token.__module__ == "fast_sqlparse.sql"
    assert tokens._TokenType.__module__ == "fast_sqlparse.tokens"
    assert owned_exceptions.SQLParseError.__module__ == "fast_sqlparse.exceptions"
    assert owned_utils.imt.__module__ == "fast_sqlparse.utils"
    assert keywords.KEYWORDS is not ref_keywords.KEYWORDS
    assert tokens.Keyword.DML == ref_tokens.Keyword.DML
    assert tokens.Keyword.DML is not ref_tokens.Keyword.DML
    assert next(lexer.tokenize("SELECT"))[0] is tokens.Keyword.DML
    assert next(ref_lexer.tokenize("SELECT"))[0] is ref_tokens.Keyword.DML


def test_owned_origin_guard_rejects_upstream_import_redirection(monkeypatch):
    package = Path(fast_sqlparse.__file__).resolve().parent
    with monkeypatch.context() as patch:
        patch.setitem(sys.modules, "fast_sqlparse.lexer", upstream_lexer)
        redirected_lexer_import = import_module("fast_sqlparse.lexer")
    assert redirected_lexer_import is upstream_lexer
    with pytest.raises(AssertionError):
        assert_owned_origin(redirected_lexer_import, package)


@pytest.mark.parametrize(
    "factory,encoding",
    [
        (lambda: "SELECT '🙂'; /* hi */ $$x$$", None),
        (lambda: "SELECT \ud800;", None),
        (lambda: b"SELECT \xc3\xa9", None),
        (lambda: b"SELECT \xe9", None),
        (lambda: b"SELECT \xe9", "latin-1"),
        (lambda: b"SELECT \xff", "utf-8"),
        (lambda: b"SELECT 1", "no-such-encoding"),
        (lambda: 123, None),
        (lambda: BytesIO(b"SELECT 1"), None),
        (lambda: StringIO("skipped SELECT 1"), None),
    ],
)
def test_inputs_and_lazy_errors(factory, encoding):
    own_input, ref_input = factory(), factory()
    if isinstance(own_input, StringIO):
        own_input.seek(8)
        ref_input.seek(8)
    own = initialized(lexer).get_tokens(own_input, encoding)
    ref = initialized(ref_lexer).get_tokens(ref_input, encoding)
    if isinstance(own_input, (StringIO, BytesIO)):
        assert own_input.tell() == ref_input.tell()
    outcomes = []
    for stream, family in ((own, tokens), (ref, ref_tokens)):
        try:
            outcomes.append(("ok", signature(stream, family)))
        except Exception as exc:
            outcomes.append((type(exc), str(exc)))
    assert outcomes[0] == outcomes[1]
    if isinstance(own_input, (StringIO, BytesIO)):
        assert own_input.tell() == ref_input.tell()


def test_configuration_order_mutation_and_restoration():
    instances = [(initialized(lexer), keywords, tokens),
                 (initialized(ref_lexer), ref_keywords, ref_tokens)]
    observations = []
    for instance, kw, family in instances:
        initial = signature(instance.get_tokens("SELECT sample;"), family)
        instance.clear()
        empty = signature(instance.get_tokens("abc"), family)
        instance.set_SQL_REGEX([(r"a", family.Name),
                                (r"[a-z]+", kw.PROCESS_AS_KEYWORD)])
        first = {"BC": family.Keyword}
        instance.add_keywords(first)
        instance.add_keywords({"BC": family.Name})
        before = signature(instance.get_tokens("abc"), family)
        first["BC"] = family.Literal
        after = signature(instance.get_tokens("abc"), family)
        direct = instance.is_keyword("bc")
        assert direct[0] is family.Literal
        instance.default_initialization()
        restored = signature(instance.get_tokens("SELECT sample;"), family)
        observations.append((initial, empty, before, after, restored))
    assert observations[0] == observations[1]
    initial, empty, before, after, restored = observations[0]
    assert initial == restored
    assert len(empty) == 3
    assert before != after


def test_singletons_isolate_mutations_and_split_uses_owned_state():
    own = lexer.Lexer.get_default_instance()
    reference = ref_lexer.Lexer.get_default_instance()
    own.default_initialization()
    reference.default_initialization()
    sql = "SELECT 1; SELECT 2;"
    try:
        expected, route = fast_sqlparse._split_with_backend(sql)
        assert route == "native"
        own.clear()
        assert signature(lexer.tokenize("SELECT"), tokens) != signature(
            ref_lexer.tokenize("SELECT"), ref_tokens
        )
        assert fast_sqlparse._split_with_backend(sql)[1] == "owned"
        own.default_initialization()
        original_owned = keywords.KEYWORDS_COMMON["SELECT"]
        keywords.KEYWORDS_COMMON["SELECT"] = tokens.Name
        try:
            assert next(lexer.tokenize("SELECT"))[0] is tokens.Name
            assert next(ref_lexer.tokenize("SELECT"))[0] is ref_tokens.Keyword.DML
            assert fast_sqlparse._split_with_backend(sql) == (expected, "owned")
        finally:
            keywords.KEYWORDS_COMMON["SELECT"] = original_owned
        original_reference = ref_keywords.KEYWORDS_COMMON["SELECT"]
        ref_keywords.KEYWORDS_COMMON["SELECT"] = ref_tokens.Name
        try:
            assert next(lexer.tokenize("SELECT"))[0] is tokens.Keyword.DML
            assert next(ref_lexer.tokenize("SELECT"))[0] is ref_tokens.Name
            assert fast_sqlparse._split_with_backend(sql)[1] == "native"
        finally:
            ref_keywords.KEYWORDS_COMMON["SELECT"] = original_reference
        assert fast_sqlparse._split_with_backend(sql) == (expected, "native")
        reference.clear()
        assert signature(lexer.tokenize("SELECT"), tokens) != signature(
            ref_lexer.tokenize("SELECT"), ref_tokens
        )
        assert fast_sqlparse._split_with_backend(sql)[1] == "native"
        reference.default_initialization()
        additions = {"S3CUSTOM": ref_tokens.Keyword}
        reference.add_keywords(additions)
        assert fast_sqlparse._split_with_backend(sql)[1] == "native"
        additions["S3CUSTOM"] = ref_tokens.Name
        assert fast_sqlparse._split_with_backend(sql)[1] == "native"
    finally:
        own.default_initialization()
        reference.default_initialization()
    assert fast_sqlparse._split_with_backend(sql) == (expected, "native")


def test_repeated_and_concurrent_stable_configuration():
    own = initialized(lexer)
    reference = initialized(ref_lexer)
    inputs = ["select $x$a$x$; /* hi */", "café\n", "select \ud800"] * 32
    expected = [signature(reference.get_tokens(sql), ref_tokens) for sql in inputs]
    with ThreadPoolExecutor(max_workers=8) as pool:
        observed = list(
            pool.map(lambda sql: signature(own.get_tokens(sql), tokens), inputs)
        )
    assert observed == expected
    assert [signature(own.get_tokens(sql), tokens) for sql in inputs] == expected
