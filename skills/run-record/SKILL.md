---
name: run-record
description: Write the field-test metrics run-record.json (gates, ticket type, size bucket, human minutes per gate, baseline estimate, reopened_14d, control events, and cost).
---

# run-record

Assemble `.cg/runs/<KEY>/run-record.json` conforming to `schemas/run-record.schema.json`:
- Copy `gates` from `handoff.json`.
- Record `ticket_type`, `size_bucket`, `files_touched`, `human_minutes_per_gate` (from gate self-reports), `baseline_estimate_minutes`, and `reopened_14d` (`null` until 14-day follow-up).
- Compute `elapsed_seconds` (`agent` and `wait`) from `run.log`.
- Include `first_pass_check_passed`, `review_rounds`, `blocking_findings`, `golden_pass_rate`, `control_events`, and `cost_usd`.
