---
name: context-pack-build
description: Assemble a minimal, curated context pack for a single work unit so fresh sessions start with only what they need.
---

# context-pack-build

Write `.cg/runs/<KEY>/context-pack.md` containing:
- Ticket summary and active `requirement_ids`
- Relevant file paths and line ranges (from `repo-map` and `impact-analysis`)
- Applicable overlay standards and glossary terms
- Relevant craft skills from `skill-map.yaml` for the unit's `unit_type`
Keep the pack concise to stay well within the session context budget.
