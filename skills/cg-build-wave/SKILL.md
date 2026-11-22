---
name: cg-build-wave
description: Execute one section of plan.json unit by unit through /cg-ship-change, verifying per-unit checks and cross-section assertions.
---

# /cg-build-wave — Section Execution Wave

1. Read `.cg/runs/<KEY>/plan.json` and select the requested `<section>` ID.
2. Topologically order units in `<section>` by `dependencies`.
3. For each unit:
   - Set `active_unit_id` in `handoff.json`.
   - Load craft skills for `unit.unit_type` from `skill-map.yaml` (+ `.cg/overlay/skill-map.yaml`).
   - Deliver the unit via `/cg-ship-change` (fresh `builder` session, `run-checks`, fresh `reviewer` session, PR review).
4. After all units in `<section>` merge, run cross-section behavioural assertions and update `handoff.json`.
