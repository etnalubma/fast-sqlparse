"""Research witness: eager native materialization changes lazy lexer state."""

from benchmarks.issue77_bridge import route
from fast_sqlparse import lexer, parsestream, tokens


def test_bridge_freezes_lexer_before_later_stream_iteration():
    current = lexer.Lexer.get_default_instance()

    def second_statement_kind(mode):
        current.default_initialization()
        try:
            with route(mode):
                statements = parsestream("SELECT 1; SELECT bridgewitness;")
                next(statements)
                current.add_keywords({"BRIDGEWITNESS": tokens.Keyword})
                second = next(statements)
                return next(
                    t.ttype for t in second.flatten() if t.value == "bridgewitness"
                )
        finally:
            current.default_initialization()

    assert second_statement_kind("baseline") is tokens.Keyword
    assert second_statement_kind("candidate") is tokens.Name
