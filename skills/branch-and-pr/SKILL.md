---
name: branch-and-pr
description: Create a cg/ branch, commit scoped changes, push, and open a PR with the cg-harness label and check-runner result link.
---

# branch-and-pr

Call the version-control adapter (`vcs-git-gh`):
1. Ensure branch starts with `cg/` (never push to protected branches, never force push).
2. Confirm `git status` contains zero `.cg/` files and only files within `plan.json`.
3. Open the PR with label `cg-harness`, summarizing `requirement_ids`, check-runner result link, and review notes.
