---
name: agent-scaffold
description: Scaffold an AI agent and its connection to curated gold data through the agent-platform adapter (Gemini Enterprise).
---

# agent-scaffold

1. Confirm gold tables pass `agent-ready-data` checks and Knowledge Catalog context is curated (`curate-context`).
2. Configure the agent connection through `agent-platform-gemini` (using UI/data-level fallback if no programmatic API route exists).
3. Wire golden questions from `.cg/overlay/golden/questions.yaml` into `behavioural-eval`.
