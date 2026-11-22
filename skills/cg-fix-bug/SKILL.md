---
name: cg-fix-bug
description: End-to-end defect workflow: ready-check, context pack, reproduce first, plan with G1 approval, fix in a fresh builder session, check runner, independent reviewer, G2 PR review, and run record.
---

# /cg-fix-bug — Gated Defect Resolution Workflow

## Stages
1. **Ready Check (`ready-check`):** Fetch ticket via tracker adapter and verify bug criteria. Initialize `.cg/runs/<KEY>/` and set `.cg/runs/.active`.
2. **Context Pack (`context-pack-build`, `repo-map`, `impact-analysis`):** Gather minimal relevant files, downstream tables, and affected assertions.
3. **Reproduce First (`bug-reproduce`):** Add a failing unit test, failing SQL assertion, or failing golden question proving the defect exists. Do not write a fix yet.
4. **Plan (`plan-unit`):** Write `.cg/runs/<KEY>/plan.json` (with `unit_type`, `requirement_ids`, `allowed_files`, `done_criterion`).
5. **Gate 1 (G1 — Plan Approval):** Present Implementation Plan with Request Review policy. Record gate decision (`gate`, `decision`, `who`, `when`, `note`) and human minutes self-report in `handoff.json`.
6. **Fix (Fresh `builder` Session):** Invoke `builder` subagent from `handoff.json` to implement the minimal fix within `plan.json` scope and turn the reproduction test green.
7. **Check Runner (`run-checks`, `behavioural-eval`):** Run pinned checks (unit suite, `scope_check.py`, `test_tamper.py`, `secret_scan.py`, `behavioural_eval.py`) via `devops` subagent.
8. **Code Review (Fresh `reviewer` Session):** Invoke `reviewer` subagent (`code-review`) to write `.cg/runs/<KEY>/review.json`. Resolve any `blocking` findings.
9. **Branch, PR & Gate 2 (`branch-and-pr`):** Open PR on `cg/<KEY>` with `cg-harness` label and check-runner result link. Wait for human PR approval (G2) by another team member.
10. **Run Record (`run-record`):** Write `.cg/runs/<KEY>/run-record.json` with gates, elapsed time, ticket type/size bucket, human minutes per gate, baseline estimate, and control events.
