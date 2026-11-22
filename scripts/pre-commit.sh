#!/usr/bin/env bash
# Local pre-commit check: validates Antigravity plugin strictly and runs all unit tests.
set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel)"
cd "${REPO_ROOT}"

echo "Running unit tests..."
python3 -m unittest discover -s "${REPO_ROOT}/tests" -t "${REPO_ROOT}/tests" -v

echo "Running agy plugin validate --strict..."
agy plugin validate . --strict
