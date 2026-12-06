"""Public split ownership transition and canonical token-family checks."""

import sqlparse
from sqlparse import keywords as reference_keywords, tokens as reference_tokens

import fast_sqlparse
from fast_sqlparse import keywords, tokens


def test_public_split_isolates_both_lexer_families_and_restores_native():
    sql = "BEGIN SELECT 1; SELECT 2; END;"
    whole = ["BEGIN SELECT 1; SELECT 2; END;"]
    separated = ["BEGIN SELECT 1;", "SELECT 2;", "END;"]
    owned_original = keywords.KEYWORDS["BEGIN"]
    reference_original = reference_keywords.KEYWORDS["BEGIN"]
    try:
        assert fast_sqlparse._split_with_backend(sql) == (whole, "native")
        reference_keywords.KEYWORDS["BEGIN"] = reference_tokens.Name
        assert sqlparse.split(sql) == separated
        assert fast_sqlparse._split_with_backend(sql) == (whole, "native")
        reference_keywords.KEYWORDS["BEGIN"] = reference_original

        keywords.KEYWORDS["BEGIN"] = tokens.Name
        assert fast_sqlparse._split_with_backend(sql) == (separated, "owned")
        assert sqlparse.split(sql) == whole
    finally:
        keywords.KEYWORDS["BEGIN"] = owned_original
        reference_keywords.KEYWORDS["BEGIN"] = reference_original
    assert fast_sqlparse._split_with_backend(sql) == (whole, "native")


def test_native_token_types_are_canonical_owned_family_members():
    sql = (
        "SELECT 1, .5, 0xFF, :x, INT, *, +, =, :=, foo, \"bar\", 'text', "
        "$tag$x$tag$;\n--+ hint\n-- normal\n/*+ hint */ /* regular */\n"
        "CREATE GRANT WITH BEGIN ASC AT TIME ZONE 'UTC'; \\command 🙂"
    )
    expected_kinds = {
        "Whitespace", "Newline", "CommentSingle", "CommentSingleHint",
        "CommentMultiline", "CommentMultilineHint", "StringSingle", "StringSymbol",
        "Literal", "Placeholder", "Command", "Name", "NameBuiltin", "NumberInteger",
        "NumberFloat", "NumberHex", "Punctuation", "Assignment", "Wildcard",
        "Operator", "Comparison", "Keyword", "KeywordDML", "KeywordDDL",
        "KeywordDCL", "KeywordCTE", "KeywordOrder", "KeywordTzCast", "Error",
    }
    assert {kind for kind, _ in fast_sqlparse._native.tokenize(sql)} == expected_kinds
    actual = fast_sqlparse._tokenize_native(sql)
    expected = list(sqlparse.lexer.tokenize(sql))
    assert [(tuple(kind), value) for kind, value in actual] == [
        (tuple(kind), value) for kind, value in expected
    ]
    for kind, _ in actual:
        assert type(kind) is tokens._TokenType
        current = tokens.Token
        for part in kind:
            child = getattr(current, part)
            assert child.parent is current
            assert child in current
            current = child
        assert kind is current
    assert tokens.String is tokens.Literal.String
    assert tokens.Number is tokens.Literal.Number
    assert tokens.DML is tokens.Keyword.DML
    assert tokens.Keyword is not reference_tokens.Keyword
