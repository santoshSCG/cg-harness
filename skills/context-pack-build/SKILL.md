---
name: context-pack-build
description: Assemble a minimal, curated context pack (<= 250 lines) for a single work unit using file:Lstart-Lend citations so fresh sessions stay within token budget.
---

# context-pack-build

Write `.cg/runs/<KEY>/context-pack.md` (or `context-pack-<UNIT_ID>.md` in parallel waves) with a hard ceiling of **<= 250 lines (~4,000 tokens)**:
- Ticket summary and active `requirement_ids`
- Exact `file:Lstart-Lend` citations from `repo-map` and `impact-analysis` (never paste full file bodies)
- Applicable `.cg/overlay/standards.md` clauses and glossary terms
- Craft skills and `default_model_tier` from `skill-map.yaml` for the unit's `unit_type`
