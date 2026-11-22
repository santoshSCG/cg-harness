---
name: cg-ship-change
description: Gated workflow for small features or data changes (new source mapping, gold column, or assertion) with G1 plan approval, fresh-session build, full behavioural evals, independent review, and G2 PR approval.
---

# /cg-ship-change — Gated Small Change Workflow

## Stages
1. **Ready Check (`ready-check`):** Fetch ticket via tracker adapter and verify story criteria. Initialize `.cg/runs/<KEY>/`.
2. **Context Pack & Impact (`context-pack-build`, `impact-analysis`):** Identify affected models, downstream gold tables, and golden assertions.
3. **Plan (`plan-unit`):** Write `.cg/runs/<KEY>/plan.json` with `unit_type`, `requirement_ids`, `allowed_files`, and `done_criterion`.
4. **Gate 1 (G1 — Plan Approval):** Present Implementation Plan with Request Review. Record gate decision and human minutes self-report in `handoff.json`.
5. **Build (Fresh `builder` Session):** Invoke `builder` subagent; load craft skills for `unit_type` from `skill-map.yaml`; implement change + tests (`test-generate`, `synthetic-test-data`).
6. **Check Runner & Behavioural Evals (`run-checks`, `behavioural-eval`):** Run full suite, `scope_check.py`, `test_tamper.py`, `secret_scan.py`, and the full golden assertion set.
7. **Code Review (Fresh `reviewer` Session):** Invoke `reviewer` subagent to write `review.json`.
8. **Branch, PR & Gate 2 (`branch-and-pr`):** Open PR on `cg/<KEY>` with `cg-harness` label; await human G2 review.
9. **Run Record (`run-record`):** Write `.cg/runs/<KEY>/run-record.json`.
