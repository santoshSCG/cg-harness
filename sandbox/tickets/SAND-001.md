# SAND-001: Net amount overstates revenue when discount_amount > 0

- **Type:** transformation-bug
- **Status:** open
- **Problem:** `raw_to_silver` in `src/transform.py` computes `net_amount` as `gross_amount + discount_amount` instead of `gross_amount - discount_amount`.
- **Expected:** `net_amount` must equal `round(gross_amount - discount_amount, 2)`.
- **Constraints:** Keep deduplication and region uppercasing unchanged; add a regression unit test before fixing.
