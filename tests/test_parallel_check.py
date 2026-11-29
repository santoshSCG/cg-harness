"""Unit tests for checks/parallel_check.py (waves, overlaps, diamond DAG, cycles, .cg/ rejection)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "checks" / "parallel_check.py"


class TestParallelCheck(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run(self, plan: dict, extra: list[str] | None = None) -> tuple[int, dict]:
        p = self.tmp / "plan.json"
        p.write_text(json.dumps(plan), encoding="utf-8")
        proc = subprocess.run([sys.executable, str(SCRIPT), "--plan", str(p), *(extra or [])], text=True, capture_output=True, check=False)
        return proc.returncode, json.loads(proc.stdout.strip())

    def test_disjoint_units_select_swarm(self) -> None:
        plan = {
            "sections": [{
                "id": "S1",
                "units": [
                    {"id": "U1", "allowed_files": ["sandbox/src/transform.py"], "dependencies": []},
                    {"id": "U2", "allowed_files": ["sandbox/dags/sandbox_orders_dag.py"], "dependencies": []},
                ],
            }]
        }
        code, out = self._run(plan, ["--section", "S1", "--require-parallel"])
        self.assertEqual(code, 0)
        self.assertEqual(out["mode"], "swarm")
        self.assertEqual(out["waves"][0]["unit_ids"], ["U1", "U2"])

    def test_overlapping_units_fall_back_to_sequential(self) -> None:
        plan = {
            "sections": [{
                "id": "S1",
                "units": [
                    {"id": "U1", "allowed_files": ["sandbox/src/transform.py"], "dependencies": []},
                    {"id": "U2", "allowed_files": ["sandbox/src/transform.py"], "dependencies": []},
                ],
            }]
        }
        code, out = self._run(plan, ["--section", "S1"])
        self.assertEqual(code, 0)
        self.assertEqual(out["mode"], "sequential")
        self.assertTrue(len(out["waves"][0]["conflicts"]) > 0)

        code2, _ = self._run(plan, ["--section", "S1", "--require-parallel"])
        self.assertEqual(code2, 1)

    def test_diamond_dag_and_cg_rejection(self) -> None:
        plan = {
            "sections": [{
                "id": "S1",
                "units": [
                    {"id": "U1", "allowed_files": ["a.py"], "dependencies": []},
                    {"id": "U2", "allowed_files": ["b.py"], "dependencies": ["U1"]},
                    {"id": "U3", "allowed_files": ["c.py"], "dependencies": ["U1"]},
                    {"id": "U4", "allowed_files": ["d.py"], "dependencies": ["U2", "U3"]},
                ],
            }]
        }
        code, out = self._run(plan)
        self.assertEqual(code, 0)
        self.assertEqual([w["mode"] for w in out["waves"]], ["sequential", "swarm", "sequential"])

        bad = {"sections": [{"id": "S1", "units": [{"id": "U1", "allowed_files": [".cg/overlay/platform.yaml"], "dependencies": []}]}]}
        code, _ = self._run(bad)
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
