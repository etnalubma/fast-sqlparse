"""Temporarily activate the research lexer bridge for compatibility tests."""

from benchmarks.issue77_bridge import ORIGINAL, experimental_tokens
from fast_sqlparse import lexer


def pytest_configure():
    lexer.tokenize = experimental_tokens


def pytest_unconfigure():
    lexer.tokenize = ORIGINAL
