---
name: agent-ready-data
description: Companion skill to DAK curate-context verifying gold tables have descriptions, example values, and documented joins for AI agents.
---

# agent-ready-data (Companion)

Extends vendored `curate-context` without editing upstream bodies. Before `/cg-integrate` passes, verify every target gold table has:
1. Table and column business descriptions aligned with `.cg/overlay/glossary.md`.
2. Example values for categorical/enum columns.
3. Documented join keys and grain.
