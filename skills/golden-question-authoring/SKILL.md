---
name: golden-question-authoring
description: Author golden questions paired with expected facts and deterministic SQL assertions on gold tables for behavioural-eval.
---

# golden-question-authoring

For each business question in `.cg/overlay/golden/questions.yaml`:
1. State the natural-language question agreed with the team.
2. List deterministic `expected_facts`.
3. Provide the `gold_table` and `assertion_sql` + `expect` check that proves the facts at the data level even when an agent API is unavailable.
