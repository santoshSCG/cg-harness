---
name: spec-write
description: Author spec.json conforming to schemas/spec.schema.json with data contract, medallion layer rules, golden questions, and R-XX requirement IDs.
---

# spec-write

Write `.cg/runs/<KEY>/spec.json` with:
- Complete `data_contract` (source format, freshness SLA, expected volume, schema fields).
- Explicit `layer_rules` (`raw -> silver -> gold`).
- Numbered requirements (`R-01`, `R-02`, ...) each paired with a testable `acceptance_criterion` and `verification_method`.
