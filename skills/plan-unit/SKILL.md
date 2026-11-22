---
name: plan-unit
description: Author a scoped plan.json for a single change or bug-fix unit with unit_type, requirement_ids, allowed_files, and done_criterion.
---

# plan-unit

Create `.cg/runs/<KEY>/plan.json` conforming to `schemas/plan.schema.json`:
- Every work unit must declare `unit_type` (matching `skill-map.yaml`), `requirement_ids`, `allowed_files`, `dependencies`, and a testable `done_criterion`.
- Set `allow_test_modification: false` by default (only set `true` when the ticket explicitly requires changing existing assertions).
