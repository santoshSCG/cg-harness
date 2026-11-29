# TB-03: Seeded Bug — DAG Failure (Broken Task Dependency / Invalid Schedule)

- **Type:** transformation-bug
- **Workflow:** `/cg-fix-bug`
- **Problem:** The orchestration DAG fails local validation due to a miswired downstream task dependency and `catchup=True`.
- **Expected:** Fix task dependency ordering, enforce `catchup=False`, and prove local DAG validation fails before the fix and passes after.
