---
name: reconciliation
description: Reconcile row counts, key totals, and null rates across raw -> silver -> gold layers to detect silent data loss or fan-out.
---

# reconciliation

Compare upstream vs. downstream layers for:
1. Row count conservation (accounting for explicit deduplication/filtering).
2. Metric sum conservation (e.g., gross/net totals match within rounding tolerance).
3. Zero unexpected fan-out on joins.
Excluded from Ponytail cuts.
