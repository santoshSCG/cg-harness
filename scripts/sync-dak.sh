#!/usr/bin/env bash
# Sync pinned Google Data Agent Kit (DAK) 1.3.0 skills into cg-harness.
# Rule: extend, never edit upstream skill bodies. Excludes hooks.json and telemetry.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DAK_REPO="https://github.com/GoogleCloudPlatform/data-agent-kit-plugin.git"
DAK_TAG="${DAK_TAG:-1.3.0}"
UPSTREAM_DIR="${REPO_ROOT}/vendor/dak/upstream"
PATCHES_DIR="${REPO_ROOT}/vendor/dak/patches"
SKILLS_DIR="${REPO_ROOT}/skills"

# All 18 vendored DAK skills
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
  src="$(find "${TMP_DIR}/dak" -type d -name "${skill}" -path "*/skills/${skill}" | head -n 1 || true)"
  if [[ -z "${src}" || ! -f "${src}/SKILL.md" ]]; then
    echo "ERROR: DAK skill '${skill}' not found at tag ${DAK_TAG}" >&2
    exit 1
  fi

  rm -rf "${UPSTREAM_DIR:?}/${skill}" "${SKILLS_DIR:?}/${skill}"
  cp -R "${src}" "${UPSTREAM_DIR}/${skill}"
  cp -R "${src}" "${SKILLS_DIR}/${skill}"

  # Replace the ENTIRE YAML frontmatter description value (handling folded >-, |, and multi-line strings)
  python3 - "${SKILLS_DIR}/${skill}/SKILL.md" "${skill}" <<'PY'
import re, sys
from pathlib import Path

p = Path(sys.argv[1])
name = sys.argv[2]
text = p.read_text(encoding="utf-8")

m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.DOTALL)
if not m:
    raise SystemExit(f"ERROR: Missing YAML frontmatter in {p}")

fm_lines = m.group(1).splitlines()
body = text[m.end():]
neutral_line = f'description: "Vendored Google Data Agent Kit skill ({name}); load only when pinned by a cg-harness stage."'

out_lines = []
i = 0
replaced = False
while i < len(fm_lines):
    line = fm_lines[i]
    if re.match(r"^description\s*:", line):
        out_lines.append(neutral_line)
        replaced = True
        i += 1
        # Skip all indented or blank continuation lines belonging to the description block
        while i < len(fm_lines) and (fm_lines[i].startswith((" ", "\t")) or fm_lines[i].strip() == ""):
            i += 1
        continue
    out_lines.append(line)
    i += 1

if not replaced:
    raise SystemExit(f"ERROR: No description key found in frontmatter of {p}")

p.write_text("---\n" + "\n".join(out_lines) + "\n---\n" + body, encoding="utf-8")
PY

  if [[ -f "${PATCHES_DIR}/${skill}.patch" ]]; then
    git apply --check --directory="skills/${skill}" "${PATCHES_DIR}/${skill}.patch"
    git apply --directory="skills/${skill}" "${PATCHES_DIR}/${skill}.patch"
  fi
  echo "Synced DAK skill: ${skill}"
done

echo "DAK sync complete (${#SKILLS[@]} skills from ${DAK_TAG})."
