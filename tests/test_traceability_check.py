"""Unit tests for traceability_check.py (verifies dropped requirement IDs and dependency cycles are caught)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "checks" / "traceability_check.py"


class TestTraceabilityCheck(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.spec = {
            "ticket_key": "EPIC-1",
            "summary": "Onboard orders source",
            "data_contract": {"source_format": "csv", "freshness_sla": "daily", "expected_volume": "10k"},
            "layer_rules": {"raw": "gcs", "silver": "bq", "gold": "bq"},
            "requirements": [
                {"id": "R-01", "description": "Ingest", "acceptance_criterion": "rows loaded", "verification_method": "sql-assertion"},
                {"id": "R-02", "description": "Aggregate", "acceptance_criterion": "gold totals", "verification_method": "golden-question"},
            ],
            "golden_questions": [],
            "created_at": "2026-11-22T00:00:00Z",
        }
        self.spec_path = self.tmp / "spec.json"
        self.spec_path.write_text(json.dumps(self.spec), encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run(self, plan: dict) -> tuple[int, dict]:
        plan_path = self.tmp / "plan.json"
        plan_path.write_text(json.dumps(plan), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--spec", str(self.spec_path), "--plan", str(plan_path)],
            text=True,
            capture_output=True,
            check=False,
        )
        return proc.returncode, json.loads(proc.stdout.strip())

    def test_passes_when_all_requirements_mapped(self) -> None:
        plan = {
            "ticket_key": "EPIC-1",
            "workflow": "cg-plan",
            "sections": [
                {
                    "id": "S1",
                    "title": "Build",
                    "units": [
                        {"id": "U1", "title": "Ingest", "unit_type": "data-ingestion", "requirement_ids": ["R-01"], "allowed_files": ["a.py"], "dependencies": [], "done_criterion": "ok"},
                        {"id": "U2", "title": "Gold", "unit_type": "sql-transform", "requirement_ids": ["R-02"], "allowed_files": ["b.sql"], "dependencies": ["U1"], "done_criterion": "ok"},
                    ],
                }
            ],
            "created_at": "2026-11-22T00:00:00Z",
        }
        code, out = self._run(plan)
        self.assertEqual(code, 0)
        self.assertTrue(out["passed"])

    def test_catches_deliberately_dropped_requirement(self) -> None:
        plan = {
            "ticket_key": "EPIC-1",
            "workflow": "cg-plan",
            "sections": [
                {
                    "id": "S1",
                    "title": "Build",
                    "units": [
                        {"id": "U1", "title": "Ingest", "unit_type": "data-ingestion", "requirement_ids": ["R-01"], "allowed_files": ["a.py"], "dependencies": [], "done_criterion": "ok"}
                    ],
                }
            ],
            "created_at": "2026-11-22T00:00:00Z",
        }
        code, out = self._run(plan)
        self.assertEqual(code, 1)
        self.assertFalse(out["passed"])
        self.assertTrue(any("R-02" in e for e in out["errors"]))

    def test_catches_dependency_cycle(self) -> None:
        plan = {
            "ticket_key": "EPIC-1",
            "workflow": "cg-plan",
            "sections": [
                {
                    "id": "S1",
                    "title": "Build",
                    "units": [
                        {"id": "U1", "title": "A", "unit_type": "data-ingestion", "requirement_ids": ["R-01"], "allowed_files": ["a.py"], "dependencies": ["U2"], "done_criterion": "ok"},
                        {"id": "U2", "title": "B", "unit_type": "sql-transform", "requirement_ids": ["R-02"], "allowed_files": ["b.sql"], "dependencies": ["U1"], "done_criterion": "ok"},
                    ],
                }
            ],
            "created_at": "2026-11-22T00:00:00Z",
        }
        code, out = self._run(plan)
        self.assertEqual(code, 1)
        self.assertTrue(any("cycle" in e.lower() for e in out["errors"]))


if __name__ == "__main__":
    unittest.main()
