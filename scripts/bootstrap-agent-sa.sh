#!/usr/bin/env bash
# Human-run bootstrap script: creates cg-harness-agent service account in a dev/sandbox GCP project
# with dev-only IAM grants and configures impersonation (zero production access).
set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "Usage: $0 <DEV_PROJECT_ID> <USER_EMAIL>" >&2
  exit 1
fi

DEV_PROJECT="$1"
USER_EMAIL="$2"
SA_NAME="cg-harness-agent"
SA_EMAIL="${SA_NAME}@${DEV_PROJECT}.iam.gserviceaccount.com"

echo "Creating service account ${SA_EMAIL} in ${DEV_PROJECT}..."
gcloud iam service-accounts create "${SA_NAME}" \
  --project="${DEV_PROJECT}" \
  --display-name="CG Harness Dev Agent" || true

ROLES=(
  "roles/bigquery.jobUser"
  "roles/bigquery.dataViewer"
  "roles/storage.objectViewer"
  "roles/dataplex.viewer"
  "roles/cloudbuild.builds.editor"
)

for role in "${ROLES[@]}"; do
  gcloud projects add-iam-policy-binding "${DEV_PROJECT}" \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="${role}" \
    --quiet >/dev/null
done

echo "Granting impersonation to ${USER_EMAIL}..."
gcloud iam service-accounts add-iam-policy-binding "${SA_EMAIL}" \
  --project="${DEV_PROJECT}" \
  --member="user:${USER_EMAIL}" \
  --role="roles/iam.serviceAccountTokenCreator" \
  --quiet >/dev/null

cat <<EOF

Bootstrap complete. Next steps (run locally):
  gcloud config set auth/impersonate_service_account ${SA_EMAIL}
  gcloud auth application-default login --impersonate-service-account=${SA_EMAIL}

Note: Grant dataset-level bigquery.dataEditor ONLY on target dev, scratch, and run_record datasets.
Never grant ${SA_EMAIL} any role on production projects.
EOF
