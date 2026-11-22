---
name: cg-spec
description: Produce a build specification (spec.json) with data contract, medallion layer rules, golden questions, and R-XX requirement IDs, evaluated by deterministic checks, an independent critic, and a human gate.
---

# /cg-spec — Build Specification Stage

1. Read `.cg/runs/<KEY>/brief.json` and run `source-profiling` + `discover-assets` on the dev/sandbox source.
2. Call `spec-write` and `golden-question-authoring` to produce `.cg/runs/<KEY>/spec.json` conforming to `schemas/spec.schema.json` with unique `R-01, R-02, ...` requirement IDs.
3. Run deterministic checks (every brief constraint addressed; every acceptance criterion testable).
4. Invoke `artefact-critic` in a fresh `critic` subagent session to check for gaps and contradictions.
5. Present spec to human for **Approve spec** gate and record the decision in `handoff.json`.
