---
name: run-record
description: Write run-record.json with timestamp-derived gate minutes, wall_clock_minutes, baseline_source, routing_policy, token_usage, flywheel_proposals, control events, and cost, then invoke post-run-reflect.
---

# run-record

Assemble `.cg/runs/<KEY>/run-record.json` conforming to `schemas/run-record.schema.json`:
- **Honest gate metrics (timestamp-only):** For every gate, record `gate_presented_at` from the hook at the moment the gate is shown (`presented_at_source: "hook"`; use `"artefact_mtime"` only for historical reconstructions) and `gate_decided_at` when decided. Compute `human_minutes = round((gate_decided_at - gate_presented_at) / 60, 1)` (the gate window). If either timestamp is missing, record `null` — never invent a value. Keep optional `self_report_minutes` uncapped as context only; never add `self_report_minutes` into headline totals.
- **Wall-clock & baseline:** Record `wall_clock_minutes` (first artefact written to PR merged, or `null` if not yet merged), `baseline_estimate_minutes` (`null` if unmeasured), and `baseline_source` (`"measured"` | `"estimate"`).
- **Identity & telemetry:** Copy `gates` from `handoff.json` with real `who` (git user or GitHub login, never `"human"`). Record `ticket_type`, `size_bucket`, `files_touched`, `reopened_14d`, `routing_policy`, `token_usage`, `elapsed_seconds`, `first_pass_check_passed`, `review_rounds`, `blocking_findings`, `golden_pass_rate`, `control_events`, and `cost_usd` (`null` if no measured billing source).
- Invoke `post-run-reflect` and record accepted/rejected/deferred counts in `flywheel_proposals`.
