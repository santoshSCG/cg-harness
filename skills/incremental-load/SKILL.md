---
name: incremental-load
description: Design and verify idempotent incremental transformations that safely handle reruns, backfills, and late-arriving data.
---

# incremental-load

- Every incremental model must be **idempotent**: re-running the same partition or date window produces identical output without duplicate rows.
- Use `MERGE` or partition overwrite (`DELETE` + `INSERT` scoped to partition) rather than blind `INSERT`.
- Excluded from Ponytail cuts.
