"""Unit tests for checks/flywheel_extract.py (proposals, recurrence, and zero auto-mutation SHA-256 proof)."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "checks" / "flywheel_extract.py"


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


class TestFlywheelExtract(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.runs = self.tmp / ".cg" / "runs"
        self.overlay = self.tmp / ".cg" / "overlay"
        (self.runs / "SAND-001").mkdir(parents=True)
        (self.overlay / "golden").mkdir(parents=True)
        self.standards = self.overlay / "standards.md"
        self.standards.write_text("# Standards\n", encoding="utf-8")
        self.golden = self.overlay / "golden" / "questions.yaml"
        self.golden.write_text('version: "1.0"\nquestions: []\n', encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_extracts_proposals_without_mutating_overlay(self) -> None:
        (self.runs / "SAND-001" / "run-record.json").write_text(
            json.dumps({"ticket_key": "SAND-001", "ticket_type": "transformation-bug"}), encoding="utf-8"
        )
        (self.runs / "SAND-001" / "review.json").write_text(
            json.dumps({
                "ticket_key": "SAND-001",
                "approved": True,
                "findings": [{"severity": "blocking", "file": "src/transform.py", "message": "Subtract discount_amount"}],
            }),
            encoding="utf-8",
        )
        before_std = _sha256(self.standards)
        before_gq = _sha256(self.golden)

        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--run-dir", str(self.runs / "SAND-001"), "--runs-root", str(self.runs), "--overlay-dir", str(self.overlay)],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        out = json.loads(proc.stdout.strip())
        types = {p["proposal_type"] for p in out["proposals"]}
        self.assertIn("standards_rule", types)
        self.assertIn("golden_question", types)
        # Zero auto-mutation guarantee
        self.assertEqual(_sha256(self.standards), before_std)
        self.assertEqual(_sha256(self.golden), before_gq)

    def test_fails_closed_on_missing_run_record(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--run-dir", str(self.runs / "SAND-001"), "--runs-root", str(self.runs), "--overlay-dir", str(self.overlay)],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 1)


if __name__ == "__main__":
    unittest.main()
