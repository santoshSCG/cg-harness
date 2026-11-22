---
name: brief-write
description: Distill a brainstorm into a structured brief.json (problem, agreed direction, constraints, open questions) without writing an implementation plan.
---

# brief-write

Write `.cg/runs/<KEY>/brief.json` conforming to `schemas/brief.schema.json`:
- Capture the problem, agreed direction, explicit constraints, and open questions.
- Classify `ticket_type` (`source-onboarding`, `transformation-bug`, `wrong-answer`, or `small-feature`).
- Do **not** include implementation details or file-level plans.
