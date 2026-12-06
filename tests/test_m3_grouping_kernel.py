"""Exact complete-call and retained-object witnesses for the native cluster."""

import pytest
import sqlparse
from sqlparse.engine import grouping as reference_grouping
from sqlparse.engine.filter_stack import FilterStack as ReferenceStack
from test_successor_grouping import DIRECT_PASS_CASES

import fast_sqlparse as fast
from benchmarks.m3_c_grouping import GROUPING_PASSES
from benchmarks.tree_comparison import check_parent_links, tree_shape
from benchmarks.verification import generated_cases
from fast_sqlparse import sql, tokens
from fast_sqlparse.engine import FilterStack, grouping


@pytest.fixture(autouse=True)
def defaults(monkeypatch):
    current = fast.lexer.Lexer.get_default_instance()
    current.default_initialization()
    monkeypatch.setattr(grouping, "_NATIVE_GROUP_CLUSTER_ENABLED", True)
    yield
    current.default_initialization()


def native(statement, selection=None):
    return fast._native.group_cluster_candidate(
        statement, sql, tokens, fast.exceptions.SQLParseError, selection
    )


@pytest.mark.parametrize("index", range(10, 24))
def test_individual_cluster_pass_preserves_leaves_navigation_and_mutation(index):
    name = GROUPING_PASSES[index]
    sample, prerequisites, _expected_group = DIRECT_PASS_CASES[name]
    actual = next(FilterStack().run(sample))
    expected = next(ReferenceStack().run(sample))
    leaves = tuple(actual.flatten())
    for prerequisite in prerequisites:
        getattr(grouping, prerequisite)(actual)
        getattr(reference_grouping, prerequisite)(expected)
    getattr(reference_grouping, name)(expected)
    assert native(actual, index)
    assert tree_shape(actual) == tree_shape(expected)
    assert tuple(actual.flatten()) == leaves
    check_parent_links(actual)
    first = leaves[0]
    assert actual.get_token_at_offset(0) is first
    first.value = "MUTATED"
    next(expected.flatten()).value = "MUTATED"
    assert str(actual) == str(expected)
    first.parent.insert_after(first, sql.Token(tokens.Name, "inserted"))
    reference_leaf = next(expected.flatten())
    reference_leaf.parent.insert_after(
        reference_leaf, sqlparse.sql.Token(sqlparse.tokens.Name, "inserted")
    )
    assert tree_shape(actual) == tree_shape(expected)


@pytest.mark.parametrize("text", [
    "SELECT a, b FROM t WHERE x = 1;",
    "SELECT t.a + 1 AS x, t.b * 2 AS y FROM t ORDER BY t.a DESC;",
    "SELECT café, '🐙;漢字', x::text FROM 表; SELECT DATE '2020-01-01';",
    "SELECT f(x), (a + b), CASE WHEN a > 1 THEN b ELSE c END FROM t;",
    "SELECT a /* x */, b -- tail\nFROM t;",
    "SELECT a->>'x', t., arr[1], interval '1' day FROM t;",
    "x := 1; SELECT y AT TIME ZONE 'UTC';",
    "select (a from t;",
    "SELECT p0, p1, p2, p3, p4, x := := a b c d;",
])
def test_public_cluster_matches_reference_recursive_objects(text, monkeypatch):
    original = fast._native.group_cluster_candidate
    routes = []

    def capture(*args):
        used = original(*args)
        routes.append(used)
        return used

    monkeypatch.setattr(fast._native, "group_cluster_candidate", capture)
    actual = fast.parse(text)
    expected = sqlparse.parse(text)
    assert [tree_shape(item) for item in actual] == [
        tree_shape(item) for item in expected
    ]
    assert routes and all(routes)
    for statement in actual:
        check_parent_links(statement)


def test_unsupported_subclass_is_rejected_before_any_mutation():
    class CustomToken(sql.Token):
        pass

    leaf = CustomToken(tokens.Name, "custom")
    statement = sql.Statement([sql.Token(tokens.Name, "a"), leaf])
    before = tree_shape(statement)
    assert native(statement) is False
    assert tree_shape(statement) == before
    assert statement.tokens[1] is leaf and leaf.parent is statement


def test_changed_limits_bypass_kernel_and_keep_owned_error(monkeypatch):
    def unexpected(*args):
        raise AssertionError("changed limits must stay owned")

    monkeypatch.setattr(fast._native, "group_cluster_candidate", unexpected)
    monkeypatch.setattr(grouping, "MAX_GROUPING_TOKENS", 0)
    with pytest.raises(fast.exceptions.SQLParseError, match="Maximum number of tokens"):
        fast.parse("SELECT (a);")


@pytest.mark.parametrize("name,value", [
    ("MAX_GROUPING_DEPTH", 100.0), ("MAX_GROUPING_TOKENS", 10000.0),
    ("MAX_GROUPING_DEPTH", None), ("MAX_GROUPING_TOKENS", None),
])
def test_nondefault_limit_configuration_stays_owned(monkeypatch, name, value):
    def unexpected(*_args):
        raise AssertionError("nondefault limits must stay owned")

    monkeypatch.setattr(fast._native, "group_cluster_candidate", unexpected)
    monkeypatch.setattr(grouping, name, value)
    text = "SELECT a.b;"
    assert tree_shape(fast.parse(text)[0]) == tree_shape(sqlparse.parse(text)[0])


def test_native_cluster_errors_propagate(monkeypatch):
    def unexpected(*args):
        raise RuntimeError("unexpected grouping failure")

    monkeypatch.setattr(fast._native, "group_cluster_candidate", unexpected)
    with pytest.raises(RuntimeError, match="unexpected grouping failure"):
        fast.parse("SELECT a;")


def test_parsestream_observes_kernel_on_each_statement(monkeypatch):
    original = fast._native.group_cluster_candidate
    routes = []

    def capture(*args):
        used = original(*args)
        routes.append(used)
        return used

    monkeypatch.setattr(fast._native, "group_cluster_candidate", capture)
    text = "SELECT t.a + 1 AS x; SELECT café, f(b) FROM 表;"
    actual = fast.parsestream(text)
    assert routes == []
    for statement, expected in zip(actual, sqlparse.parsestream(text), strict=True):
        assert tree_shape(statement) == tree_shape(expected)
        check_parent_links(statement)
    assert routes == [True, True]


@pytest.mark.parametrize(
    "customization", ["pass", "predicate", "constructor", "marker", "token_type"]
)
def test_customized_grouping_stays_owned_before_native_mutation(
    monkeypatch, customization
):
    def unexpected(*_args):
        raise AssertionError("customized grouping must stay owned")

    monkeypatch.setattr(fast._native, "group_cluster_candidate", unexpected)
    seen = []
    if customization == "pass":
        original = grouping.group_identifier

        def custom(statement):
            seen.append(statement)
            return original(statement)

        monkeypatch.setattr(grouping, "group_identifier", custom)
    elif customization == "predicate":
        original = sql.Token.match

        def custom(self, *args, **kwargs):
            seen.append(self)
            return original(self, *args, **kwargs)

        monkeypatch.setattr(sql.Token, "match", custom)
    elif customization == "constructor":
        original = sql.Identifier.__init__

        def custom(self, *args, **kwargs):
            seen.append(self)
            original(self, *args, **kwargs)

        monkeypatch.setattr(sql.Identifier, "__init__", custom)
    elif customization == "token_type":
        original = tokens._TokenType.__contains__

        def custom(self, value):
            seen.append(value)
            return original(self, value)

        monkeypatch.setattr(tokens._TokenType, "__contains__", custom)
    else:
        monkeypatch.setattr(sql.TypedLiteral, "M_EXTEND", (tokens.Keyword, "FROM"))
        monkeypatch.setattr(sqlparse.sql.TypedLiteral, "M_EXTEND",
                            (sqlparse.tokens.Keyword, "FROM"))
    text = "SELECT a.b, TIMESTAMP '2020-01-01' FROM t;"
    actual = fast.parse(text)[0]
    check_parent_links(actual)
    assert tree_shape(actual) == tree_shape(sqlparse.parse(text)[0])
    if customization != "marker":
        assert seen


def test_public_direct_pass_does_not_dispatch_native(monkeypatch):
    def unexpected(*_args):
        raise AssertionError("public direct passes remain owned")

    monkeypatch.setattr(fast._native, "group_cluster_candidate", unexpected)
    statement = next(FilterStack().run("a.b"))
    grouping.group_period(statement)
    assert isinstance(statement.tokens[0], sql.Identifier)
    check_parent_links(statement)


def test_copyreg_slot_cache_does_not_disable_public_kernel(monkeypatch):
    import copy

    copy.deepcopy(fast.parse("SELECT a.b;"))
    original = fast._native.group_cluster_candidate
    calls = []

    def capture(*args):
        used = original(*args)
        calls.append(used)
        return used

    monkeypatch.setattr(fast._native, "group_cluster_candidate", capture)
    actual = fast.parse("SELECT a.b;")
    assert calls == [True]
    assert tree_shape(actual[0]) == tree_shape(sqlparse.parse("SELECT a.b;")[0])


@pytest.mark.parametrize("family,member,text", [
    ("Operator", "Comparison", "SELECT a = 1;"),
    ("String", "Single", "SELECT t.'value';"),
])
def test_rebound_token_type_members_keep_owned_predicates(
    monkeypatch, family, member, text
):
    def unexpected(*_args):
        raise AssertionError("rebound token-type members must stay owned")

    monkeypatch.setattr(fast._native, "group_cluster_candidate", unexpected)
    for package in (fast, sqlparse):
        owner = getattr(package.tokens, family)
        monkeypatch.setattr(owner, member, owner.Custom)
    actual, expected = fast.parse(text)[0], sqlparse.parse(text)[0]
    assert tree_shape(actual) == tree_shape(expected)
    check_parent_links(actual)


def test_aliasing_and_noncanonical_type_use_owned_boundary_without_mutation():
    leaf = sql.Token(tokens.Name, "x")
    statement = sql.Statement([leaf, leaf])
    assert native(statement) is False
    assert statement.tokens[0] is statement.tokens[1] is leaf
    leaf.ttype = tuple(tokens.Name)
    statement = sql.Statement([leaf])
    assert native(statement) is False
    assert statement.tokens == [leaf]


def test_dynamic_number_descendant_retains_ordering_contract():
    actual = sql.Statement([
        sql.Token(tokens.Number.Custom, "2"), sql.Token(tokens.Whitespace, " "),
        sql.Token(tokens.Keyword.Order, "DESC"),
    ])
    expected = sqlparse.sql.Statement([
        sqlparse.sql.Token(sqlparse.tokens.Number.Custom, "2"),
        sqlparse.sql.Token(sqlparse.tokens.Whitespace, " "),
        sqlparse.sql.Token(sqlparse.tokens.Keyword.Order, "DESC"),
    ])
    reference_grouping.group_order(expected)
    assert native(actual, 13)
    assert tree_shape(actual) == tree_shape(expected)


@pytest.mark.parametrize("descendants", [("Custom",), ("Custom", "Nested")])
def test_ordering_descendants_keep_reference_hierarchical_membership(descendants):
    def statement(package):
        kind = package.tokens.Keyword.Order
        for name in descendants:
            kind = getattr(kind, name)
        return package.sql.Statement([
            package.sql.Token(package.tokens.Number.Integer, "2"),
            package.sql.Token(package.tokens.Whitespace, " "),
            package.sql.Token(kind, "DESC"),
        ])

    actual, expected = statement(fast), statement(sqlparse)
    leaves = tuple(actual.flatten())
    reference_grouping.group_order(expected)
    assert native(actual, 13)
    assert tree_shape(actual) == tree_shape(expected)
    assert tuple(actual.flatten()) == leaves
    check_parent_links(actual)


def test_public_kernel_keeps_custom_ordering_keyword_contract(monkeypatch):
    reference = sqlparse.lexer.Lexer.get_default_instance()
    reference.default_initialization()
    current = fast.lexer.Lexer.get_default_instance()
    current.default_initialization()
    original = fast._native.group_cluster_candidate
    routes = []

    def capture(*args):
        used = original(*args)
        routes.append(used)
        return used

    try:
        monkeypatch.setattr(fast._native, "group_cluster_candidate", capture)
        fast.lexer.Lexer.get_default_instance().add_keywords({
            "SORTME": tokens.Keyword.Order.Custom,
        })
        reference.add_keywords({"SORTME": sqlparse.tokens.Keyword.Order.Custom})
        actual = fast.parse("SELECT 2 SORTME;")[0]
        expected = sqlparse.parse("SELECT 2 SORTME;")[0]
        assert tree_shape(actual) == tree_shape(expected)
        check_parent_links(actual)
        assert routes and all(routes)
    finally:
        current.default_initialization()
        reference.default_initialization()


def test_flat_operation_limit_error_matches_reference():
    text = "SELECT " + " + ".join("a" for _ in range(120)) + ";"
    with pytest.raises(sqlparse.exceptions.SQLParseError) as expected:
        sqlparse.parse(text)
    with pytest.raises(fast.exceptions.SQLParseError) as actual:
        fast.parse(text)
    assert str(actual.value) == str(expected.value)


def test_lazy_keyword_change_keeps_reference_lookahead():
    reference = sqlparse.lexer.Lexer.get_default_instance()
    current = fast.lexer.Lexer.get_default_instance()
    reference.default_initialization()
    text = "SELECT 1; clusterwitness clusterwitness;"
    try:
        expected = sqlparse.parsestream(text)
        actual = fast.parsestream(text)
        assert tree_shape(next(actual)) == tree_shape(next(expected))
        current.add_keywords({"CLUSTERWITNESS": tokens.Keyword})
        reference.add_keywords({"CLUSTERWITNESS": sqlparse.tokens.Keyword})
        statement = next(actual)
        assert tree_shape(statement) == tree_shape(next(expected))
        kinds = [tuple(token.ttype) for token in statement.flatten()
                 if token.value == "clusterwitness"]
        assert kinds == [("Name",), ("Keyword",)]
    finally:
        current.default_initialization()
        reference.default_initialization()


def test_extended_group_keeps_cached_normalization():
    actual = next(FilterStack().run("a.b AS c"))
    expected = next(ReferenceStack().run("a.b AS c"))
    reference_grouping.group_period(expected)
    assert native(actual, 10)
    retained = actual.tokens[0]
    reference_retained = expected.tokens[0]
    reference_grouping.group_as(expected)
    assert native(actual, 19)
    assert actual.tokens[0] is retained
    assert expected.tokens[0] is reference_retained
    assert retained.value == reference_retained.value == "a.b AS c"
    assert retained.normalized == reference_retained.normalized == "a.b"


@pytest.mark.parametrize("text", [b"SELECT '\xff' AS x;", "SELECT '\ud800' AS x;"])
def test_compatibility_inputs_keep_reference_trees(text):
    assert [tree_shape(item) for item in fast.parse(text)] == [
        tree_shape(item) for item in sqlparse.parse(text)
    ]


def test_dotted_token_component_is_not_a_canonical_placeholder():
    actual = sql.Statement([
        sql.Token(getattr(tokens.Token, "Name.Placeholder"), "x"),
        sql.Token(tokens.Operator.Comparison, "="),
        sql.Token(tokens.Number.Integer, "1"),
    ])
    expected = sqlparse.sql.Statement([
        sqlparse.sql.Token(getattr(sqlparse.tokens.Token, "Name.Placeholder"), "x"),
        sqlparse.sql.Token(sqlparse.tokens.Operator.Comparison, "="),
        sqlparse.sql.Token(sqlparse.tokens.Number.Integer, "1"),
    ])
    reference_grouping.group_comparison(expected)
    assert native(actual, 18)
    assert tree_shape(actual) == tree_shape(expected)


def test_surrogate_token_component_falls_back_before_mutation():
    leaf = sql.Token(getattr(tokens.Number, "\ud800"), "2")
    actual = sql.Statement([leaf, sql.Token(tokens.Keyword.Order, "DESC")])
    before = tree_shape(actual)
    assert native(actual, 13) is False
    assert tree_shape(actual) == before
    assert actual.tokens[0] is leaf and leaf.parent is actual


def test_nonboolean_cached_flags_fall_back_without_coercion():
    leaf = sql.Token(tokens.Name, "x")
    leaf.is_whitespace = 1
    statement = sql.Statement([leaf])
    assert native(statement) is False
    assert statement.tokens == [leaf] and leaf.parent is statement


@pytest.mark.parametrize("index,sample,prerequisites", [
    (10, ":value.field", ()),
    (11, ":value[1]", ("group_brackets",)),
    (12, ":value", ()),
])
def test_placeholder_name_predicates_keep_reference_tuple_membership(
    index, sample, prerequisites
):
    actual = next(FilterStack().run(sample))
    expected = next(ReferenceStack().run(sample))
    assert actual.tokens[0].ttype is tokens.Name.Placeholder
    for prerequisite in prerequisites:
        getattr(grouping, prerequisite)(actual)
        getattr(reference_grouping, prerequisite)(expected)
    getattr(reference_grouping, GROUPING_PASSES[index])(expected)
    assert native(actual, index)
    assert tree_shape(actual) == tree_shape(expected)
    assert actual.tokens[0].ttype is tokens.Name.Placeholder


def test_identifier_pass_does_not_promote_arbitrary_name_descendants():
    actual = sql.Statement([sql.Token(tokens.Name.Custom, "custom")])
    expected = sqlparse.sql.Statement([
        sqlparse.sql.Token(sqlparse.tokens.Name.Custom, "custom")
    ])
    reference_grouping.group_identifier(expected)
    assert native(actual, 12)
    assert tree_shape(actual) == tree_shape(expected)
    assert actual.tokens[0].ttype is tokens.Name.Custom


def test_assignment_snapshot_reverse_slice_preserves_reference_quirk():
    def statement(package):
        children = [package.sql.Token(package.tokens.Name, f"p{index}")
                    for index in range(10)]
        for kind, value in (
            (package.tokens.Name, "x"),
            (package.tokens.Assignment, ":="),
            (package.tokens.Assignment, ":="),
            *((package.tokens.Name, value) for value in ("a", "b", "c", "d")),
            (package.tokens.Punctuation, ";"),
        ):
            children.append(package.sql.Token(kind, value))
        return package.sql.Statement(children)

    actual = statement(fast)
    expected = statement(sqlparse)
    leaves = tuple(actual.flatten())
    reference_grouping.group_assignment(expected)
    assert native(actual, 21)
    assert tree_shape(actual) == tree_shape(expected)
    assert tuple(actual.flatten()) == leaves


def test_shared_child_list_storage_falls_back_before_mutation():
    left, right = sql.Identifier([]), sql.Identifier([])
    shared = []
    left.tokens = right.tokens = shared
    statement = sql.Statement([left, right])
    assert native(statement) is False
    assert left.tokens is right.tokens is shared
    assert not shared
    assert statement.tokens == [left, right]


def test_nonplain_string_values_fall_back_without_callbacks():
    class CustomString(str):
        def __add__(self, _other):
            raise AssertionError("must not invoke custom value callbacks")

    identifier = sql.Identifier([sql.Token(tokens.Name, "x")])
    identifier.value = CustomString("x")
    statement = sql.Statement([identifier])
    assert native(statement) is False
    assert statement.tokens == [identifier]


def test_nonlist_child_storage_falls_back_before_mutation():
    leaf = sql.Token(tokens.Name, "x")
    statement = sql.Statement([leaf])
    children = (leaf,)
    statement.tokens = children
    assert native(statement) is False
    assert statement.tokens is children and leaf.parent is statement


@pytest.mark.parametrize("case", generated_cases(), ids=lambda case: case.id)
def test_cluster_reuses_existing_generated_compatibility_cases(case):
    actual = fast.parse(case.sql)
    expected = sqlparse.parse(case.sql)
    assert [tree_shape(item) for item in actual] == [
        tree_shape(item) for item in expected
    ]
    for statement in actual:
        check_parent_links(statement)
