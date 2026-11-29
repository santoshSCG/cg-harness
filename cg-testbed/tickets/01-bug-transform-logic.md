# TB-01: Seeded Bug — Transform Logic (Discount Calculation)

- **Type:** transformation-bug
- **Workflow:** `/cg-fix-bug`
- **Problem:** Net revenue in the silver/gold transform adds `discount_amount` instead of subtracting it when `net_revenue` is recomputed from `gross_revenue` and `discount_amount`.
- **Expected:** `net_revenue = ROUND(gross_revenue - discount_amount, 2)`. Reproduce with a failing unit test or SQL assertion before fixing.
