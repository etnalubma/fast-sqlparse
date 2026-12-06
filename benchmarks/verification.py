"""Small differential cases, fixed generators, and explicit upstream applicability."""

from __future__ import annotations

import ast
import io
import itertools
import json
import random
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from threading import Lock

from benchmarks.corpus import FAMILIES, make_batch
from benchmarks.upstream import ACTIVE_ROOT as ROOT

SEEDS = (7, 600)
CASES_PER_SEED = 32
EXTENDED_SEEDS = (7, 600, 1606, 2026, 31415, 65537, 8675309, 429496729)
EXTENDED_CASES_PER_SEED = 256
REGRESSIONS_PATH = Path(__file__).with_name("verification-regressions.json")
_REGRESSION_LOCK = Lock()


@dataclass(frozen=True)
class Case:
    id: str
    sql: str
    source: str
    input_mode: str = "text"
    expected_backend: str = "native"


# Selected upstream input examples are adapted to the accepted token/split seams.
# Their parse/group/format assertions are NOT treated as splitting requirements.
UPSTREAM = {
    "test_tokenize.py": (
        "test_tokenize_simple",
        "test_tokenize_backticks",
        "test_tokenize_linebreaks",
        "test_tokenize_inline_keywords",
        "test_tokenize_negative_numbers",
        "test_parse_join",
        "test_parse_union",
        "test_parse_endifloop",
        "test_parse_order",
        "test_parse_identifiers",
        "test_parse_group_by",
        "test_parse_order_by",
        "test_parse_window_as",
        "test_like_and_ilike_parsed_as_comparisons",
        "test_near_like_and_ilike_parsed_appropriately",
        "test_parse_tzcast",
        "test_cli_commands",
        "test_delimiters_in_strings_and_comments",
    ),
    "test_split.py": (
        "test_split_semicolon",
        "test_split_backslash",
        "test_split_create_function",
        "test_split_dashcomments",
        "test_split_dashcomments_eol",
        "test_split_begintag",
        "test_split_begintag_2",
        "test_split_dropif",
        "test_split_comment_with_umlaut",
        "test_split_comment_end_of_line",
        "test_split_casewhen",
        "test_split_casewhen_procedure",
        "test_split_cursor_declare",
        "test_split_if_function",
        "test_split_simple",
        "test_split_ignores_empty_newlines",
        "test_split_quotes_with_new_line",
        "test_split_mysql_handler_for",
        "test_split_strip_semicolon",
        "test_split_strip_semicolon_procedure",
        "test_split_go",
        "test_split_multiple_case_in_begin",
        "test_split_if_exists_in_begin_end",
        "test_split_begin_end_semicolons",
        "test_split_begin_end_procedure",
        "test_split_begin_transaction",
        "test_split_begin_transaction_formatted",
        "test_split_anonymous_begin_end_for",
        "test_split_anonymous_begin_end_case_inline",
        "test_split_for_update_in_begin_end",
        "test_split_multiple_for_loops_in_begin_end",
        "test_split_procedural_case_end_case",
        "test_split_standalone_for_update",
    ),
    "test_regressions.py": (
        "test_issue13",
        "test_issue26",
        "test_issue83",
        "test_issue193_splitting_function",
        "test_issue194_splitting_function",
        "test_issue485_split_multi",
        "test_splitting_at_and_backticks_issue588",
        "test_between_leading_dot_float_issue601",
    ),
    "test_keywords.py": ("test_float_numbers",),
}


def _literal(node: ast.AST, values: dict) -> object:
    """Interpret only static data expressions, never imported upstream code."""
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return values[node.id]
    if isinstance(node, (ast.Tuple, ast.List)):
        return [_literal(item, values) for item in node.elts]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _literal(node.left, values) + _literal(node.right, values)
    if isinstance(node, ast.JoinedStr):
        return "".join(
            str(_literal(part.value, values))
            if isinstance(part, ast.FormattedValue)
            else str(_literal(part, values))
            for part in node.values
        )
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "load_file"
    ):
        return (
            (ROOT / "tests/files" / _literal(node.args[0], values))
            .read_text(encoding="utf-8")
            .strip()
        )
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "join"
    ):
        separator = _literal(node.func.value, values)
        return separator.join(_literal(node.args[0], values))
    raise ValueError("not a static SQL input")


def upstream_cases() -> list[Case]:
    result = []
    for filename, selected in UPSTREAM.items():
        tree = ast.parse((ROOT / "tests" / filename).read_bytes())
        functions = {
            node.name: node
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef)
        }
        for name in selected:
            function = functions[name]
            bindings = [{}]
            for decorator in function.decorator_list:
                if not isinstance(decorator, ast.Call) or not (
                    isinstance(decorator.func, ast.Attribute)
                    and decorator.func.attr == "parametrize"
                ):
                    continue
                names = ast.literal_eval(decorator.args[0]).replace(" ", "").split(",")
                rows = []
                for row in decorator.args[1].elts:
                    # Expected token objects are deliberately not interpreted.
                    items = row.elts if len(names) > 1 else [row]
                    rows.append({names[0]: ast.literal_eval(items[0])})
                bindings = [
                    left | right for left, right in itertools.product(bindings, rows)
                ]
            inputs = []
            for binding in bindings:
                values = dict(binding)
                for statement in function.body:
                    if isinstance(statement, ast.Assign):
                        try:
                            value = _literal(statement.value, values)
                        except (ValueError, KeyError):
                            pass
                        else:
                            for target in statement.targets:
                                if isinstance(target, ast.Name):
                                    values[target.id] = value
                    for node in ast.walk(statement):
                        if (
                            not isinstance(node, ast.Call)
                            or not node.args
                            or not (
                                isinstance(node.func, ast.Attribute)
                                and node.func.attr
                                in ("parse", "split", "tokenize", "match")
                            )
                        ):
                            continue
                        try:
                            value = _literal(node.args[0], values)
                        except (ValueError, KeyError):
                            continue
                        if isinstance(value, str) and value not in inputs:
                            inputs.append(value)
                # test_keywords inspects regex rules directly; use its number input.
                if filename == "test_keywords.py":
                    inputs.append(binding["number"])
            if not inputs:
                raise ValueError(
                    f"selected upstream test has no extracted input: {filename}:{name}"
                )
            for index, sql in enumerate(inputs):
                source = f"tests/{filename}::{name}"
                result.append(Case(f"upstream/{filename}/{name}/{index}", sql, source))
    return result


def generated_cases(
    seeds: tuple[int, ...] = SEEDS, cases_per_seed: int = CASES_PER_SEED
) -> list[Case]:
    result = []
    atoms = (
        "1",
        "-1.2e-3",
        "café",
        "π",
        "'text;value'",
        "'it''s'",
        '"値"',
        "$tag$x;y$tag$",
        ":name",
        "%s",
        "[name]",
        "@var",
        "NULL",
        "1.2.3",
    )
    spaces = (" ", "\t", "\n", "\r\n", "\u00a0")
    endings = ("", ";", "; -- attached\nSELECT 2;", " /* open", ";\x00", "; SELECT (")
    for seed in seeds:
        rng = random.Random(seed)
        for index in range(cases_per_seed):
            sql = (
                rng.choice(("SELECT", "select", "WITH x AS (SELECT 1) SELECT"))
                + rng.choice(spaces)
                + ", ".join(rng.choice(atoms) for _ in range(rng.randint(1, 4)))
                + rng.choice(endings)
            )
            result.append(
                Case(
                    f"generated/{seed}/{index}",
                    sql,
                    f"random.Random({seed}), case {index}",
                )
            )
    return result


def fallback_cases() -> list[Case]:
    return [
        Case(
            "fallback/stream-input",
            "SELECT 1; SELECT 2;",
            "reference stream-input boundary",
            input_mode="stream",
            expected_backend="owned",
        ),
        Case(
            "fallback/lone-surrogate",
            "SELECT \ud800;",
            "reference lone-surrogate boundary",
            expected_backend="owned",
        ),
    ]


def input_for_case(case: Case, sql: str | None = None) -> str | io.StringIO:
    value = case.sql if sql is None else sql
    if case.input_mode == "stream":
        return io.StringIO(value)
    if case.input_mode != "text":
        raise ValueError(f"unsupported verification input mode: {case.input_mode}")
    return value


def focused_cases() -> list[Case]:
    sqls = (
        "",
        "   ",
        "-- comment",
        "/*+ hint */ SELECT 1;",
        "--+ hint\nSELECT 1;",
        "BEGIN; SELECT 1; COMMIT;",
        "begin transaction; SELECT 1; end transaction;",
        "BEGIN SELECT 1; END IF; SELECT 2;",
        "BEGIN SELECT 1; END\tIF; SELECT 2;",
        "DECLARE x INT; BEGIN SELECT 1;",
        "SELECT $TAG$a;b$tag$; SELECT 2;",
        "SELECT 'BEGIN -- /*'; SELECT 2;",
        "SELECT 'unterminated",
        "SELECT (1; SELECT 2;",
        "SELECT\u20031;",
        "SELECT a\u0301, K, İ, ı, ſ;",
        "SELECT \x00;",
        "SELECT 1\nGO 2\nSELECT 2;",
        "SELECT 1;\r-- attached\rSELECT 2;",
        "SELECT " + "(" * 200 + "1" + ")" * 200 + "; SELECT 2;",
        "SELECT " + ",".join(f"col{i}" for i in range(256)) + ";",
        "SELECT " + "/*" * 64 + ";",
        "SELECT " + "$tag$" * 65,
    )
    return [
        Case(f"focused/{index}", sql, "M1 curated/pathological (bounded)")
        for index, sql in enumerate(sqls)
    ]


def minimize_failure(sql: str, reproduces: Callable[[str], bool]) -> str:
    """Deterministically delete chunks, then characters, while failure persists."""
    width = max(1, len(sql) // 2)
    while width:
        index = 0
        while index < len(sql):
            candidate = sql[:index] + sql[index + width :]
            if reproduces(candidate):
                sql = candidate
                index = 0
            else:
                index += width
        width //= 2
    return sql


def retain_failure(case: Case, kind: str, minimized_sql: str, details: str) -> None:
    """Persist a reproducible regression for subsequent PR-tier runs."""
    with _REGRESSION_LOCK:
        records = json.loads(REGRESSIONS_PATH.read_text(encoding="utf-8"))
        identity = (kind, minimized_sql)
        if any((record["kind"], record["sql"]) == identity for record in records):
            return
        records.append(
            {
                "id": case.id,
                "source": case.source,
                "input_mode": case.input_mode,
                "expected_backend": case.expected_backend,
                "kind": kind,
                "sql": minimized_sql,
                "original_sql": case.sql,
                "details": details,
                "reproduction": [
                    "uv run --locked --no-sync python -m benchmarks.verify",
                    "uv run --locked --no-sync python -m "
                    "benchmarks.extended_verification",
                ],
            }
        )
        REGRESSIONS_PATH.write_text(
            json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


def retain_crash(case: Case, operation: Callable[[str], object], details: str) -> str:
    """Minimize and persist an input that crashes an operation."""

    def reproduces(sql: str) -> bool:
        try:
            operation(sql)
        except Exception:
            return True
        return False

    minimized = minimize_failure(case.sql, reproduces)
    retain_failure(case, "crash", minimized, details)
    return minimized


def verification_cases() -> list[Case]:
    cases = (
        [
            Case(f"family/{family}/1", make_batch(family, 1), "frozen family template")
            for family in FAMILIES
        ]
        + upstream_cases()
        + focused_cases()
        + generated_cases()
    )
    return cases + fallback_cases() + regression_cases()


def regression_cases() -> list[Case]:
    regressions = json.loads(REGRESSIONS_PATH.read_text(encoding="utf-8"))
    return [
        Case(
            f"regression/{index}/{record['id']}",
            record["sql"],
            record["source"],
            record.get("input_mode", "text"),
            {"reference": "owned"}.get(
                record.get("expected_backend"), record.get("expected_backend", "native")
            ),
        )
        for index, record in enumerate(regressions)
    ]
