"""Probe split's configuration boundary in an installed pre/post-switch build."""

import argparse
import importlib.metadata

import sqlparse
from sqlparse import keywords as reference_keywords, tokens as reference_tokens

import fast_sqlparse
from fast_sqlparse import keywords, tokens


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boundary", choices=("upstream", "owned"), required=True)
    args = parser.parse_args()
    sql = "BEGIN SELECT 1; SELECT 2; END;"
    whole = ["BEGIN SELECT 1; SELECT 2; END;"]
    separated = ["BEGIN SELECT 1;", "SELECT 2;", "END;"]
    owned_original = keywords.KEYWORDS["BEGIN"]
    reference_original = reference_keywords.KEYWORDS["BEGIN"]
    try:
        baseline = fast_sqlparse._split_with_backend(sql)
        assert baseline == (whole, "native")
        keywords.KEYWORDS["BEGIN"] = tokens.Name
        owned_mutation = fast_sqlparse._split_with_backend(sql)
        assert sqlparse.split(sql) == whole
        keywords.KEYWORDS["BEGIN"] = owned_original
        reference_keywords.KEYWORDS["BEGIN"] = reference_tokens.Name
        upstream_mutation = fast_sqlparse._split_with_backend(sql)
        assert sqlparse.split(sql) == separated
        if args.boundary == "upstream":
            assert owned_mutation == (whole, "native")
            assert upstream_mutation == (separated, "reference")
        else:
            assert owned_mutation == (separated, "owned")
            assert upstream_mutation == (whole, "native")
    finally:
        keywords.KEYWORDS["BEGIN"] = owned_original
        reference_keywords.KEYWORDS["BEGIN"] = reference_original
    assert fast_sqlparse._split_with_backend(sql) == (whole, "native")
    print(f"version={importlib.metadata.version('fast-sqlparse')}")
    print(f"module={fast_sqlparse.__file__}")
    print(f"default={baseline!r}")
    print(f"owned mutation={owned_mutation!r}")
    print(f"upstream mutation={upstream_mutation!r}")
    print("restored=native")


if __name__ == "__main__":
    main()
