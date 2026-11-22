---
name: eval-bigquery-sql
description: Platform adapter for executing SQL data assertions against dev/sandbox BigQuery gold tables (or local SQLite in sandbox mode).
---

# Platform Adapter: Eval Target (BigQuery SQL Assertions)

Implements the **Eval Target** interface (`assert(query)`) against gold tables in the dev/sandbox GCP project.

## Operations
- **BigQuery mode:** Run `checks/behavioural_eval.py --assertions <file> --bq-project <dev_project_id>` (or via `dak-bigquery` MCP if available, with `bq` CLI fallback).
- **Sandbox mode:** Run `checks/behavioural_eval.py --assertions <file> --sqlite-db <db_path>`.
- **Guardrail:** Only query datasets listed in `.cg/overlay/allowlists.yaml`. Never query production.
