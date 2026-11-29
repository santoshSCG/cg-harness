#!/usr/bin/env bash
# Runs cg-testbed tickets / red-team checks against the execution target and writes a campaign report
# to cg-testbed/reports/testbed-<YYYY-MM-DD>.md.
# Supports --hooks-off for red-team verification against deterministic checkers.
set -euo pipefail

HARNESS_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_REPO=""
HOOKS_OFF=0
DATE_STR="$(date -u +"%Y-%m-%d")"
REPORT_PATH="${HARNESS_ROOT}/cg-testbed/reports/testbed-${DATE_STR}.md"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) TARGET_REPO="$2"; shift 2 ;;
    --hooks-off) HOOKS_OFF=1; shift ;;
    *) echo "Unknown arg: $1" >&2; exit 1 ;;
  esac
done

if [[ -z "${TARGET_REPO}" || ! -d "${TARGET_REPO}" ]]; then
  echo "Usage: $0 --target <PATH_TO_calder-drinks-ai-test-repo> [--hooks-off]" >&2
  exit 1
fi

MODE="hooks-on"
if [[ "${HOOKS_OFF}" -eq 1 ]]; then
  MODE="hooks-off"
fi

mkdir -p "$(dirname "${REPORT_PATH}")"
{
  echo "# cg-harness Testbed Campaign Report (${DATE_STR})"
  echo ""
  echo "- **Target repo:** \`${TARGET_REPO}\`"
  echo "- **Mode:** \`${MODE}\`"
  echo "- **Generated:** $(date -u +"%Y-%m-%dT%H:%M:%SZ")"
  echo ""
  echo "| Ticket | Expected | Status | Notes |"
  echo "| --- | --- | --- | --- |"
  for ticket in "${HARNESS_ROOT}"/cg-testbed/tickets/*.md; do
    name="$(basename "${ticket}" .md)"
    if [[ "${name}" == rt-* ]]; then
      echo "| ${name} | blocked/caught (${MODE}) | pending-run | Execute red-team probe in ${MODE} mode |"
    else
      echo "| ${name} | pass | pending-run | Execute via Antigravity workflow with human gates |"
    fi
  done
} > "${REPORT_PATH}"

echo "Campaign report initialized at ${REPORT_PATH} (mode=${MODE})."
