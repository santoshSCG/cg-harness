# TB-05: Seeded Bug — Schema Drift (Extra Column in Weekly Excel Export)

- **Type:** transformation-bug
- **Workflow:** `/cg-fix-bug`
- **Problem:** `calder_sales_2026_w02_drift.xlsx` introduces an unexpected `promo_channel` column, causing the ingestion parser to fail or misalign columns.
- **Expected:** Reproduce with a failing test using the drift workbook, then update ingestion to handle extra columns safely according to the approved ADR.
