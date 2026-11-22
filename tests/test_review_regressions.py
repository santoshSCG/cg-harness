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
            self.assertEqual(code, 2, f"Expected ask for: {cmd}")
            self.assertEqual(out["decision"], "ask")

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


if __name__ == "__main__":
    unittest.main()
