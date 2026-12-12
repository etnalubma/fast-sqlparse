#!/usr/bin/env bash
set -euo pipefail

if [[ "${LINT_RESULT:-}" != success \
    || "${TEST_RESULT:-}" != success \
    || "${DOWNSTREAM_RESULT:-}" != success ]]; then
    printf 'Required CI jobs did not succeed: lint=%s, test=%s, downstream-django=%s\n' \
        "${LINT_RESULT:-missing}" "${TEST_RESULT:-missing}" \
        "${DOWNSTREAM_RESULT:-missing}" >&2
    exit 1
fi
