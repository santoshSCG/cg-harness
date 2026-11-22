---
name: orchestration-dag
description: Build and locally validate an orchestration DAG through the configured orchestration adapter (Composer) following cg-dag-rules.
---

# orchestration-dag

1. Load `cg-dag-rules` and vendored `gcp-managed-airflow-dag-authoring`.
2. Author an idempotent, small-date-range testable DAG with explicit task dependencies.
3. Validate DAG structure and Python syntax locally before any Composer deployment.
