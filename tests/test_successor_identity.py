"""The installed successor exposes its own version and annotated class family."""

from collections.abc import Generator
from importlib.metadata import requires, version
from pathlib import Path
from typing import get_type_hints

import fast_sqlparse
from fast_sqlparse import sql


def test_successor_distribution_identity_and_types():
    assert fast_sqlparse.__version__ == version("fast-sqlparse")
    assert not requires("fast-sqlparse")
    assert (Path(fast_sqlparse.__file__).parent / "py.typed").is_file()
    assert fast_sqlparse.__all__ == [
        "split", "parse", "parsestream", "format", "cli", "engine", "filters",
        "formatter", "sql", "tokens",
    ]
    assert get_type_hints(fast_sqlparse.parse)["return"] == tuple[sql.Statement, ...]
    assert get_type_hints(fast_sqlparse.parsestream)["return"] == Generator[
        sql.Statement, None, None
    ]
