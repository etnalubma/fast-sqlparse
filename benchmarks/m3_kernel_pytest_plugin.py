"""Explicit candidate activation for the pre-rollout installed #114 matrix."""


def pytest_configure(config):
    from fast_sqlparse.engine import grouping

    grouping._NATIVE_GROUP_CLUSTER_ENABLED = True
