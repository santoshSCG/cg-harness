---
name: cg-transform-rules
description: Companion skill to DAK transformation skills enforcing medallion layering, idempotency, and SQL unit tests.
---

# cg-transform-rules (Companion)

Extends vendored `dataform-bigquery` (or `dbt-bigquery`) without editing upstream bodies:
- Enforce `medallion-layering` (`raw -> silver -> gold` only).
- Enforce `incremental-load` idempotency on every incremental model.
- Require deterministic SQL unit tests and `reconciliation` checks before merge.
