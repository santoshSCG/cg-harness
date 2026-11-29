---
name: code-review
description: Run an independent code review in the reviewer subagent (pro tier) and output structured findings and risk_areas to review.json.
---

# code-review

Executed by the `reviewer` subagent (`model: pro`) in a fresh session:
1. Inspect git diff, `plan.json`, `test-report.json`, and `.cg/overlay/standards.md`.
2. Verify requirement coverage, scope discipline, test integrity, dependency safety, and data safety.
3. Write `.cg/runs/<KEY>/review.json` conforming to `schemas/review.schema.json`, including `risk_areas` (`file`, `lines`, `reason`, `risk_level`) for G2 human focus.
4. Set `approved: false` if any `blocking` finding exists.
