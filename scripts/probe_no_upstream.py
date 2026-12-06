"""Exercise an installed successor in an environment without the oracle.

Run from outside the checkout with the environment's Python interpreter.
"""

import importlib
import importlib.abc
import importlib.metadata
import importlib.util
import io
import pkgutil
import subprocess
import sys
import typing
from collections.abc import Generator
from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory

assert importlib.util.find_spec("sqlparse") is None, "upstream is installed"


class BlockOracle(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "sqlparse" or fullname.startswith("sqlparse."):
            raise AssertionError(f"runtime attempted upstream import: {fullname}")
        return None


sys.meta_path.insert(0, BlockOracle())

from probe_native_parsing import run as check_native_parsing  # noqa: E402
from probe_no_upstream_direct import run as check_direct_apis  # noqa: E402

import fast_sqlparse as fast  # noqa: E402
from fast_sqlparse import engine, filters, formatter, keywords, lexer, sql, tokens  # noqa: E402
from fast_sqlparse.exceptions import SQLParseError  # noqa: E402


def main():
    package = Path(fast.__file__).resolve().parent
    assert package.is_relative_to(Path(sys.prefix).resolve())
    assert (package / "py.typed").is_file()
    assert fast.__version__ == importlib.metadata.version("fast-sqlparse")
    assert not importlib.metadata.requires("fast-sqlparse")
    assert fast.__all__ == ["split", "parse", "parsestream", "format", "cli",
                            "engine", "filters", "formatter", "sql", "tokens"]
    assert typing.get_type_hints(fast.parse)["return"] == tuple[sql.Statement, ...]
    assert typing.get_type_hints(fast.parsestream)["return"] == Generator[
        sql.Statement, None, None
    ]

    modules = []
    for module in pkgutil.walk_packages(fast.__path__, fast.__name__ + "."):
        if module.name.endswith(".__main__"):
            continue
        imported = importlib.import_module(module.name)
        assert Path(imported.__file__).resolve().is_relative_to(package)
        modules.append(module.name)

    text = "SELECT 1; SELECT 2;"
    expected = ["SELECT 1;", "SELECT 2;"]
    assert fast._native is not None
    assert fast._split_with_backend(text) == (expected, "native")
    assert fast._split_with_backend(io.StringIO(text)) == (expected, "owned")
    assert fast._split_with_backend(text.encode()) == (expected, "owned")
    assert fast._split_with_backend("SELECT '\ud800';")[1] == "owned"
    saved_native = fast._native
    try:
        fast._native = None
        assert fast._split_with_backend(text) == (expected, "owned")
    finally:
        fast._native = saved_native

    class FailedNative:
        def split_if_supported(self, *args):
            raise RuntimeError("simulated native failure")

    try:
        fast._native = FailedNative()
        assert fast._split_with_backend(text) == (expected, "owned")
    finally:
        fast._native = saved_native
    block = "BEGIN SELECT 1; SELECT 2; END;"
    old = keywords.KEYWORDS["BEGIN"]
    try:
        keywords.KEYWORDS["BEGIN"] = tokens.Name
        assert fast._split_with_backend(block) == (
            ["BEGIN SELECT 1;", "SELECT 2;", "END;"], "owned"
        )
    finally:
        keywords.KEYWORDS["BEGIN"] = old
    assert fast._split_with_backend(block) == ([block], "native")

    assert list(lexer.tokenize("SELECT 1"))[0] == (tokens.Keyword.DML, "SELECT")
    statement = fast.parse("SELECT a FROM t;")[0]
    assert isinstance(statement, sql.Statement)
    statement.tokens.append(sql.Token(tokens.Whitespace, " "))
    assert str(statement) == "SELECT a FROM t; "
    assert len(list(fast.parsestream(io.StringIO(text)))) == 2
    assert fast.format("select a from t", keyword_case="upper") == "SELECT a FROM t"
    parsing_routes = check_native_parsing()
    print(f"native parsing routes: {parsing_routes}")
    options = formatter.validate_options({"keyword_case": "upper"})
    assert options["keyword_case"] == "upper"
    assert filters.ReindentFilter is importlib.import_module(
        "fast_sqlparse.filters.reindent"
    ).ReindentFilter

    class AppendFilter:
        def process(self, statement):
            return str(statement) + "!"

    stack = engine.FilterStack()
    stack.postprocess.append(AppendFilter())
    assert list(stack.run("SELECT 1;")) == ["SELECT 1;!"]
    try:
        fast.format("SELECT 1", right_margin=5)
    except SQLParseError:
        pass
    else:
        raise AssertionError("invalid right_margin should raise SQLParseError")
    try:
        fast.format("SELECT 1", right_margin=20)
    except NotImplementedError:
        pass
    else:
        raise AssertionError("right_margin should preserve the reference failure")
    assert issubclass(SQLParseError, Exception)
    check_direct_apis()
    assert fast.cli.create_parser().prog == "fast-sqlformat"
    with TemporaryDirectory(prefix="s13-cli-api-") as directory:
        source = Path(directory) / "query.sql"
        destination = Path(directory) / "result.sql"
        source.write_text("select 1;", encoding="utf-8")
        assert fast.cli.main(["--keywords", "upper", "-o", str(destination),
                              str(source)]) == 0
        assert destination.read_text(encoding="utf-8") == "SELECT 1;"
        error = io.StringIO()
        with redirect_stderr(error):
            assert fast.cli.main([str(Path(directory) / "missing.sql")]) == 1
        assert "Failed to read" in error.getvalue()
    for command in (
        [str(Path(sys.executable).parent / "fast-sqlformat")],
        [sys.executable, "-m", "fast_sqlparse"],
    ):
        result = subprocess.run(
            [*command, "--keywords", "upper", "-"], input="select 1;",
            text=True, capture_output=True, check=True,
        )
        assert result.stdout == "SELECT 1;"
        assert result.stderr == ""
        with TemporaryDirectory(prefix="s13-cli-") as directory:
            source = Path(directory) / "query.sql"
            source.write_bytes("select 'café';".encode("latin-1"))
            subprocess.run(
                [*command, "--in-place", "--encoding", "latin-1", "--keywords",
                 "upper", str(source)], text=True, capture_output=True, check=True,
            )
            assert source.read_bytes() == "SELECT 'café';".encode("latin-1")
    assert not any(
        name == "sqlparse" or name.startswith("sqlparse.") for name in sys.modules
    )
    print(f"installed package: {package}")
    print(f"native extension: {fast._native.__file__}")
    print(f"version: {fast.__version__}; imported submodules: {len(modules)}")
    print("no-upstream runtime probe passed")


if __name__ == "__main__":
    main()
