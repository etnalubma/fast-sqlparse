from __future__ import annotations

import pyperf
import sqlparse

import fast_sqlparse


def make_batch(size: int, variant: str) -> str:
    if variant == "join":
        template = (
            "SELECT a.id, b.value FROM table_a_{index} a "
            "JOIN table_b_{index} b ON a.id = b.id WHERE a.id > 0;"
        )
    elif variant == "comments":
        template = "SELECT {index} /* batch comment; */ AS value, '-- text' AS label;"
    elif variant == "unicode":
        template = "SELECT {index} AS café, '値;{index}' AS label FROM table_{index};"
    else:
        template = (
            "SELECT {index} AS value, 'text;{index}' AS label FROM table_{index};"
        )
    return "\n".join(
        template.format(index=index % 17 if variant == "simple" else index)
        for index in range(size)
    )


def main() -> None:
    runner = pyperf.Runner()
    for variant in ("simple", "join", "comments", "unicode"):
        for size in (1, 1_000, 10_000):
            sql = make_batch(size, variant)
            expected = sqlparse.split(sql)
            result, backend = fast_sqlparse._split_with_backend(sql)
            assert result == expected
            if variant != "comments" and backend != "native":
                raise RuntimeError(
                    f"acceptance workload did not use native backend: {variant}/{size}"
                )
            runner.bench_func(f"reference_{variant}_{size}", sqlparse.split, sql)
            if backend == "native":
                runner.bench_func(f"native_{variant}_{size}", fast_sqlparse.split, sql)


if __name__ == "__main__":
    main()
