"""Recursive observations for Python-owned token-tree comparisons."""

from typing import Any


def tree_shape(token: Any) -> tuple[Any, ...]:
    return (
        type(token).__name__,
        tuple(token.ttype) if token.ttype is not None else None,
        token.value,
        tuple(tree_shape(child) for child in token.tokens) if token.is_group else None,
    )


def check_parent_links(token: Any) -> None:
    for child in token.tokens if token.is_group else ():
        if child.parent is not token:
            raise AssertionError(
                f"parent mismatch for {type(child).__name__} "
                f"under {type(token).__name__}"
            )
        check_parent_links(child)
