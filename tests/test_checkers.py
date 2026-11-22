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


if __name__ == "__main__":
    unittest.main()
