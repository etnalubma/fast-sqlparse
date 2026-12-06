"""Direct-API witnesses called by the installed no-upstream probe."""

import importlib
import io

import fast_sqlparse
from fast_sqlparse import engine, filters, formatter, sql, tokens, utils
from fast_sqlparse.engine import grouping
from fast_sqlparse.exceptions import SQLParseError
from fast_sqlparse.filters.output import OutputFilter

# Each witness causes the named pass to create or extend the indicated group.
DIRECT_PASSES = {
    "group_brackets": ("arr[1]", (), sql.SquareBrackets),
    "group_parenthesis": ("f(1)", (), sql.Parenthesis),
    "group_case": ("case when x then y end", (), sql.Case),
    "group_if": ("IF x THEN y END IF", (), sql.If),
    "group_for": ("FOR x IN y LOOP z END LOOP", (), sql.For),
    "group_begin": ("BEGIN x; END", (), sql.Begin),
    "group_over": ("foo() over (partition by x)", ("group_parenthesis",), sql.Over),
    "group_functions": ("foo(1)", ("group_parenthesis",), sql.Function),
    "group_where": ("select x where a = 1 order by x", (), sql.Where),
    "group_period": ("foo.bar", ("group_identifier",), sql.Identifier),
    "group_arrays": ("foo[1]", ("group_brackets", "group_identifier"), sql.Identifier),
    "group_identifier": ("foo", (), sql.Identifier),
    "group_order": ("x DESC", ("group_identifier",), sql.Identifier),
    "group_typecasts": ("x::int", ("group_identifier",), sql.Identifier),
    "group_tzcasts": ("x AT TIME ZONE 'UTC' AS y", ("group_identifier",),
                      sql.Identifier),
    "group_typed_literal": ("x + DATE '2020-01-01'", (), sql.TypedLiteral),
    "group_operator": ("a + b", ("group_identifier",), sql.Operation),
    "group_comparison": ("a = 1", ("group_identifier",), sql.Comparison),
    "group_as": ("foo AS bar", (), sql.Identifier),
    "group_aliased": ("(1) foo", ("group_parenthesis", "group_identifier"),
                      sql.Identifier),
    "group_assignment": ("foo := 1", ("group_identifier",), sql.Assignment),
    "group_identifier_list": ("a, b", ("group_identifier",), sql.IdentifierList),
    "group_values": ("VALUES (1), (2)", ("group_parenthesis",), sql.Values),
    "group_comments": ("foo -- c\nbar", (), sql.Comment),
}


def groups(token, cls):
    return ([token] if isinstance(token, cls) else []) + (
        [found for child in token.tokens for found in groups(child, cls)]
        if token.is_group else []
    )


def shape(token):
    return (type(token).__name__, token.value,
            tuple(shape(child) for child in token.tokens) if token.is_group else None)


def check_grouping():
    for name, (text, prerequisites, cls) in DIRECT_PASSES.items():
        statement = next(engine.FilterStack().run(text))
        for prerequisite in prerequisites:
            getattr(grouping, prerequisite)(statement)
        before = shape(statement)
        assert getattr(grouping, name)(statement) is None, name
        assert shape(statement) != before and groups(statement, cls), name
        assert str(statement) == text, name

    statement = next(engine.FilterStack().run("foo -- c\nbar"))
    grouping.group_identifier(statement)
    grouping.group_comments(statement)
    comment = groups(statement, sql.Comment)[0]
    assert comment.parent is statement
    assert grouping.align_comments(statement) is None
    assert comment.parent is not statement
    assert str(statement) == "foo -- c\nbar"

    statement = next(engine.FilterStack().run("select a + b from t"))
    leaves = list(statement.flatten())
    assert grouping.group(statement) is statement
    assert list(statement.flatten()) == leaves
    assert (tokens.Number, tokens.Number.Integer, tokens.Number.Float) == (
        grouping.T_NUMERICAL
    )
    assert (tokens.String, tokens.String.Single, tokens.String.Symbol) == (
        grouping.T_STRING
    )
    assert (tokens.Name, tokens.Name.Placeholder) == grouping.T_NAME
    for name, attributes in {
        "TypedLiteral": ("M_OPEN", "M_CLOSE", "M_EXTEND"),
        "Parenthesis": ("M_OPEN", "M_CLOSE"),
        "SquareBrackets": ("M_OPEN", "M_CLOSE"),
        "If": ("M_OPEN", "M_CLOSE"),
        "For": ("M_OPEN", "M_CLOSE"),
        "Where": ("M_OPEN", "M_CLOSE"),
        "Over": ("M_OPEN",),
        "Having": ("M_OPEN", "M_CLOSE"),
        "Case": ("M_OPEN", "M_CLOSE"),
        "Begin": ("M_OPEN", "M_CLOSE"),
    }.items():
        for attribute in attributes:
            value = getattr(getattr(sql, name), attribute)
            assert isinstance(value, (tuple, list)) and value
    original = grouping.MAX_GROUPING_TOKENS
    try:
        grouping.MAX_GROUPING_TOKENS = 0
        statement = next(engine.FilterStack().run("select (a)"))
        try:
            grouping.group_parenthesis(statement)
        except SQLParseError as error:
            assert "Maximum number of tokens exceeded" in str(error)
        else:
            raise AssertionError("grouping token limit was not enforced")
    finally:
        grouping.MAX_GROUPING_TOKENS = original
    print("direct grouping: group and 25 individual passes passed")


def check_utilities():
    assert utils.remove_quotes("'abc'") == "abc"
    assert utils.remove_quotes(None) is None
    try:
        utils.remove_quotes("")
    except IndexError:
        pass
    else:
        raise AssertionError("empty remove_quotes should raise IndexError")
    assert utils.split_unquoted_newlines("a\n'b\nc'\r\nd") == ["a", "'b\nc'", "d"]
    statement = next(engine.FilterStack().run("select x"))
    assert engine.FilterStack is importlib.import_module(
        "fast_sqlparse.engine.filter_stack"
    ).FilterStack
    assert engine.StatementSplitter is importlib.import_module(
        "fast_sqlparse.engine.statement_splitter"
    ).StatementSplitter
    first = statement.tokens[0]
    assert utils.imt(first, t=tokens.Keyword)
    assert statement.token_next_by(m=(tokens.Keyword.DML, "select"))[1] is first
    assert statement.token_matching(lambda token: token is first, 0) is first
    assert statement.token_not_matching(lambda token: token is first, 0)[1] is not first
    child = sql.TokenList([sql.Token(tokens.Name, "x")])
    parent = sql.TokenList([child])
    visits = []

    @utils.recurse()
    def visit(node):
        visits.append(node)

    visit(parent)
    assert visits == [child, parent]
    identifier = sql.Identifier([sql.Token(tokens.Name, "table_name")])
    assert isinstance(identifier, sql.NameAliasMixin)
    assert identifier.get_name() == "table_name"
    iterator = iter([1, 2, 3])
    assert utils.consume(iterator, 2) is None and next(iterator) == 3
    indenter = filters.ReindentFilter(width=4, char=".", n="|", indent_after_first=True)
    indenter.offset = -1
    assert indenter.leading_ws == 3
    assert indenter.nl(-10).value == "|"
    assert indenter.nl(0).value == "|..."
    with utils.offset(indenter, 2), utils.indent(indenter):
        assert (indenter.offset, indenter.indent) == (1, 2)
    assert (indenter.offset, indenter.indent) == (-1, 1)
    aligned = filters.AlignedIndentFilter(char=".", n="|")
    assert aligned.nl().value == "|......."
    assert aligned.nl("SELECT").value == "|"
    output = io.StringIO()
    parent._pprint_tree(f=output)
    assert "TokenList" in output.getvalue() and "x" in output.getvalue()
    print("navigation, utilities and indentation helpers passed")


def check_filters():
    for module, names in {
        "aligned_indent": ("AlignedIndentFilter",),
        "reindent": ("ReindentFilter",),
        "right_margin": ("RightMarginFilter",),
        "output": ("OutputPythonFilter", "OutputPHPFilter", "OutputFilter"),
        "tokens": ("IdentifierCaseFilter", "KeywordCaseFilter", "TruncateStringFilter"),
        "others": ("SerializerUnicode", "SpacesAroundOperatorsFilter",
                   "StripCommentsFilter",
                   "StripTrailingSemicolonFilter", "StripWhitespaceFilter"),
    }.items():
        submodule = importlib.import_module(f"fast_sqlparse.filters.{module}")
        for name in names:
            assert getattr(submodule, name) is getattr(filters, name), name
    options = formatter.validate_options({
        "keyword_case": "lower", "output_format": "php",
    })
    stack = engine.FilterStack()
    assert formatter.build_filter_stack(stack, options) is stack
    assert [type(item) for item in stack.preprocess] == [filters.KeywordCaseFilter]
    assert [type(item) for item in stack.postprocess] == [filters.OutputPHPFilter]
    assert "select" in str(next(stack.run("SELECT 1")))
    assert fast_sqlparse.format("select foo from bar", identifier_case="upper") == (
        "select FOO from BAR"
    )
    assert fast_sqlparse.format("select 'abcdefgh'", truncate_strings=3) == (
        "select 'abc[...]'"
    )
    assert fast_sqlparse.format("select a, b from t", reindent=True) == (
        "select a,\n       b\nfrom t"
    )
    assert fast_sqlparse.format("select a, b from t", reindent_aligned=True) == (
        "select a,\n       b\n  from t"
    )
    assert fast_sqlparse.format("select a+b /* note */ from t", **{
        "use_space_around_operators": True,
        "strip_comments": True,
        "strip_whitespace": True,
    }) == "select a + b  from t"
    assert fast_sqlparse.format("select 1; select 2", output_format="python") == (
        "sql = 'select 1; '\nsql2 = 'select 2'"
    )
    statement = next(engine.FilterStack().run("select 1;"))
    assert str(filters.StripTrailingSemicolonFilter().process(statement)) == "select 1"

    class CustomOutput(OutputFilter):
        def __init__(self):
            super().__init__()
            self.calls = []

        def _process(self, stream, varname, has_nl):
            self.calls.append((varname, has_nl))
            yield from stream
            yield sql.Token(tokens.Name, f"[{varname}]")

    custom = CustomOutput()
    first = next(engine.FilterStack().run("select 1"))
    second = next(engine.FilterStack().run("select\n2"))
    assert custom.process(first) is first
    assert custom.calls == []  # _process remains lazy
    assert str(first) == "select 1[sql]"
    assert custom.process(second) is second
    assert str(second) == "select\n2[sql2]"
    assert custom.calls == [("sql", False), ("sql2", True)]

    class LazyFailure(OutputFilter):
        def _process(self, stream, varname, has_nl):
            raise RuntimeError("deferred filter failure")
            yield

    statement = next(engine.FilterStack().run("select 1"))
    result = LazyFailure().process(statement)
    try:
        list(result.tokens)
    except RuntimeError as error:
        assert str(error) == "deferred filter failure"
    else:
        raise AssertionError("output filter failure should be lazy")
    print("formatter helpers and OutputFilter subclass seam passed")


def run():
    check_grouping()
    check_utilities()
    check_filters()
