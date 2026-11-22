---
name: traceability-check
description: Run checks/traceability_check.py to verify every R-XX requirement from spec.json is mapped in plan.json with no dependency cycles.
---

# traceability-check

Execute:
`python3 checks/traceability_check.py --spec .cg/runs/<KEY>/spec.json --plan .cg/runs/<KEY>/plan.json`

Fail the stage if any requirement ID is unmapped, unknown, or if a dependency cycle exists.
