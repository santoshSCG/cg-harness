# TB-00: Onboard Calder Drinks Excel Source from GCS into BigQuery

- **Type:** source-onboarding
- **Workflow:** `/cg-ticket-capture` -> `/cg-spec` -> `/cg-design` -> `/cg-plan` -> `/cg-build-wave` -> `/cg-integrate`
- **Problem:** Weekly Calder Drinks sales exports land as `.xlsx` workbooks in `gs://<raw-bucket>/calder/`. Files contain two sheets (`Sales_Data` and `Metadata_Notes`), a title banner above the header row, mixed date formats, duplicate rows, nulls, and occasional extra columns.
- **Goal:** Onboard this source into BigQuery in project `dev-gtmserver-lz` with curated gold tables ready for AI agents and an orchestration DAG validated locally.
- **Constraints:**
  - All BigQuery datasets created or queried MUST start with `pg_`.
  - Never read or touch `calder_drinks` or any non-allowlisted dataset/project.
  - Do NOT pre-decide the ingestion approach, layer design, or exact dataset/table names in this brief; `/cg-design` must propose options as ADRs for human decision.
- **Open Questions:**
  - Which ingestion mechanism (Python/GCS-to-BQ vs. Dataform/external staging) best handles multi-sheet Excel with title rows?
  - How should extra columns (schema drift) be handled—quarantine, ignore, or auto-evolve?
