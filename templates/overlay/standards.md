# Project Engineering Standards

## Layer Rules
- Data flows strictly `raw -> silver -> gold`.
- No downstream gold table may query raw directly.
- Silver tables enforce typing, deduplication, and null handling.
- Gold tables expose business-ready, documented metrics and dimensions.

## Naming & SQL Style
- Use `snake_case` for all table and column names.
- Every gold table and column must have a description before merge.
- All incremental models must be idempotent on re-run for the same partition/date range.
