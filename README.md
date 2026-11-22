# cg-harness — User Guide

`cg-harness` is a project-agnostic **Antigravity plugin** for teams building and maintaining data and AI applications (GCS, BigQuery, Cloud Composer, and Gemini Enterprise agents). It wraps everyday engineering work in gated workflows, requirement traceability, behavioural evals, and early-warning safety hooks—without committing any harness files into your application repository.

---

## 1. Prerequisites

- **Antigravity CLI (`agy`)** installed locally (`agy --version`).
- **Python 3.10+** (standard library only for hooks and checkers).
- **GitHub CLI (`gh`)** authenticated with a fine-grained PAT scoped to your target repo (`gh auth login`).
- **Google Cloud CLI (`gcloud` / `bq`)** configured for your **dev/sandbox GCP project** (never production).

## 2. Install & Initialize

1. **Install the plugin globally:**
   ```bash
   agy plugin install /path/to/cg-harness
   agy plugin list
   ```
2. **Create the dev-only agent service account (once per dev GCP project):**
   ```bash
   ./scripts/bootstrap-agent-sa.sh <DEV_PROJECT_ID> <YOUR_EMAIL>
   ```
   Then run the two `gcloud` impersonation commands printed by the script so all agent GCP calls run as `cg-harness-agent@<DEV_PROJECT_ID>` with zero production access.
3. **Initialize your application repository:**
   Open your application repo in Antigravity and run:
   ```text
   /cg-init
   ```
   `/cg-init` scaffolds `.cg/overlay/` and `.cg/runs/`, adds `.cg/` to `.git/info/exclude` (never touching your repo's `.gitignore`), sets `DO_NOT_TRACK=1`, and runs `env-check`.
4. **Populate your project overlay (`.cg/overlay/`):**
   - `platform.yaml` — choose adapters (`local` or `github-issues`, `cloud-build` or `local`, etc.) and dev project/dataset IDs.
   - `allowlists.yaml` — list allowed dev GCP projects, datasets, buckets, Composer environments, and protected git branches.
   - `standards.md` & `glossary.md` — your team's SQL/layer rules and business definitions.
   - `golden/questions.yaml` — golden business questions paired with SQL assertions on gold tables.
5. **Verify setup:**
   ```text
   /cg-status
   ```

## 3. Day-to-Day Workflows

All harness commands use the `cg-` prefix so they never collide with built-in Antigravity commands.

### Change Tier (Bugs & Small Features)
- **`/cg-ticket-capture`** — Turn a brainstorm into a structured ticket brief (`brief.json`), run `ready-check` and `secret-scan`, confirm, and post to your tracker.
- **`/cg-fix-bug`** — Reproduce the defect first (failing test or golden assertion), write a scoped `plan.json`, pause for **Gate 1 (Plan Approval)**, fix in a fresh `builder` session, run checks + independent `reviewer`, open a PR (`cg/<KEY>`) for **Gate 2 (Human PR Review)**, and write `run-record.json`.
- **`/cg-ship-change`** — Same gated flow for small features (new column, mapping, or assertion), running the full golden assertion set before review.

### Project Tier (Greenfield Source Onboarding)
- **`/cg-spec`** — Profile dev data and write `spec.json` with `R-01, R-02, ...` requirement IDs, critiqued in a fresh `critic` session before approval.
- **`/cg-design`** — Produce ADRs covering layer models, DAG structure, agent-to-data connection, and dev cost estimate.
- **`/cg-plan`** — Break the design into single-session work units (`plan.json`) verified by `traceability_check.py`.
- **`/cg-build-wave <section>`** — Execute one plan section unit by unit through `/cg-ship-change`.
- **`/cg-integrate`** — Validate/run the full source end to end with reconciliation, full golden evals, and cost check.

### Session Recovery
- **`/cg-recover`** — If a session is interrupted or hits the context budget, resume cleanly from `.cg/runs/<KEY>/handoff.json`.

## 4. Safety Controls

- **Zero production access:** Enforced by IAM (`cg-harness-agent`) and early-warning `prod-guard`.
- **No test weakening & strict scope:** Enforced locally by `test-guard`/`scope-guard` hooks and independently by `checks/test_tamper.py` and `checks/scope_check.py`.
- **Human gates:** Gate 1 (Implementation Plan with Request Review) and Gate 2 (PR review by another team member) are mandatory and recorded in `handoff.json` and `run-record.json`.
