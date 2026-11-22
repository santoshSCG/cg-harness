---
name: orchestration-composer
description: Platform adapter for Cloud Composer orchestration (local DAG validation in M3; dev Composer deploy/trigger in M4).
---

# Platform Adapter: Orchestration (Cloud Composer)

Implements the **Orchestration** interface (`validate_dag`, `deploy_dag`, `trigger_dag`).
- **Local validation:** Verify Python syntax, task graph acyclicity, and `cg-dag-rules` locally.
- **Dev Composer (M4+):** Deploy and trigger only against the environment allowlisted in `.cg/overlay/allowlists.yaml` using `dak-composer` MCP or `gcloud composer`.
