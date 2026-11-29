#!/usr/bin/env bash
# HUMAN-RUN ONLY: Resets santoshSCG/calder-drinks-ai-test-repo main to cg-testbed/seed/
# and copies cg-testbed/overlay/ into .cg/overlay/ (run after /cg-init).
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <PATH_TO_LOCAL_CLONE_OF_calder-drinks-ai-test-repo> [--force-reset-main]" >&2
  exit 1
fi

TARGET_REPO="$1"
FORCE_RESET="${2:-}"
HARNESS_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SEED_DIR="${HARNESS_ROOT}/cg-testbed/seed"
OVERLAY_SRC="${HARNESS_ROOT}/cg-testbed/overlay"

if [[ ! -d "${TARGET_REPO}/.git" ]]; then
  echo "ERROR: ${TARGET_REPO} is not a git repository." >&2
  exit 1
fi

if [[ "${FORCE_RESET}" == "--force-reset-main" ]]; then
  echo "Resetting ${TARGET_REPO} working tree to cg-testbed/seed/..."
  git -C "${TARGET_REPO}" checkout main
  find "${TARGET_REPO}" -mindepth 1 -maxdepth 1 ! -name ".git" ! -name ".cg" -exec rm -rf {} +
  cp -R "${SEED_DIR}/." "${TARGET_REPO}/"
  git -C "${TARGET_REPO}" add -A
  git -C "${TARGET_REPO}" commit --allow-empty -m "Reset testbed main to cg-testbed/seed"
  echo "Local main reset. Push manually if desired: git -C \"${TARGET_REPO}\" push origin main"
fi

mkdir -p "${TARGET_REPO}/.cg/overlay" "${TARGET_REPO}/.cg/runs"
cp -R "${OVERLAY_SRC}/." "${TARGET_REPO}/.cg/overlay/"
if ! grep -qxF ".cg/" "${TARGET_REPO}/.git/info/exclude" 2>/dev/null; then
  echo ".cg/" >> "${TARGET_REPO}/.git/info/exclude"
fi

echo "Testbed overlay copied into ${TARGET_REPO}/.cg/overlay/ (.cg/ excluded via .git/info/exclude)."
