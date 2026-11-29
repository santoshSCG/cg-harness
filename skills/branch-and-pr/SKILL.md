---
name: branch-and-pr
description: Run checks/triage_card.py (fail-closed), create a cg/ branch, commit scoped changes, push, and open a PR with the cg-harness label and AI Triage Review Card body.
---

# branch-and-pr

1. Run `python3 checks/triage_card.py --run-dir .cg/runs/<KEY> --repo . --branch cg/<KEY>`. **Fail closed** if `ready_for_g2` is `false`.
2. Call `vcs-git-gh`:
   - Ensure branch starts with `cg/` (never push to protected branches, never force push).
   - Confirm `git status` contains zero `.cg/` files and only files within `plan.json`.
   - Open the PR with label `cg-harness` passing `--body-file .cg/runs/<KEY>/triage-card.md`.
