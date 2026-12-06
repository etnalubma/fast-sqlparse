"""Verify installed split routing and lexer isolation outside the checkout."""

import io

import sqlparse
from probe_native_parsing import public_call, run as check_native_parsing
from sqlparse import keywords as reference_keywords, tokens as reference_tokens

import fast_sqlparse
from fast_sqlparse import keywords, tokens


def main() -> None:
    assert fast_sqlparse._native is not None, "installed extension did not import"

    sql = "SELECT 1; SELECT 2;"
    expected = sqlparse.split(sql)
    assert expected == ["SELECT 1;", "SELECT 2;"]
    assert fast_sqlparse.split(sql) == expected
    assert fast_sqlparse._split_with_backend(sql) == (expected, "native")

    native_tokens = fast_sqlparse._tokenize_native(sql)
    assert [(tuple(kind), text) for kind, text in native_tokens] == [
        (tuple(kind), text) for kind, text in sqlparse.lexer.tokenize(sql)
    ]
    assert all(type(kind) is tokens._TokenType for kind, _ in native_tokens)
    assert fast_sqlparse._split_with_backend(io.StringIO(sql)) == (expected, "owned")
    assert type(fast_sqlparse.parse(sql)[0]) is fast_sqlparse.sql.Statement
    assert type(sqlparse.parse(sql)[0]) is sqlparse.sql.Statement
    assert fast_sqlparse.sql.Statement is not sqlparse.sql.Statement
    assert fast_sqlparse.tokens.Keyword is not sqlparse.tokens.Keyword
    assert (
        fast_sqlparse.exceptions.SQLParseError is not sqlparse.exceptions.SQLParseError
    )

    sql = "BEGIN SELECT 1; SELECT 2; END;"
    default = ["BEGIN SELECT 1; SELECT 2; END;"]
    customized = ["BEGIN SELECT 1;", "SELECT 2;", "END;"]
    original_owned = keywords.KEYWORDS["BEGIN"]
    original_reference = reference_keywords.KEYWORDS["BEGIN"]
    try:
        keywords.KEYWORDS["BEGIN"] = tokens.Name
        assert fast_sqlparse._split_with_backend(sql) == (customized, "owned")
        assert sqlparse.split(sql) == default
        keywords.KEYWORDS["BEGIN"] = original_owned

        reference_keywords.KEYWORDS["BEGIN"] = reference_tokens.Name
        assert sqlparse.split(sql) == customized
        assert fast_sqlparse._split_with_backend(sql) == (default, "native")
    finally:
        keywords.KEYWORDS["BEGIN"] = original_owned
        reference_keywords.KEYWORDS["BEGIN"] = original_reference
    assert fast_sqlparse._split_with_backend(sql) == (default, "native")

    print(f"native parsing routes: {check_native_parsing()}")
    # The two lexer singletons stay independent during active lazy iteration.
    owned_lexer = fast_sqlparse.lexer.Lexer.get_default_instance()
    reference_lexer = sqlparse.lexer.Lexer.get_default_instance()
    owned_lexer.default_initialization()
    reference_lexer.default_initialization()
    try:
        reference_lexer.add_keywords({"ISOLATIONWITNESS": reference_tokens.Keyword})
        actual, route = public_call("parse", "SELECT isolationwitness;")
        assert route["tokens"]["native"] > 0 and route["tokens"]["owned"] == 0
        assert next(t.ttype for t in actual[0].flatten()
                    if t.value == "isolationwitness") is tokens.Name
        stream = fast_sqlparse.parsestream("SELECT 1; SELECT isolationwitness;")
        next(stream)
        owned_lexer.add_keywords({"ISOLATIONWITNESS": tokens.Name.Builtin})
        assert next(t.ttype for t in next(stream).flatten()
                    if t.value == "isolationwitness") is tokens.Name.Builtin
        reference_statement = sqlparse.parse("SELECT isolationwitness;")[0]
        assert next(t.ttype for t in reference_statement.flatten()
                    if t.value == "isolationwitness") is reference_tokens.Keyword
    finally:
        owned_lexer.default_initialization()
        reference_lexer.default_initialization()


if __name__ == "__main__":
    main()
