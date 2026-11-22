---
name: plan-chunks
description: Break an approved spec and ADRs into chunked sections and single-session work units in plan.json with unit_type, requirement_ids, allowed_files, dependencies, and done_criterion.
---

# plan-chunks

Write `.cg/runs/<KEY>/plan.json` conforming to `schemas/plan.schema.json`:
- Group work into logical sections (e.g., ingestion, silver, gold, orchestration, evals).
- Size every unit to fit cleanly in one fresh `builder` session.
- Tag every unit with `unit_type` (from `skill-map.yaml`) and `requirement_ids` (`R-XX`).
- Ensure the dependency graph is acyclic and every `spec.json` requirement is covered.
