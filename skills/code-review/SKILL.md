---
name: code-review
description: Run an independent code review in the reviewer subagent and output structured findings to review.json.
---

# code-review

Executed by the `reviewer` subagent in a fresh session:
1. Inspect git diff, `plan.json`, `test-report.json`, and `.cg/overlay/standards.md`.
2. Verify requirement coverage, scope discipline, test integrity, and data safety.
3. Write `.cg/runs/<KEY>/review.json` conforming to `schemas/review.schema.json`.
4. Set `approved: false` if any `blocking` finding exists.
