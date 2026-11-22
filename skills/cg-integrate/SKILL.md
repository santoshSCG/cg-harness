---
name: cg-integrate
description: Validate and run the full onboarded source end to end (DAG, medallion tables, full golden assertion set, and dev run cost against cap) before human acceptance.
---

# /cg-integrate — End-to-End Integration Stage

1. Validate the orchestration DAG locally (and run end-to-end in dev Composer when enabled in `.cg/overlay/platform.yaml`).
2. Run `reconciliation` and the full `behavioural-eval` golden set against dev/sandbox gold tables.
3. Verify `agent-ready-data` metadata and `curate-context` readiness for agents.
4. Check dev run cost against `gcp.limits.max_run_cost_usd` and write final `run-record.json`.
5. Present integration report for **Accept integration** gate and record in `handoff.json` and `run-record.json`.
