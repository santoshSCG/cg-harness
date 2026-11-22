# Changelog

## 0.1.0 (2026-11-22)
- Initial field-test release covering Milestones 1–4:
  - Plugin skeleton, `skill-map.yaml`, 4 agent profiles, 8 JSON schemas.
  - 14 hooks (10 Tier 1 + 4 Tier 2) with full unit test coverage.
  - Deterministic check runner (`scope_check.py`, `test_tamper.py`, `secret_scan.py`, `traceability_check.py`, `behavioural_eval.py`, `cloudbuild.yaml`).
  - Change-tier (`/cg-ticket-capture`, `/cg-fix-bug`, `/cg-ship-change`) and project-tier (`/cg-spec`, `/cg-design`, `/cg-plan`, `/cg-build-wave`, `/cg-integrate`) workflows.
  - 18 vendored Google Data Agent Kit v1.3.0 skills + Ponytail + `bootstrap-agent-sa.sh`.
