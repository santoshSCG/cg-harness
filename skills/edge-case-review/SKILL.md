---
name: edge-case-review
description: Systematic checklist for data and code edge cases (nulls, zeros, negatives, duplicates, empty partitions, schema drift).
---

# edge-case-review

Before marking any unit done, verify handling of:
- `NULL` values in join keys, metrics, and filter predicates
- Zero and negative amounts/quantities
- Duplicate primary keys and empty input partitions
- Timezone/date boundary shifts
Excluded from Ponytail cuts.
