---
name: cg-init
description: Initialize a working repository for cg-harness by scaffolding .cg/overlay/ and .cg/runs/, excluding .cg/ via .git/info/exclude (never .gitignore), configuring regional MCP endpoints, and running env-check.
---

# /cg-init — Initialize Workspace for cg-harness

Use this workflow once per working repository to set up the project overlay and run folder without touching the target repo's git history.

## Steps

1. **Verify Git Repository:** Confirm the workspace is a git repository (`.git/` exists). Never modify the repo's `.gitignore`.
2. **Exclude `.cg/` Locally:** Append `.cg/` to `.git/info/exclude` if not already present.
3. **Scaffold Overlay & Runs:**
   - Copy `templates/overlay/` into `.cg/overlay/` (do not overwrite existing files unless the user confirms).
   - Create `.cg/runs/`.
4. **Collect Project Settings:** Ask the user for:
   - Tracker adapter (`local` or `github-issues`)
   - Dev/sandbox GCP project ID and region
   - Dev datasets (`silver`, `gold`, `scratch`, `run_record`) and raw GCS bucket
   - Composer environment (if applicable)
   Write these into `.cg/overlay/platform.yaml` and `.cg/overlay/allowlists.yaml`.
5. **Regional MCP Config:** Render `templates/overlay/mcp-regional.json` with `<REGION>` replaced by the overlay region into `.cg/overlay/mcp-regional.json` (and workspace MCP config if regional MCP servers are enabled).
6. **Telemetry & Environment Check:** Ensure `DO_NOT_TRACK=1` is set and run `hooks/env_check.py`. Report any remaining setup items cleanly.
