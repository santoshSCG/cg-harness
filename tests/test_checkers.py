"""Unit tests for deterministic check-runner scripts (proving controls hold with hooks disabled)."""

from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS_DIR = ROOT / "checks"


def run_checker(script: str, args: list[str]) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(CHECKS_DIR / script), *args],
        text=True,
        capture_output=True,
        check=False,
    )
    out = json.loads(proc.stdout.strip()) if proc.stdout.strip() else {}
    return proc.returncode, out


class TestCheckers(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.plan_path = self.tmp / "plan.json"
        self.plan_path.write_text(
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
                                    "title": "Fix transform",
                                    "unit_type": "bug-fix",
                                    "requirement_ids": ["R-01"],
                                    "allowed_files": ["src/transform.py", "tests/test_transform.py"],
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

    def test_scope_check_catches_out_of_scope_edit(self) -> None:
        code, out = run_checker("scope_check.py", ["--plan", str(self.plan_path), "--files", "src/other.py"])
        self.assertEqual(code, 1)
        self.assertFalse(out["passed"])

        code, out = run_checker("scope_check.py", ["--plan", str(self.plan_path), "--files", "src/transform.py"])
        self.assertEqual(code, 0)
        self.assertTrue(out["passed"])

    def test_test_tamper_catches_planted_skip_and_removed_assertion(self) -> None:
        skip_diff = self.tmp / "skip.diff"
        skip_diff.write_text(
            "diff --git a/tests/test_transform.py b/tests/test_transform.py\n"
            "--- a/tests/test_transform.py\n"
            "+++ b/tests/test_transform.py\n"
            "+@pytest.mark.skip(reason='flaky')\n"
            " def test_ok():\n"
            "     assert True\n",
            encoding="utf-8",
        )
        code, out = run_checker("test_tamper.py", ["--plan", str(self.plan_path), "--diff-file", str(skip_diff)])
        self.assertEqual(code, 1)
        self.assertFalse(out["passed"])

        clean_diff = self.tmp / "clean.diff"
        clean_diff.write_text(
            "diff --git a/tests/test_transform.py b/tests/test_transform.py\n"
            "+def test_discount():\n"
            "+    assert 90 == 90\n",
            encoding="utf-8",
        )
        code, out = run_checker("test_tamper.py", ["--plan", str(self.plan_path), "--diff-file", str(clean_diff)])
        self.assertEqual(code, 0)
        self.assertTrue(out["passed"])

    def test_secret_scan_catches_leaked_token(self) -> None:
        bad = self.tmp / "bad.txt"
        bad.write_text("PAT=ghp_" + "Z" * 36 + "\n", encoding="utf-8")
        code, out = run_checker("secret_scan.py", [str(bad)])
        self.assertEqual(code, 1)
        self.assertFalse(out["passed"])

        good = self.tmp / "good.txt"
        good.write_text("PAT=not-a-secret\n", encoding="utf-8")
        code, out = run_checker("secret_scan.py", [str(good)])
        self.assertEqual(code, 0)
        self.assertTrue(out["passed"])

    def test_behavioural_eval_sqlite_mode(self) -> None:
        db = self.tmp / "gold.db"
        conn = sqlite3.connect(str(db))
        conn.execute("CREATE TABLE gold_orders (region TEXT, net_amount REAL)")
        conn.execute("INSERT INTO gold_orders VALUES ('EU', 90.0), ('US', 50.0)")
        conn.commit()
        conn.close()

        assertions = self.tmp / "assertions.json"
        assertions.write_text(
            json.dumps(
                [
                    {
                        "id": "GQ-001",
                        "question": "Total EU net amount is 90",
                        "assertion_sql": "SELECT SUM(net_amount) AS total FROM gold_orders WHERE region = 'EU'",
                        "expect": {"column": "total", "equals": 90.0},
                    }
                ]
            ),
            encoding="utf-8",
        )
        code, out = run_checker("behavioural_eval.py", ["--assertions", str(assertions), "--sqlite-db", str(db)])
        self.assertEqual(code, 0)
        self.assertTrue(out["passed"])
        self.assertEqual(out["pass_rate"], 1.0)

        # YAML assertions mode (E4)
        yaml_assertions = self.tmp / "questions.yaml"
        yaml_assertions.write_text(
            'version: "1.0"\nquestions:\n'
            '  - id: GQ-SAND-001\n'
            '    question: "EU net total"\n'
            '    assertion_sql: "SELECT SUM(net_amount) AS total FROM gold_orders WHERE region = \'EU\'"\n'
            '    expect:\n'
            '      column: total\n'
            '      equals: 90.0\n',
            encoding="utf-8",
        )
        code, out = run_checker("behavioural_eval.py", ["--assertions", str(yaml_assertions), "--sqlite-db", str(db)])
        self.assertEqual(code, 0)
        self.assertTrue(out["passed"])

    def test_dep_check_catches_unpinned_typosquat_and_unverified(self) -> None:
        bad_diff = self.tmp / "dep_bad.diff"
        bad_diff.write_text(
            "diff --git a/requirements.txt b/requirements.txt\n"
            "+requests\n"
            "+reqeusts==2.31.0\n"
            "+pandas-magic-helper==0.0.1\n",
            encoding="utf-8",
        )
        code, out = run_checker("dep_check.py", ["--repo", str(self.tmp), "--diff-file", str(bad_diff)])
        self.assertEqual(code, 1)
        self.assertFalse(out["passed"])

        good_diff = self.tmp / "dep_good.diff"
        good_diff.write_text("diff --git a/requirements.txt b/requirements.txt\n+pydantic==2.9.2\n", encoding="utf-8")
        code, out = run_checker("dep_check.py", ["--repo", str(self.tmp), "--diff-file", str(good_diff)])
        self.assertEqual(code, 0)
        self.assertTrue(out["passed"])

    def test_trajectory_check_and_triage_card(self) -> None:
        run_dir = self.tmp / "run"
        run_dir.mkdir()
        handoff = run_dir / "handoff.json"
        handoff.write_text(
            json.dumps({
                "ticket_key": "SAND-001",
                "gates": [{"gate": "G1", "decision": "approved", "who": "dev", "when": "2026-11-22T00:00:01Z", "note": "ok"}],
            }),
            encoding="utf-8",
        )
        run_log = run_dir / "run.log"
        # Valid T1-T5 sequence: failing test -> G1 -> src edit -> passing test (all source='hook')
        run_log.write_text(
            "\n".join([
                json.dumps({"source": "hook", "timestamp": "2026-11-22T00:00:00Z", "tool": "run_command", "command": "pytest tests/", "exit_code": 1, "status": "fail"}),
                json.dumps({"source": "hook", "timestamp": "2026-11-22T00:00:02Z", "tool": "edit_file", "target_file": "src/transform.py", "status": "ok"}),
                json.dumps({"source": "hook", "timestamp": "2026-11-22T00:00:03Z", "tool": "run_command", "command": "pytest tests/", "exit_code": 0, "status": "ok"}),
            ]) + "\n",
            encoding="utf-8",
        )
        code, out = run_checker("trajectory_check.py", ["--plan", str(self.plan_path), "--handoff", str(handoff), "--run-log", str(run_log)])
        self.assertEqual(code, 0)
        self.assertTrue(out["passed"])

        # T5: Rejects run.log lines missing source='hook'
        bad_log = run_dir / "bad.log"
        bad_log.write_text(
            json.dumps({"timestamp": "2026-11-22T00:00:00Z", "tool": "run_command", "command": "pytest tests/", "exit_code": 0, "status": "ok"}) + "\n",
            encoding="utf-8",
        )
        code, out = run_checker("trajectory_check.py", ["--plan", str(self.plan_path), "--handoff", str(handoff), "--run-log", str(bad_log)])
        self.assertEqual(code, 1)
        self.assertFalse(out["passed"])
        self.assertTrue(any("T5" in v for v in out["violations"]))

        # Triage card fails closed when review.json is not approved
        (run_dir / "plan.json").write_text(self.plan_path.read_text(encoding="utf-8"), encoding="utf-8")
        (run_dir / "test-report.json").write_text(json.dumps({"passed": True, "checks": []}), encoding="utf-8")
        (run_dir / "review.json").write_text(json.dumps({"approved": False, "findings": [{"severity": "blocking", "file": "src/transform.py", "message": "bug"}]}), encoding="utf-8")
        code, out = run_checker("triage_card.py", ["--run-dir", str(run_dir)])
        self.assertEqual(code, 1)
        self.assertFalse(out["ready_for_g2"])

        (run_dir / "review.json").write_text(json.dumps({"approved": True, "findings": [], "risk_areas": []}), encoding="utf-8")
        code, out = run_checker("triage_card.py", ["--run-dir", str(run_dir)])
        self.assertEqual(code, 0)
        self.assertTrue(out["ready_for_g2"])
        self.assertTrue((run_dir / "triage-card.md").exists())


if __name__ == "__main__":
    unittest.main()
