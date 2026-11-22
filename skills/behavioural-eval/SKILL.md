---
name: behavioural-eval
description: Execute golden questions and SQL data assertions against dev/sandbox gold tables via the eval-target adapter.
---

# behavioural-eval

1. Load assertions from `.cg/overlay/golden/questions.yaml` (or sandbox JSON assertions).
2. Run `eval-bigquery-sql` (and agent API eval if configured).
3. Fail if any existing assertion regresses or any new bug-reproduction assertion stays red.
4. Record `pass_rate` for `run-record.json`.
