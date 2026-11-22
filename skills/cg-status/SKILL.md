---
name: cg-status
description: Report cg-harness workspace health, overlay validity, active run folder state, latest handoff, and hook readiness.
---

# /cg-status — Workspace & Run Status

Inspect the current workspace and report a concise health summary.

## Steps

1. **Overlay & Exclude Check:**
   - Verify `.cg/overlay/platform.yaml` and `.cg/overlay/allowlists.yaml` exist.
   - Verify `.cg/` is listed in `.git/info/exclude` and not tracked by `git status`.
2. **Environment Check:**
   - Run `hooks/env_check.py` and report pass/fail.
   - Confirm `DO_NOT_TRACK=1`.
3. **Active Run Inspection:**
   - Check `.cg/runs/.active` and list all run folders under `.cg/runs/`.
   - For the active run (if any), display `ticket_key`, `workflow`, `stage`, `status`, `active_unit_id`, last gate decision, and `next_action` from `handoff.json`.
4. **Output:** Present a compact status table and suggest the next command (e.g., `/cg-init`, `/cg-recover`, or the active workflow).
