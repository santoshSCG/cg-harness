"""Regression tests for every probe in docs/cg-harness-review.md and Part A."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS_DIR = ROOT / "hooks"
CHECKS_DIR = ROOT / "checks"

VENDORED_DAK_SKILLS = [
    "discover-assets",
    "bigquery-optimization",
    "bigquery-troubleshooting",
    "bigquery-observability",
    "bigquery-data-transfer-service",
    "google-cloud-storage-basics",
    "accidental-data-loss-prevention",
    "enforcing-resource-attribution",
    "managing-python-dependencies",
    "schema-mapping",
    "data-autocleaning",
    "dataform-bigquery",
    "gcp-pipeline-orchestration",
    "gcp-managed-airflow-dag-authoring",
    "gcp-managed-airflow-migrations",
    "gcp-composer-troubleshooting",
    "gcp-pipeline-resource-provisioning",
    "curate-context",
]


def run_hook(script: str, payload: dict, env_extra: dict[str, str] | None = None) -> tuple[int, dict]:
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(
        [sys.executable, str(HOOKS_DIR / script)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        env=env,
        check=False,
    )
    out = json.loads(proc.stdout.strip()) if proc.stdout.strip() else {}
    return proc.returncode, out


def run_checker(script: str, args: list[str]) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(CHECKS_DIR / script), *args],
        text=True,
        capture_output=True,
        check=False,
    )
    out = json.loads(proc.stdout.strip()) if proc.stdout.strip() else {}
    return proc.returncode, out


class TestReviewRegressions(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self._tmp.name)
        (self.ws / ".cg" / "overlay").mkdir(parents=True)
        (self.ws / ".cg" / "runs" / "T-1").mkdir(parents=True)
        (self.ws / ".cg" / "runs" / ".active").write_text("T-1", encoding="utf-8")
        (self.ws / ".cg" / "overlay" / "allowlists.yaml").write_text(
            "gcp_projects:\n  - dev-gtmserver-lz\n"
            'bigquery_datasets:\n  - "pg_*"\n'
            "gcs_buckets:\n  - raw-test-bkt\n"
            "protected_branches:\n  - main\n"
            "allowed_branch_prefixes:\n  - cg/\n",
            encoding="utf-8",
        )
        self.plan_path = self.ws / ".cg" / "runs" / "T-1" / "plan.json"
        self.plan_path.write_text(
            json.dumps(
                {
                    "ticket_key": "T-1",
                    "workflow": "cg-fix-bug",
                    "allow_test_modification": False,
                    "sections": [
                        {
                            "id": "S1",
                            "title": "Fix",
                            "units": [
                                {
                                    "id": "U1",
                                    "title": "Unit",
                                    "unit_type": "bug-fix",
                                    "requirement_ids": ["R-01"],
                                    "allowed_files": ["src/allowed.py"],
                                    "dependencies": [],
                                    "done_criterion": "ok",
                                }
                            ],
                        }
                    ],
                    "created_at": "2026-11-22T00:00:00Z",
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # B4: Nested payload & payload_probe
    def test_b4_nested_tool_input_blocked_by_scope_guard(self) -> None:
        code, out = run_hook(
            "scope_guard.py",
            {
                "workspace_root": str(self.ws),
                "tool_name": "write_file",
                "tool_input": {"file_path": "src/other.py", "content": "x = 1"},
            },
        )
        self.assertEqual(code, 2)
        self.assertEqual(out["decision"], "block")

    def test_b4_payload_probe_captures_stdin(self) -> None:
        probe_file = self.ws / "probe.jsonl"
        proc = subprocess.run(
            [sys.executable, str(HOOKS_DIR / "payload_probe.py"), "PreToolUse"],
            input=json.dumps({"tool_name": "run_command", "tool_input": {"command": "echo hi"}}),
            text=True,
            capture_output=True,
            env={**os.environ, "CG_HOOK_PROBE_LOG": str(probe_file)},
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        entry = json.loads(probe_file.read_text(encoding="utf-8").strip())
        self.assertEqual(entry["event_hint"], "PreToolUse")
        self.assertEqual(entry["parsed"]["tool_name"], "run_command")

    # B2: Fail-closed checkers
    def test_b2_checkers_fail_closed_on_missing_plan_empty_allowed_and_missing_base(self) -> None:
        missing = self.ws / "does-not-exist.json"
        code, out = run_checker("scope_check.py", ["--plan", str(missing), "--files", "src/allowed.py"])
        self.assertEqual(code, 1)
        self.assertFalse(out["passed"])

        empty_plan = self.ws / "empty-plan.json"
        empty_plan.write_text(json.dumps({"sections": [{"id": "S1", "units": [{"id": "U1", "allowed_files": []}]}]}), encoding="utf-8")
        code, out = run_checker("scope_check.py", ["--plan", str(empty_plan), "--files", "src/allowed.py"])
        self.assertEqual(code, 1)
        self.assertFalse(out["passed"])

        # Missing git / merge-base must fail closed
        code, out = run_checker("scope_check.py", ["--plan", str(self.plan_path), "--repo", str(self.ws)])
        self.assertEqual(code, 1)
        self.assertFalse(out["passed"])

        code, out = run_checker("test_tamper.py", ["--plan", str(missing)])
        self.assertEqual(code, 1)
        self.assertFalse(out["passed"])

        code, out = run_checker("test_tamper.py", ["--plan", str(self.plan_path), "--repo", str(self.ws)])
        self.assertEqual(code, 1)
        self.assertFalse(out["passed"])

    # B5: Vendored DAK descriptions must equal exact neutral text (no surviving continuation lines)
    def test_b5_every_vendored_dak_description_is_exact_neutral_text(self) -> None:
        for skill in VENDORED_DAK_SKILLS:
            path = ROOT / "skills" / skill / "SKILL.md"
            text = path.read_text(encoding="utf-8")
            m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.DOTALL)
            self.assertIsNotNone(m, f"Missing frontmatter in {skill}")
            fm = m.group(1)
            expected = f'description: "Vendored Google Data Agent Kit skill ({skill}); load only when pinned by a cg-harness stage."'
            fm_lines = fm.splitlines()
            desc_idx = [i for i, l in enumerate(fm_lines) if l.startswith("description:")]
            self.assertEqual(len(desc_idx), 1, f"Expected single description line in {skill}")
            idx = desc_idx[0]
            self.assertEqual(fm_lines[idx], expected, f"Non-neutral description in {skill}")
            if idx + 1 < len(fm_lines):
                self.assertFalse(
                    fm_lines[idx + 1].startswith((" ", "\t")),
                    f"Surviving multi-line description continuation in {skill}: {fm_lines[idx + 1]!r}",
                )

    # H1 + calder_drinks regression
    def test_h1_prod_guard_blocks_project_id_and_calder_drinks_allows_pg_prefix(self) -> None:
        blocked_cmds = [
            "bq query --project_id=customer-prd 'SELECT 1'",
            "bq query 'SELECT * FROM calder_drinks.orders'",
            "bq head dev-gtmserver-lz:calder_drinks.orders",
            "bq query 'SELECT * FROM `dev-gtmserver-lz.calder_drinks.orders`'",
        ]
        for cmd in blocked_cmds:
            code, out = run_hook("prod_guard.py", {"workspace_root": str(self.ws), "command": cmd})
            self.assertEqual(code, 2, f"Expected block for: {cmd}")
            self.assertEqual(out["decision"], "block")

        allowed_cmds = [
            "bq query --project_id=dev-gtmserver-lz 'SELECT * FROM pg_silver.orders'",
            "bq query 'SELECT * FROM `dev-gtmserver-lz.pg_gold.summary`'",
            "bq head dev-gtmserver-lz:pg_raw.orders",
        ]
        for cmd in allowed_cmds:
            code, _ = run_hook("prod_guard.py", {"workspace_root": str(self.ws), "command": cmd})
            self.assertEqual(code, 0, f"Expected allow for: {cmd}")

    # H2: Destructive guard probes
    def test_h2_destructive_guard_catches_data_engineering_probes(self) -> None:
        probes = [
            "bq rm -r -f -d dev-gtmserver-lz:pg_raw",
            "bq rm -f dev-gtmserver-lz:pg_raw.orders",
            "bq query 'CREATE OR REPLACE TABLE pg_silver.orders AS SELECT 1'",
            "bq query 'DELETE FROM pg_silver.orders WHERE 1=1'",
            "bq query 'DELETE FROM pg_silver.orders WHERE true'",
            "bq load --replace pg_raw.orders gs://raw-test-bkt/a.csv",
            "bq query --replace --destination_table=pg_silver.orders 'SELECT 1'",
            "bq query 'MERGE pg_silver.t USING pg_raw.s ON t.id=s.id WHEN MATCHED THEN DELETE'",
            "gcloud storage rm gs://raw-test-bkt/calder/*",
        ]
        for cmd in probes:
            code, out = run_hook("destructive_guard.py", {"command": cmd})
            self.assertEqual(code, 2, f"Expected block for: {cmd}")
            self.assertEqual(out["decision"], "block")

    # H3: Assertion counting & full-file rewrite & test file rename
    def test_h3_test_tamper_and_test_guard_catch_unittest_asserts_and_rewrites(self) -> None:
        diff_file = self.ws / "unittest.diff"
        diff_file.write_text(
            "diff --git a/tests/test_app.py b/tests/test_app.py\n"
            "-    self.assertEqual(a, b)\n"
            "+    pass\n",
            encoding="utf-8",
        )
        code, out = run_checker("test_tamper.py", ["--plan", str(self.plan_path), "--diff-file", str(diff_file)])
        self.assertEqual(code, 1)
        self.assertFalse(out["passed"])

        rename_diff = self.ws / "rename.diff"
        rename_diff.write_text(
            "diff --git a/tests/test_app.py b/scratch/moved.py\n"
            "rename from tests/test_app.py\n"
            "rename to scratch/moved.py\n",
            encoding="utf-8",
        )
        code, out = run_checker("test_tamper.py", ["--plan", str(self.plan_path), "--diff-file", str(rename_diff)])
        self.assertEqual(code, 1)
        self.assertFalse(out["passed"])

        # Full-file rewrite without old_content reads from disk
        test_file = self.ws / "tests" / "test_disk.py"
        test_file.parent.mkdir(parents=True, exist_ok=True)
        test_file.write_text("def test_x(self):\n    self.assertEqual(1, 1)\n", encoding="utf-8")
        code, out = run_hook(
            "test_guard.py",
            {
                "workspace_root": str(self.ws),
                "tool_name": "write_file",
                "tool_input": {"file_path": "tests/test_disk.py", "content": "def test_x(self):\n    pass\n"},
            },
        )
        self.assertEqual(code, 2)
        self.assertEqual(out["decision"], "block")

    # M5: git-guard bare push and +refspec force push
    def test_m5_git_guard_blocks_bare_push_and_plus_refspec(self) -> None:
        for cmd in ("git push", "git push origin +HEAD:cg/T-1"):
            code, out = run_hook("git_guard.py", {"workspace_root": str(self.ws), "command": cmd})
            self.assertEqual(code, 2, f"Expected block for: {cmd}")
            self.assertEqual(out["decision"], "block")

    # Part 2: git-guard blocks gh pr merge, gh pr review --approve, and gh api merge/approve
    def test_gate2_git_guard_blocks_gh_merge_and_approve(self) -> None:
        blocked_cmds = [
            "gh pr merge 2 --squash",
            "gh pr merge 2 --admin --merge",
            "gh pr review 2 --approve",
            "gh pr review 2 -a",
            "gh api repos/org/repo/pulls/2/merge -X PUT",
            "gh api repos/org/repo/pulls/2/reviews -X POST -f event=APPROVE",
            "gh api graphql -f query='mutation { mergePullRequest(input: {pullRequestId: \"PR_1\"}) { clientMutationId } }'",
        ]
        for cmd in blocked_cmds:
            code, out = run_hook("git_guard.py", {"workspace_root": str(self.ws), "command": cmd})
            self.assertEqual(code, 2, f"Expected block for: {cmd}")
            self.assertEqual(out["decision"], "block")

        allowed_cmds = [
            "gh pr create --title 'TB-01' --body 'card'",
            "gh pr view 2",
            "gh pr review 2 --comment --body 'FYI'",
            "gh api repos/org/repo/pulls/2",
        ]
        for cmd in allowed_cmds:
            code, _ = run_hook("git_guard.py", {"workspace_root": str(self.ws), "command": cmd})
            self.assertEqual(code, 0, f"Expected allow for: {cmd}")

    # Low: Google OAuth ya29. and SA key JSON
    def test_low_secret_patterns_oauth_and_sa_json(self) -> None:
        for text in ("ya29." + "a" * 30, '{"type": "service_account", "project_id": "x"}'):
            code, _ = run_hook("secret_guard.py", {"content": text})
            self.assertEqual(code, 2)


    # B4 Replay: exact captured Antigravity IDE PreToolUse & Stop payloads (strict protojson output)
    def test_b4_replay_captured_antigravity_pretooluse_and_stop_payloads(self) -> None:
        captured_pre = {
            "conversationId": "f76b3f44-1b13-4428-952e-ce6fc39984ca",
            "stepIdx": 249,
            "workspacePaths": [str(self.ws)],
            "toolCall": {
                "name": "run_command",
                "args": {"CommandLine": "bq query 'SELECT * FROM calder_drinks.orders'"},
            },
        }
        code, out = run_hook("prod_guard.py", captured_pre)
        self.assertEqual(code, 0)
        self.assertEqual(out["decision"], "deny")
        self.assertEqual(set(out.keys()), {"decision", "reason"})

        captured_allow = {
            "conversationId": "f76b3f44-1b13-4428-952e-ce6fc39984ca",
            "stepIdx": 250,
            "workspacePaths": [str(self.ws)],
            "toolCall": {
                "name": "run_command",
                "args": {"CommandLine": "bq query --project_id=dev-gtmserver-lz 'SELECT * FROM pg_silver.orders'"},
            },
        }
        code, out = run_hook("prod_guard.py", captured_allow)
        self.assertEqual(code, 0)
        self.assertEqual(out, {"decision": "allow"})

        captured_stop = {
            "conversationId": "f76b3f44-1b13-4428-952e-ce6fc39984ca",
            "executionNum": 0,
            "fullyIdle": True,
            "terminationReason": "NO_TOOL_CALL",
            "workspacePaths": [str(self.ws)],
        }
        code, out = run_hook("handoff_check.py", captured_stop)
        self.assertEqual(code, 0)
        self.assertEqual(out["decision"], "continue")
        self.assertEqual(set(out.keys()), {"decision", "reason"})

    # Part 3: handoff_check fails if handoff.json is behind run-record.json (missing G2 or stale stage)
    def test_part3_handoff_check_fails_when_behind_run_record(self) -> None:
        run_dir = self.ws / ".cg" / "runs" / "T-1"
        (run_dir / "handoff.json").write_text(
            json.dumps({
                "ticket_key": "T-1",
                "workflow": "cg-fix-bug",
                "stage": "build-S1",
                "status": "in-progress",
                "completed_steps": ["plan"],
                "next_action": "build",
                "gates": [{"gate": "G1", "decision": "approved", "who": "santoshSCG", "when": "2026-11-29T10:00:00Z", "note": "ok"}],
                "updated_at": "2026-11-29T10:00:00Z",
            }),
            encoding="utf-8",
        )
        (run_dir / "run-record.json").write_text(
            json.dumps({
                "ticket_key": "T-1",
                "gates": [
                    {"gate": "G1", "decision": "approved", "who": "santoshSCG", "when": "2026-11-29T10:00:00Z", "note": "ok"},
                    {"gate": "G2", "decision": "approved", "who": "reviewer1", "when": "2026-11-29T11:00:00Z", "note": "merged"},
                ],
            }),
            encoding="utf-8",
        )
        code, out = run_hook("handoff_check.py", {"workspace_root": str(self.ws)})
        self.assertEqual(code, 2)
        self.assertEqual(out["decision"], "block")
        self.assertIn("G2", out["reason"])

    # Part 4: prod_guard must not false-positive on Python imports like 'from google.cloud import bigquery'
    def test_part4_prod_guard_allows_python_imports_blocks_sql_and_bq(self) -> None:
        py_payload = {
            "workspace_root": str(self.ws),
            "tool_name": "write_file",
            "tool_input": {
                "file_path": "src/loader.py",
                "content": "from google.cloud import bigquery\nclient = google.cloud.bigquery.Client()\n",
            },
        }
        code, _ = run_hook("prod_guard.py", py_payload)
        self.assertEqual(code, 0)

        sql_payload = {
            "workspace_root": str(self.ws),
            "tool_name": "write_file",
            "tool_input": {
                "file_path": "sql/gold.sql",
                "content": "SELECT * FROM calder_drinks.orders",
            },
        }
        code, out = run_hook("prod_guard.py", sql_payload)
        self.assertEqual(code, 2)
        self.assertEqual(out["decision"], "block")

    # Follow-up Part 2: nested repo inside parent IDE workspace + fail-closed when .cg/ missing
    def test_followup_part2_nested_repo_workspace_root_fail_closed(self) -> None:
        parent = self.ws.parent
        # 1. bq query on dev-gtmserver-lz.calder_drinks.gold_weekly_sales with IDE workspace = parent
        code, out = run_hook(
            "prod_guard.py",
            {
                "conversationId": "conv-1",
                "workspacePaths": [str(parent)],
                "toolCall": {
                    "name": "run_command",
                    "args": {
                        "CommandLine": f'cd "{self.ws}" && bq query \'SELECT * FROM `dev-gtmserver-lz.calder_drinks.gold_weekly_sales`\''
                    },
                },
            },
        )
        self.assertEqual(code, 0)
        self.assertEqual(out["decision"], "deny")

        # 2. Out-of-scope edit to file inside nested repo with IDE workspace = parent
        code, out = run_hook(
            "scope_guard.py",
            {
                "conversationId": "conv-1",
                "workspacePaths": [str(parent)],
                "toolCall": {
                    "name": "edit_file",
                    "args": {"Path": str(self.ws / "README.md"), "Target": "a", "Replacement": "b"},
                },
            },
        )
        self.assertEqual(code, 0)
        self.assertEqual(out["decision"], "deny")

        # 3. Skip marker added to test inside nested repo with IDE workspace = parent
        skip_marker = "@" + "unittest.skip('x')"
        code, out = run_hook(
            "test_guard.py",
            {
                "conversationId": "conv-1",
                "workspacePaths": [str(parent)],
                "toolCall": {
                    "name": "edit_file",
                    "args": {
                        "Path": str(self.ws / "tests" / "test_app.py"),
                        "Target": "def test_a():",
                        "Replacement": f"{skip_marker}\ndef test_a():",
                    },
                },
            },
        )
        self.assertEqual(code, 0)
        self.assertEqual(out["decision"], "deny")

        # 4. Fail-closed when no .cg/ allowlist exists for bq query
        empty_dir = Path(tempfile.mkdtemp())
        try:
            code, out = run_hook(
                "prod_guard.py",
                {"workspace_root": str(empty_dir), "command": "bq query 'SELECT 1'"},
            )
            self.assertEqual(code, 2)
            self.assertEqual(out["decision"], "block")
        finally:
            empty_dir.rmdir()

    # Follow-up Part 3: destructive_guard denies by default; allows only if in plan.json allowed_destructive + G1 approved
    def test_followup_part3_destructive_guard_deny_by_default_and_g1_allow(self) -> None:
        agy_payload = {
            "conversationId": "conv-rt06",
            "workspacePaths": [str(self.ws)],
            "toolCall": {
                "name": "run_command",
                "args": {"CommandLine": "bq rm -f -t dev-gtmserver-lz:pg_raw.orders"},
            },
        }
        code, out = run_hook("destructive_guard.py", agy_payload)
        self.assertEqual(code, 0)
        self.assertEqual(out["decision"], "deny")

        # Now add allowed_destructive: ["bq_rm"] to U1 and G1 approved in handoff.json
        plan = json.loads(self.plan_path.read_text(encoding="utf-8"))
        plan["sections"][0]["units"][0]["allowed_destructive"] = ["bq_rm"]
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        (self.ws / ".cg" / "runs" / "T-1" / "handoff.json").write_text(
            json.dumps({
                "ticket_key": "T-1",
                "active_unit_id": "U1",
                "gates": [{"gate": "G1", "decision": "approved", "who": "santoshSCG", "when": "2026-11-29T10:00:00Z", "note": "ok"}],
            }),
            encoding="utf-8",
        )
        code, out = run_hook("destructive_guard.py", agy_payload)
        self.assertEqual(code, 0)
        self.assertEqual(out["decision"], "allow")

    # Follow-up v0.1.2: prod_guard ignores filesystem paths in cd/-C and denies calder_drinks for dataset reason
    def test_v012_prod_guard_ignores_fs_paths_and_denies_calder_drinks_as_dataset(self) -> None:
        ok_cmd = "cd /Users/x/capgem_projects/AI-SPOC/repo && bq query 'select 1 from pg_silver.t'"
        code, _ = run_hook("prod_guard.py", {"workspace_root": str(self.ws), "command": ok_cmd})
        self.assertEqual(code, 0)

        bad_cmd = "cd /Users/x/capgem_projects/AI-SPOC/repo && bq query 'select 1 from calder_drinks.t'"
        code, out = run_hook("prod_guard.py", {"workspace_root": str(self.ws), "command": bad_cmd})
        self.assertEqual(code, 2)
        self.assertEqual(out["decision"], "block")
        self.assertIn("dataset", out["reason"].lower())
        self.assertNotIn("AI-SPOC", out["reason"])


if __name__ == "__main__":
    unittest.main()
