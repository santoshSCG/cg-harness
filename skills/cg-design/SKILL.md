---
name: cg-design
description: Produce Architecture Decision Records (ADRs) covering models per layer, DAG structure, agent-to-data connection, and eval approach, verified for R-XX coverage and independent critic review.
---

# /cg-design — Architecture & ADR Stage

1. Read `.cg/runs/<KEY>/spec.json` and run `schema-mapping` + `discover-assets`.
2. Call `adr-write` to create ADRs covering transformation tooling, layer models, orchestration DAG structure, agent-to-data connection, and dev cost estimate.
3. Verify every `R-XX` requirement ID in `spec.json` is covered by a design element.
4. Invoke `artefact-critic` in a fresh `critic` subagent session.
5. Present options to human for **Choose options** gate and record the decision in `handoff.json`.
