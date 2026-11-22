---
name: artefact-critic
description: Run an independent critique of a spec, design ADR set, or plan in a fresh critic subagent session before presenting it at a human gate.
---

# artefact-critic

Always invoke the `critic` subagent in a **fresh session** (never the author's session).
Pass the upstream artefact (e.g., `brief.json` for `/cg-spec`, `spec.json` for `/cg-design`) and the candidate artefact.
Resolve all `blocking` findings before presenting the artefact at the human gate.
