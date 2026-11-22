---
name: source-profiling
description: Thin harness layer over DAK discover-assets and data-autocleaning to profile a new dev/sandbox source before /cg-spec.
---

# source-profiling

Delegate discovery and profiling to vendored `discover-assets`, `google-cloud-storage-basics`, and `data-autocleaning` (strictly on dev/sandbox buckets/datasets). Summarize schema, null rates, cardinality, and anomalies for `spec-write`.
