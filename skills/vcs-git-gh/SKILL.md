---
name: vcs-git-gh
description: Platform adapter for git and GitHub PR operations using local gh auth login with a fine-grained PAT.
---

# Platform Adapter: Version Control (`git` + `gh`)

Implements the **Version Control** interface (`branch`, `commit`, `push`, `open_pr`, `read_pr_status`).

## Operations
- **branch(key):** `git checkout -b cg/<key>` (must match `allowed_branch_prefixes` in `.cg/overlay/allowlists.yaml`).
- **commit(msg):** Stage only files in `plan.json` scope; never stage `.cg/`.
- **push(key):** `git push -u origin cg/<key>` (never force push; never push to protected branches).
- **open_pr(key, title, body):** `gh pr create --title "<title>" --body-file <file> --label cg-harness` (include check-runner result link in body).
- **read_pr_status(pr):** `gh pr view <pr> --json state,reviewDecision,reviews,statusCheckRollup`.
