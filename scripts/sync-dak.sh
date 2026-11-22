#!/usr/bin/env bash
# Sync pinned Google Data Agent Kit (DAK) v1.3.0 skills into cg-harness.
# Rule: extend, never edit upstream skill bodies. Excludes hooks.json and telemetry.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DAK_REPO="https://github.com/GoogleCloudPlatform/data-agent-kit-plugin.git"
DAK_TAG="${DAK_TAG:-1.3.0}"
UPSTREAM_DIR="${REPO_ROOT}/vendor/dak/upstream"
PATCHES_DIR="${REPO_ROOT}/vendor/dak/patches"
SKILLS_DIR="${REPO_ROOT}/skills"

# Batch 1 (Milestone 2) + Batch 2 (Milestone 3) — all 18 vendored DAK skills
SKILLS=(
  "discover-assets"
  "bigquery-optimization"
  "bigquery-troubleshooting"
  "bigquery-observability"
  "bigquery-data-transfer-service"
  "google-cloud-storage-basics"
  "accidental-data-loss-prevention"
  "enforcing-resource-attribution"
  "managing-python-dependencies"
  "schema-mapping"
  "data-autocleaning"
  "dataform-bigquery"
  "gcp-pipeline-orchestration"
  "gcp-managed-airflow-dag-authoring"
  "gcp-managed-airflow-migrations"
  "gcp-composer-troubleshooting"
  "gcp-pipeline-resource-provisioning"
  "curate-context"
)

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "${TMP_DIR}"' EXIT

echo "Cloning DAK ${DAK_TAG} from ${DAK_REPO}..."
git clone --depth 1 --branch "${DAK_TAG}" "${DAK_REPO}" "${TMP_DIR}/dak"

mkdir -p "${UPSTREAM_DIR}" "${PATCHES_DIR}"
if [[ -f "${TMP_DIR}/dak/LICENSE" ]]; then
  cp "${TMP_DIR}/dak/LICENSE" "${UPSTREAM_DIR}/LICENSE"
fi

for skill in "${SKILLS[@]}"; do
  # Locate skill directory inside DAK repo (supports skills/<name> or plugins/*/skills/<name>)
  src="$(find "${TMP_DIR}/dak" -type d -name "${skill}" -path "*/skills/${skill}" | head -n 1 || true)"
  if [[ -z "${src}" || ! -f "${src}/SKILL.md" ]]; then
    echo "ERROR: DAK skill '${skill}' not found at tag ${DAK_TAG}" >&2
    exit 1
  fi

  rm -rf "${UPSTREAM_DIR:?}/${skill}" "${SKILLS_DIR:?}/${skill}"
  cp -R "${src}" "${UPSTREAM_DIR}/${skill}"
  cp -R "${src}" "${SKILLS_DIR}/${skill}"

  # Neutralize description frontmatter so skill loads only when pinned by a stage
  python3 - "${SKILLS_DIR}/${skill}/SKILL.md" "${skill}" <<'PY'
import re, sys
from pathlib import Path

p = Path(sys.argv[1])
name = sys.argv[2]
text = p.read_text(encoding="utf-8")
neutral = f"description: Vendored Google Data Agent Kit skill ({name}); load only when pinned by a cg-harness stage."
new_text, count = re.subn(r"(?m)^description:.*$", neutral, text, count=1)
if count == 0:
    raise SystemExit(f"ERROR: Could not neutralize description in {p}")
p.write_text(new_text, encoding="utf-8")
PY

  # Apply any explicit patch file if present; fail loudly on conflict
  if [[ -f "${PATCHES_DIR}/${skill}.patch" ]]; then
    git apply --check --directory="skills/${skill}" "${PATCHES_DIR}/${skill}.patch"
    git apply --directory="skills/${skill}" "${PATCHES_DIR}/${skill}.patch"
  fi
  echo "Synced DAK skill: ${skill}"
done

echo "DAK sync complete (${#SKILLS[@]} skills from ${DAK_TAG})."
