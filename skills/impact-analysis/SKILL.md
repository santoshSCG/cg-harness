---
name: impact-analysis
description: Identify downstream tables, DAGs, and golden assertions affected by a proposed change and write impact.json.
---

# impact-analysis

Trace references from the candidate changed files to:
1. Downstream silver/gold tables and views
2. Orchestration DAG tasks
3. Golden questions and SQL assertions in `.cg/overlay/golden/questions.yaml`

Write `.cg/runs/<KEY>/impact.json` conforming to `schemas/impact.schema.json`.
