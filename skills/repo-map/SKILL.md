---
name: repo-map
description: Generate a concise module, SQL model, DAG, and test dependency map of the working repository.
---

# repo-map

Scan the repository layout (excluding `.git/` and `.cg/`) and summarize:
- Source directories and key modules/models (raw, silver, gold)
- Orchestration DAGs and agent configs
- Test suites and golden assertion locations
Output a compact map for `context-pack-build`.
