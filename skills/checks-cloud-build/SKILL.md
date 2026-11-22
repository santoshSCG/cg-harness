---
name: checks-cloud-build
description: Platform adapter that submits the pinned harness Cloud Build check config via gcloud builds submit in the dev/sandbox GCP project.
---

# Platform Adapter: Check Runner (Cloud Build)

Implements the **Check Runner** interface (`run_checks`) using `gcloud builds submit` with the pinned `checks/cloudbuild.yaml` from the harness repo (never from the branch under test).

## Operations
1. Read `gcp.dev_project_id` and `gcp.gcs.check_results_bucket` from `.cg/overlay/platform.yaml`.
2. Submit local source with pinned config:
   `gcloud builds submit --project=<dev_project_id> --config=<harness>/checks/cloudbuild.yaml --substitutions=_TICKET_KEY=<KEY>,_PLAN_PATH=.cg/runs/<KEY>/plan.json,_RESULTS_BUCKET=<bucket>`
3. Record build ID, pass/fail status, and result URI in `.cg/runs/<KEY>/test-report.json`.
4. **Local fallback:** When `adapters.check_runner: local` (sandbox), run `checks/scope_check.py`, `checks/test_tamper.py`, `checks/secret_scan.py`, and `checks/behavioural_eval.py` directly.
