---
name: run-checks
description: Execute the configured check-runner adapter (local or Cloud Build, including dep-check and trajectory-check) and record immutable results in test-report.json.
---

# run-checks

Invoke the check runner configured in `.cg/overlay/platform.yaml` via `devops` (`model: flash_lite`):
- `cloud-build`: call `checks-cloud-build` with pinned `checks/cloudbuild.yaml`.
- `local`: run unit suite + `checks/scope_check.py` + `checks/test_tamper.py` + `checks/secret_scan.py` + `checks/dep_check.py` + `checks/trajectory_check.py` + `checks/behavioural_eval.py`.

Write results to `.cg/runs/<KEY>/test-report.json` conforming to `schemas/test-report.schema.json`.
