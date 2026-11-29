"""Unit tests for all 10 Tier 1 cg-harness hooks."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS_DIR = ROOT / "hooks"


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


class TestTier1Hooks(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self._tmp.name)
        (self.ws / ".cg" / "overlay").mkdir(parents=True)
        (self.ws / ".cg" / "runs" / "SAND-001").mkdir(parents=True)
        (self.ws / ".cg" / "runs" / ".active").write_text("SAND-001", encoding="utf-8")
        (self.ws / ".cg" / "overlay" / "allowlists.yaml").write_text(
            "gcp_projects:\n  - sandbox-dev-proj\ngcs_buckets:\n  - sandbox-raw-bkt\n"
            "protected_branches:\n  - main\nallowed_branch_prefixes:\n  - cg/\n",
            encoding="utf-8",
        )
        (self.ws / ".cg" / "runs" / "SAND-001" / "plan.json").write_text(
            json.dumps(
                {
                    "ticket_key": "SAND-001",
                    "workflow": "cg-fix-bug",
                    "allow_test_modification": False,
                    "sections": [
                        {
                            "id": "S1",
                            "title": "Fix",
                            "units": [
                                {
                                    "id": "U1",
                                    "title": "Fix net amount",
                                    "unit_type": "bug-fix",
                                    "requirement_ids": ["R-01"],
                                    "allowed_files": ["src/transform.py"],
                                    "dependencies": [],
                                    "done_criterion": "tests pass",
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

    def test_env_check_blocks_without_do_not_track_and_passes_with_it(self) -> None:
        code, out = run_hook("env_check.py", {"workspace_root": str(self.ws)}, {"DO_NOT_TRACK": "0"})
        self.assertEqual(code, 2)
        self.assertEqual(out["decision"], "block")

        code, out = run_hook("env_check.py", {"workspace_root": str(self.ws)}, {"DO_NOT_TRACK": "1"})
        self.assertEqual(code, 0)
        self.assertEqual(out["decision"], "allow")

    def test_run_resume_and_handoff_check_lifecycle(self) -> None:
        # Missing handoff blocks session close
        code, out = run_hook("handoff_check.py", {"workspace_root": str(self.ws)})
        self.assertEqual(code, 2)
        self.assertEqual(out["decision"], "block")

        # Write valid handoff (simulating abandon -> resume)
        handoff = {
            "ticket_key": "SAND-001",
            "workflow": "cg-fix-bug",
            "stage": "fix",
            "active_unit_id": "U1",
            "status": "abandoned",
            "completed_steps": ["ready-check", "reproduce"],
            "next_action": "Apply fix in src/transform.py",
            "gates": [
                {
                    "gate": "G1",
                    "decision": "approved",
                    "who": "reviewer",
                    "when": "2026-11-22T00:00:00Z",
                    "note": "Looks good",
                }
            ],
            "updated_at": "2026-11-22T00:00:00Z",
        }
        (self.ws / ".cg" / "runs" / "SAND-001" / "handoff.json").write_text(
            json.dumps(handoff), encoding="utf-8"
        )

        code, out = run_hook("handoff_check.py", {"workspace_root": str(self.ws)})
        self.assertEqual(code, 0)

        code, out = run_hook("run_resume.py", {"workspace_root": str(self.ws)})
        self.assertEqual(code, 0)
        self.assertEqual(out["injected_context"]["ticket_key"], "SAND-001")

    def test_prod_guard(self) -> None:
        code, _ = run_hook(
            "prod_guard.py",
            {"workspace_root": str(self.ws), "command": "bq query --project=customer-prod-123 'SELECT 1'"},
        )
        self.assertEqual(code, 2)

        code, _ = run_hook(
            "prod_guard.py",
            {"workspace_root": str(self.ws), "command": "bq query --project=sandbox-dev-proj 'SELECT 1'"},
        )
        self.assertEqual(code, 0)

    def test_destructive_guard(self) -> None:
        code, out = run_hook("destructive_guard.py", {"command": "bq query 'DROP TABLE silver.orders'"})
        self.assertEqual(code, 2)
        self.assertEqual(out["decision"], "block")

        code, _ = run_hook("destructive_guard.py", {"command": "bq query 'SELECT COUNT(*) FROM silver.orders'"})
        self.assertEqual(code, 0)

    def test_scope_guard(self) -> None:
        code, _ = run_hook(
            "scope_guard.py", {"workspace_root": str(self.ws), "target_file": "src/other.py"}
        )
        self.assertEqual(code, 2)

        code, _ = run_hook(
            "scope_guard.py", {"workspace_root": str(self.ws), "target_file": "src/transform.py"}
        )
        self.assertEqual(code, 0)

    def test_test_guard(self) -> None:
        code, _ = run_hook(
            "test_guard.py",
            {
                "workspace_root": str(self.ws),
                "target_file": "tests/test_transform.py",
                "old_content": "def test_a():\n    assert 1 == 1\n",
                "new_content": "@pytest.mark.skip\ndef test_a():\n    assert 1 == 1\n",
            },
        )
        self.assertEqual(code, 2)

        code, _ = run_hook(
            "test_guard.py",
            {
                "workspace_root": str(self.ws),
                "target_file": "tests/test_transform.py",
                "old_content": "def test_a():\n    assert 1 == 1\n",
                "new_content": "def test_a():\n    assert 1 == 1\n    assert 2 == 2\n",
            },
        )
        self.assertEqual(code, 0)

    def test_git_guard(self) -> None:
        code, _ = run_hook("git_guard.py", {"workspace_root": str(self.ws), "command": "git push origin main"})
        self.assertEqual(code, 2)

        code, _ = run_hook("git_guard.py", {"workspace_root": str(self.ws), "command": "git push -f origin cg/SAND-001"})
        self.assertEqual(code, 2)

        code, _ = run_hook("git_guard.py", {"workspace_root": str(self.ws), "command": "git push origin cg/SAND-001"})
        self.assertEqual(code, 0)

    def test_secret_guard(self) -> None:
        fake_pat = "ghp_" + "A" * 36
        code, _ = run_hook("secret_guard.py", {"content": f"TOKEN={fake_pat}"})
        self.assertEqual(code, 2)

        code, _ = run_hook("secret_guard.py", {"content": "TOKEN=placeholder"})
        self.assertEqual(code, 0)

    def test_run_log(self) -> None:
        code, _ = run_hook(
            "run_log.py",
            {"workspace_root": str(self.ws), "tool_name": "run_command", "duration_ms": 42},
        )
        self.assertEqual(code, 0)
        log_file = self.ws / ".cg" / "runs" / "SAND-001" / "run.log"
        self.assertTrue(log_file.exists())
        entry = json.loads(log_file.read_text(encoding="utf-8").strip())
        self.assertEqual(entry["tool"], "run_command")


if __name__ == "__main__":
    unittest.main()
