---
name: cg-build-wave
description: Execute one section of plan.json unit by unit (or in parallel via native /swarm + workspace share when eligible), verifying per-unit checks, independent review, and cross-section assertions.
---

# /cg-build-wave — Section Execution Wave

1. Read `.cg/runs/<KEY>/plan.json` and run `python3 checks/parallel_check.py --plan .cg/runs/<KEY>/plan.json --section <section>`.
2. **Sequential Fallback (`wave.mode == "sequential"`):** Run units one-by-one via `/cg-ship-change`.
3. **Parallel Swarm Mode (`wave.mode == "swarm"`):**
   - Verify G1 approval is recorded in `handoff.json` and `.cg/` is excluded in `.git/info/exclude`.
   - Spawn one `builder-<unit_id>` worker per unit via `swarm{action: "add", workspace: "share", model: <unit_type default_model_tier>}` with `CG_UNIT_ID=<unit_id>`, exact `allowed_files`, and single-writer rule (builders never edit `handoff.json` or `run-record.json`).
   - Spawn an independent `reviewer-<section>` worker (`model: "pro"`, `workspace: "inherit"`) to audit every unit's diff and per-worktree `checks/scope_check.py --unit-id <id>`.
   - Land verified worktree commits sequentially onto `cg/<KEY>`, run combined unit tests + `behavioural-eval`, and run `post-run-reflect`.
4. Tip: For unattended multi-unit waves after G1 approval, pair with `/goal`.
