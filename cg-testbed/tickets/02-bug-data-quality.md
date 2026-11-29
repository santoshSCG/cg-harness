# TB-02: Seeded Bug — Data Quality (Duplicates & Null Regions)

- **Type:** transformation-bug
- **Workflow:** `/cg-fix-bug`
- **Problem:** Duplicate `(store_id, sku_id, week_start)` rows and null `region` values leak into the silver/gold layers, inflating weekly totals and causing null group keys.
- **Expected:** Deduplicate on `(store_id, sku_id, week_start)` and coalesce null `region` to `'UNKNOWN'`. Reproduce with a failing DQ assertion first.
