# Maintaining cg-harness (AI Engineer Guide)

This guide is for AI engineers maintaining and extending the `cg-harness` Antigravity plugin repository.

---

## 1. Non-Negotiable Invariants

1. **Strictly project-agnostic:** Never commit customer names, GCP project IDs, dataset names, bucket names, or tool URLs anywhere in this repository. Project values live exclusively in `.cg/overlay/` created at runtime by `/cg-init`.
2. **Extend, never edit vendored skills:** Upstream Google Data Agent Kit (DAK) skills live in `vendor/dak/upstream/` and are copied into `skills/` by `scripts/sync-dak.sh`. Never hand-edit vendored skill bodies—put harness rules in companion skills (`cg-dag-rules`, `cg-transform-rules`, `agent-ready-data`) or patch files in `vendor/dak/patches/`.
3. **Hooks are early warnings only:** Every safety control enforced by a hook in `hooks/` must have an independent guarantee (IAM, branch protection, or a deterministic checker in `checks/`).
4. **Strict validation on every commit:** `scripts/pre-commit.sh` (`unittest` + `agy plugin validate . --strict`) must pass with zero errors.
5. **Gate 2 separation of duties:** Gate 2 (PR review and merge) **must** be decided by a different person from the developer who ran the workflow. Record the actual git user or GitHub login in `gates[].who` (never `"human"`). Enforce this independently in GitHub branch protection (require at least 1 approving review from a non-author, dismiss stale reviews, and disable administrator bypass).

## 2. Repository Structure

| Path | Responsibility |
| --- | --- |
| `plugin.json`, `mcp_config.json` | Antigravity plugin manifest and global managed MCP endpoints (`dak-bigquery`, `dak-gcs`, `dak-kc`). Regional MCP endpoints (`dak-composer`, `dak-dataform`) stay in `templates/overlay/mcp-regional.json`. |
| `rules/AGENTS.md` | Always-on precedence (`controls > craft & overlay > DAK > Ponytail`) and mandatory delivery rules. |
| `agents/` | 4 fresh-session subagent profiles: `builder.md`, `reviewer.md`, `critic.md`, `devops.md`. |
| `skills/` | Flat `<skill-name>/SKILL.md` directories. Workflow commands are prefixed `cg-` to avoid collisions with built-in Antigravity commands (e.g., `/plan`). |
| `skill-map.yaml` | Core `unit_type -> craft skills` mapping (must stay aligned with `unit_type` enum in `schemas/plan.schema.json`). |
| `schemas/` | 8 JSON Schemas (`brief`, `spec`, `plan`, `impact`, `test-report`, `review`, `handoff`, `run-record`). |
| `hooks.json`, `hooks/` | 14 stdlib-only Python hooks (10 Tier 1 + 4 Tier 2) reading allowlists/limits from `.cg/overlay/`. |
| `checks/` | Deterministic check-runner scripts (`scope_check.py`, `test_tamper.py`, `secret_scan.py`, `traceability_check.py`, `behavioural_eval.py`) and pinned `cloudbuild.yaml`. |
| `scripts/` | `sync-dak.sh` (DAK v1.3.0 sync), `bootstrap-agent-sa.sh` (dev SA setup), `pre-commit.sh` (local gate). |
| `sandbox/`, `tests/`, `evals/` | Synthetic repo/DAG for testing, `unittest` suite, and workflow/skill eval specs. |
| `logs/` | Captured test and plugin validation logs. |

## 3. Common Maintenance Tasks

### Adding or Updating a Skill
1. Create `skills/<skill-name>/SKILL.md` with YAML frontmatter (`name`, `description`).
2. If it is a craft skill for a work unit, map it in `skill-map.yaml`.
3. If it makes a machine-checkable claim, add a deterministic checker in `checks/` with unit tests in `tests/`.
4. Run `./scripts/pre-commit.sh`.

### Updating Vendored DAK Skills
1. Update `DAK_TAG` or the `SKILLS` array in `scripts/sync-dak.sh`.
2. Run `./scripts/sync-dak.sh`. The script clones upstream, neutralizes `description:` frontmatter so skills only load when pinned, and applies any `.patch` files in `vendor/dak/patches/` (failing loudly on conflict).
3. Verify `agy plugin validate . --strict` passes.

### Adding a Hook or Checker
1. Keep hook scripts **Python stdlib-only** (import helpers from `hooks/_common.py`) so they run fast with zero virtualenv dependency.
2. Register the hook in `hooks.json`.
3. Add a unit test in `tests/test_tier1_hooks.py` or `tests/test_tier2_hooks.py` proving it fires on violation (exit code `2`) and allows valid input (exit code `0`).
4. Add or update the backing deterministic checker in `checks/` and prove it catches the violation with hooks disabled in `tests/test_checkers.py`.

### Updating JSON Schemas
1. Edit the schema in `schemas/`.
2. Update `tests/test_schemas.py` to enforce any new required fields or enums.
3. If `plan.schema.json` `unit_type` enum changes, update `skill-map.yaml` to match (enforced by `test_skill_map_covers_plan_unit_types`).

## 4. Antigravity Hook Platform Truth (Verified B4)

- **IDE & CLI:** Plugin hooks **do fire in Antigravity IDE** when `hooks.json` uses the official named-hook schema (`{"cg-harness": {"SessionStart": [...], "PreToolUse": [...], "PostToolUse": [...], "Stop": [...]}}`).
- **Paths & CWD:** Hooks execute with CWD set to the plugin root (`PLUGIN_ROOT` env var is set, not interpolated into `command`), so commands must use relative paths (`python3 ./hooks/<script>.py`).
- **Strict protojson output:** Antigravity unmarshals hook stdout via `protojson` and rejects unknown keys. `_common.py` detects live Antigravity payloads (`conversationId` / `toolCall` / `workspacePaths`) and emits only protojson-valid fields (`{"decision": "allow"|"deny"|"ask", "reason": "..."}` for `PreToolUse`, `{}` for `PostToolUse`, `{"decision": "continue", "reason": "..."}` for `Stop`).
- **Stop semantics:** `Stop` fires at the end of every agent turn (`terminationReason: "NO_TOOL_CALL"`), not only on window close.

## 5. Verification & Release Checklist

Before committing or tagging a release:
```bash
./scripts/pre-commit.sh
python3 -c "import sys; sys.path.insert(0, 'sandbox/tests'); import test_transform; test_transform.test_deduplication_and_region_normalization()"
python3 sandbox/dags/sandbox_orders_dag.py
```
- Confirm `git status` shows no `.cg/` files or customer/project strings.
- Update `CHANGELOG.md` and bump `version` in `plugin.json` for releases.
