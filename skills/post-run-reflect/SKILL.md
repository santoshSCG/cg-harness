---
name: post-run-reflect
description: Run checks/flywheel_extract.py after a workflow completes to propose human-approved additions to .cg/overlay/standards.md, golden/questions.yaml, and tests/, then suggest /learn.
---

# post-run-reflect (Quality Flywheel)

1. Run `python3 checks/flywheel_extract.py --run-dir .cg/runs/<KEY> --runs-root .cg/runs --overlay-dir .cg/overlay`.
2. Present `.cg/runs/<KEY>/flywheel-proposals.md` to the human for explicit approve / reject / defer per proposal ID (`FP-001`, ...).
3. **Zero silent writes:** Never modify `.cg/overlay/` or `tests/` unless the human explicitly approves a proposal ID.
4. Apply only approved proposals, update `status` in `flywheel-proposals.json`, record counts in `run-record.json` (`flywheel_proposals`), and suggest `/learn` to persist the lesson.
