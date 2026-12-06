"""S2 differentials against independently constructed sqlparse 0.6.1 objects."""

from io import StringIO
from pathlib import Path
from types import SimpleNamespace

import pytest
import sqlparse
from sqlparse import (
    sql as reference_sql,
    tokens as reference_tokens,
    utils as reference_utils,
)
from sqlparse.exceptions import SQLParseError as ReferenceError

from fast_sqlparse import sql, tokens, utils
from fast_sqlparse.exceptions import SQLParseError

FAMILIES = [(sql, tokens, utils), (reference_sql, reference_tokens, reference_utils)]


def test_origin_and_separate_families():
    package = Path(sql.__file__).resolve().parent
    assert package.name == "fast_sqlparse"
    assert Path(tokens.__file__).resolve().parent == package
    assert Path(utils.__file__).resolve().parent == package
    assert sql.Token.__module__ == "fast_sqlparse.sql"
    assert SQLParseError.__module__ == "fast_sqlparse.exceptions"
    assert SQLParseError is not ReferenceError
    assert not isinstance(sql.Token(tokens.Name, "x"), reference_sql.Token)
    assert tokens.Name == reference_tokens.Name  # tuple equality is not identity
    assert tokens.Name is not reference_tokens.Name
    assert type(tokens.Name) is not type(reference_tokens.Name)
    assert sqlparse.__file__ != str(package / "__init__.py")


@pytest.mark.parametrize("_sql,t,_utils", FAMILIES)
def test_hierarchy_aliases_descendants_and_membership(_sql, t, _utils):
    assert t.Token.Token is t.Token
    assert t.Token.String is t.Literal.String is t.String
    assert t.Token.Number is t.Literal.Number is t.Number
    assert t.Whitespace is t.Text.Whitespace
    assert t.Newline.parent is t.Whitespace
    child = t.Keyword.FoundationExample.Child
    assert child is t.Keyword.FoundationExample.Child
    assert child.parent is t.Keyword.FoundationExample
    assert child in t.Keyword and t.Keyword not in child
    assert None not in t.Keyword


def tree_observations(s, t):
    a = s.Token(t.Name, '"db"')
    dot = s.Token(t.Punctuation, ".")
    b = s.Token(t.Name, '"table"')
    ws = s.Token(t.Whitespace, " ")
    keyword = s.Token(t.Keyword, "as")
    ws2 = s.Token(t.Whitespace, " ")
    alias = s.Token(t.Name, "alias")

    class CustomIdentifier(s.NameAliasMixin, s.TokenList):
        pass

    root = CustomIdentifier([a, dot, b, ws, keyword, ws2, alias])
    initial = (root.value, str(root), root.get_real_name(), root.get_alias(),
               root.get_name(), root.get_parent_name())
    navigation = (
        root.token_next_by(m=(t.Keyword, "AS"))[0],
        root.token_next_by(t=t.Name, idx=0)[0],
        root.token_matching(lambda token: token.match(t.Name, '"table"'), 0) is b,
        root.token_not_matching(lambda token: token.ttype is t.Name, 0)[0],
        root.token_prev(4)[0], root.token_next(2)[0],
        root.get_token_at_offset(5) is dot,
    )
    group = root.group_tokens(s.TokenList, 0, 2)
    relationships = (group.parent is root, a.parent is group, a.within(s.TokenList),
                     a.is_child_of(group), a.has_ancestor(root))
    extra = s.Token(t.Name, "!")
    root.insert_after(group, extra)
    root.insert_before(group, s.Token(t.Name, "^"))
    direct = s.Token(t.Name, "direct")
    root.tokens.append(direct)
    direct_state = (direct.parent is None, root.value, str(root))
    output = StringIO()
    root._pprint_tree(f=output)
    return initial, navigation, relationships, direct_state, output.getvalue()


def test_tree_mutation_navigation_identity_and_name_differential():
    assert tree_observations(sql, tokens) == tree_observations(
        reference_sql, reference_tokens
    )


def token_observations(s, t):
    token = s.Token(t.Keyword.DML, "select")
    before = (token.value, token.normalized, token.is_keyword, token.is_whitespace,
              token.match(t.Keyword.DML, "SELECT"), token.match(t.Keyword, "select"),
              token.match(t.Keyword.DML, "^sel", regex=True))
    token.value = "updated"
    return before, token.normalized, list(token.flatten())[0] is token, str(token)


def test_token_constructor_cached_fields_and_match_differential():
    assert token_observations(sql, tokens) == token_observations(
        reference_sql, reference_tokens
    )


def group_extension_observations(s, t):
    first, second, third = (s.Token(t.Name, value) for value in ("a", "b", "c"))
    root = s.TokenList([first, second, third])
    group = root.group_tokens(s.TokenList, 0, 1, include_end=False)
    before = group.value
    same_group = root.group_tokens(s.TokenList, 0, 1, extend=True)
    return (
        group is same_group,
        before,
        group.value,
        str(root),
        root.value,
        second.parent is group,
        third.parent is root,
        list(root.flatten()) == [first, second, third],
    )


def test_group_extend_identity_and_cached_value_differential():
    assert group_extension_observations(sql, tokens) == group_extension_observations(
        reference_sql, reference_tokens
    )


@pytest.mark.parametrize("s,t,u", FAMILIES)
def test_utility_quirks_and_child_first_recursion(s, t, u):
    assert u.remove_quotes(None) is None
    with pytest.raises(IndexError):
        u.remove_quotes("")
    assert u.split_unquoted_newlines("a\r\n'b\nc'\rd") == ["a", "'b\nc'", "d"]
    assert u.split_unquoted_newlines(123) == ["123"]
    token = s.Token(t.Keyword.DML, "select")
    assert u.imt(token, i=s.Token)
    assert u.imt(token, m=(t.Keyword.DML, "SELECT"))
    assert u.imt(token, t=t.Keyword)
    assert not u.imt(None, i=s.Token)
    nested = s.TokenList([s.TokenList([s.TokenList([token])])])
    visited = []

    @u.recurse()
    def visit(node):
        visited.append(node)

    visit(nested)
    assert visited == [nested.tokens[0].tokens[0], nested.tokens[0], nested]
    visited.clear()

    @u.recurse(s.TokenList)
    def visit_excluding(node):
        visited.append(node)

    visit_excluding(nested)
    assert visited == [nested]
    iterator = iter(range(5))
    assert u.consume(iterator, 2) is None
    assert next(iterator) == 2
    u.consume(iterator, None)
    assert list(iterator) == []
    with pytest.raises(ValueError):
        u.consume(iter(range(2)), -1)
    state = SimpleNamespace(offset=1, indent=2)
    with u.offset(state, 3), u.indent(state):
        assert (state.offset, state.indent) == (4, 3)
    assert (state.offset, state.indent) == (1, 2)
    with pytest.raises(RuntimeError), u.offset(state, 3), u.indent(state):
        raise RuntimeError("witness")
    assert (state.offset, state.indent) == (4, 3)
