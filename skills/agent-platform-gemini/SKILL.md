---
name: agent-platform-gemini
description: Platform adapter for Gemini Enterprise agents (connects to curated gold data; supports API eval when available or data-level assertion fallback).
---

# Platform Adapter: Agent Platform (Gemini Enterprise)

Implements the **Agent Platform** interface (`scaffold_agent`, `ask_question`).
- **Data-level baseline:** Always backed by `eval-bigquery-sql` assertions on gold tables.
- **Programmatic eval:** When an API/SDK route is confirmed in `.cg/overlay/platform.yaml`, send golden questions and score answers against `expected_facts`.
