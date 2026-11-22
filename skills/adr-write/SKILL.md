---
name: adr-write
description: Write Architecture Decision Records (ADRs) with options considered, trade-offs, chosen option, dev cost estimate, and mapped R-XX requirement IDs.
---

# adr-write

For each key architectural decision (transformation tool, layer schema, DAG schedule/idempotency, agent-to-data connection, eval approach), write an ADR under `.cg/runs/<KEY>/adrs/` documenting:
- Context & mapped `R-XX` requirement IDs
- Options considered and pros/cons
- Decision and rationale
- Dev cost estimate
