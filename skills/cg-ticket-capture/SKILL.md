---
name: cg-ticket-capture
description: Turn a brainstorm into a structured ticket brief (problem, agreed direction, constraints, open questions), run ready-check and secret scan, confirm with the human, and post via the tracker adapter.
---

# /cg-ticket-capture — Capture Ticket Brief

## Stages
1. **Draft Brief (`brief-write`):** Distill the brainstorm into `.cg/runs/<KEY>/brief.json` conforming to `schemas/brief.schema.json` (problem, agreed direction, constraints, open questions — **no implementation plan**).
2. **Automated Checks:**
   - Run `ready-check` to confirm all required sections are present and testable.
   - Run `checks/secret_scan.py` on the draft brief to ensure no credentials or sensitive samples leak.
3. **Human Confirmation Gate:** Present the draft brief to the user for confirmation. Record the gate decision in `handoff.json`.
4. **Post to Tracker:** Call the configured tracker adapter (`tracker-github-issues` or `tracker-local`) to create or update the ticket.
