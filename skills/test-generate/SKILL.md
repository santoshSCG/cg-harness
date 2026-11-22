---
name: test-generate
description: Write deterministic unit and edge-case tests for changed code and SQL models without weakening existing assertions.
---

# test-generate

For every changed module or SQL transformation:
- Add unit tests covering happy path, nulls, duplicates, boundary values, and idempotency.
- Use `synthetic-test-data` for realistic, non-sensitive fixtures.
- Never remove assertions or add skip markers to existing tests.
