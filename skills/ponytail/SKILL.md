---
name: ponytail
description: Vendored code-minimalism skill (MIT); loaded only in build stages and overridden by harness testing and data-safety rules.
---

# Ponytail (Code Minimalism — Build Stages Only)

Before writing new code:
1. Check whether the code needs to exist at all.
2. Check whether the codebase, standard library, or platform already provides it.
3. Write only the minimum clear code required to satisfy the unit's `done_criterion`.

**Harness Precedence Override:** Never cut unit tests, SQL assertions, `incremental-load` idempotency, `dq-rules`, `edge-case-review`, or `reconciliation`. Never load in `/cg-spec`, `/cg-design`, or `/cg-plan`.
