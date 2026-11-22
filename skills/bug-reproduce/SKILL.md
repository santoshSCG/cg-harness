---
name: bug-reproduce
description: Reproduce a defect with a failing unit test, failing SQL assertion, or failing golden question before writing any fix.
---

# bug-reproduce

1. Read the ticket symptom and context pack.
2. Write the smallest deterministic failing test (or add the failing golden question + SQL assertion for a wrong-answer bug).
3. Run the test and record the exact failing output in `.cg/runs/<KEY>/handoff.json`.
4. **Never fix the bug in this stage.** Only prove the failure is reproducible.
