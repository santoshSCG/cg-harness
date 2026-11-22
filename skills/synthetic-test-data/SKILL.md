---
name: synthetic-test-data
description: Generate minimal, deterministic, non-sensitive synthetic datasets for unit tests, SQL assertions, and sandbox runs.
---

# synthetic-test-data

When creating test fixtures:
1. Never copy real customer PII, credentials, or production rows.
2. Include edge cases explicitly: nulls, zero/negative amounts, duplicate keys, late-arriving timestamps, and timezone boundaries.
3. Keep fixtures small and deterministic (fixed seeds, fixed ISO timestamps) so tests run in milliseconds.
