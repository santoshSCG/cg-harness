---
name: cg-recover
description: Inspect an interrupted or abandoned cg-harness run folder (.cg/runs/<KEY>/), validate its handoff.json and plan.json, and resume cleanly in a fresh session.
---

# /cg-recover — Recover Interrupted Run

Use this workflow when a session ended unexpectedly, hit a context budget limit, or was abandoned mid-stage.

## Steps

1. **Locate Run Folder:** Read `.cg/runs/.active` (or ask the user which `<KEY>` under `.cg/runs/` to recover).
2. **Validate State Files:**
   - Read `.cg/runs/<KEY>/handoff.json` and check required fields (`ticket_key`, `workflow`, `stage`, `status`, `completed_steps`, `next_action`, `gates`, `updated_at`).
   - If `handoff.json` is missing or corrupt, reconstruct minimal state from `plan.json`, `run.log`, and `git status`, then write a fresh `handoff.json` with `status: "in-progress"`.
3. **Verify Working Tree:** Run `git status` and compare modified files against `plan.json` scope. Flag any unexpected edits before proceeding.
4. **Resume:** Summarize completed steps, recorded gates, and `next_action`, then invoke the appropriate subagent (`builder`, `reviewer`, `critic`, or `devops`) in a fresh session to continue from `next_action`.
