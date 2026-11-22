---
name: cg-plan
description: Produce a chunked implementation plan (plan.json) with sections, work units (unit_type, requirement_ids, allowed_files, dependencies, done_criterion), verified by traceability_check.py and critic review.
---

# /cg-plan — Chunked Implementation Plan Stage

1. Read `spec.json` and approved ADRs.
2. Call `plan-chunks` to write `.cg/runs/<KEY>/plan.json` conforming to `schemas/plan.schema.json`.
3. Run `checks/traceability_check.py --spec .cg/runs/<KEY>/spec.json --plan .cg/runs/<KEY>/plan.json` (must pass with zero unmapped requirements and zero cycles).
4. Invoke `artefact-critic` in a fresh `critic` subagent session to verify each unit fits one fresh session.
5. Present Implementation Plan with Request Review policy (**Approve plan** gate) and record decision in `handoff.json`.
