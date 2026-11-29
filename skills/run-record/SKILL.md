---
name: run-record
description: Write run-record.json (gates, metrics, routing_policy, token_usage, flywheel_proposals, control events, cost) and invoke post-run-reflect.
---

# run-record

Assemble `.cg/runs/<KEY>/run-record.json` conforming to `schemas/run-record.schema.json`:
- Copy `gates` from `handoff.json`.
- Record `ticket_type`, `size_bucket`, `files_touched`, `human_minutes_per_gate`, `baseline_estimate_minutes`, `reopened_14d`, `routing_policy`, and `token_usage` (aggregated from `run.log`).
- Compute `elapsed_seconds` (`agent` and `wait`) from `run.log`.
- Include `first_pass_check_passed`, `review_rounds`, `blocking_findings`, `golden_pass_rate`, `control_events`, and `cost_usd`.
- Invoke `post-run-reflect` and record accepted/rejected/deferred counts in `flywheel_proposals`.
