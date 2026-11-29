# TB-04: Seeded Bug — Wrong Agent Answer (Regional Net Revenue Mismatch)

- **Type:** wrong-answer
- **Workflow:** `/cg-fix-bug`
- **Problem:** Asking for total weekly net revenue by region returns an overstated figure because cancelled/null-unit rows or unparsed date formats are mis-aggregated in the gold table.
- **Expected:** Add the failing golden question + SQL assertion to `.cg/overlay/golden/questions.yaml` first, then fix the gold aggregation so all golden assertions pass.
