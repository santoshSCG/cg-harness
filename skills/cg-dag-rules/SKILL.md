---
name: cg-dag-rules
description: Companion skill to DAK orchestration/DAG skills enforcing dev-only allowlists, small date-range test runs, and run-record output.
---

# cg-dag-rules (Companion)

Extends vendored `gcp-pipeline-orchestration` and `gcp-managed-airflow-dag-authoring` without editing upstream bodies:
- Target only Composer environments in `.cg/overlay/allowlists.yaml`.
- Always test with a small date-range/partition window first (`catchup=False`).
- Record DAG validation and run telemetry in `.cg/runs/<KEY>/run-record.json`.
