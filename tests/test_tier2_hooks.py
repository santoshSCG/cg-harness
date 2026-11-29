"""Unit tests for all 4 Tier 2 cg-harness hooks."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS_DIR = ROOT / "hooks"


def run_hook(script: str, payload: dict) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(HOOKS_DIR / script)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=False,
    )
    out = json.loads(proc.stdout.strip()) if proc.stdout.strip() else {}
    return proc.returncode, out


class TestTier2Hooks(unittest.TestCase):
    def test_cost_guard(self) -> None:
        code, out = run_hook("cost_guard.py", {"estimated_bytes": 20_000_000_000, "max_query_bytes": 10_000_000_000})
        self.assertEqual(code, 2)
        self.assertEqual(out["decision"], "ask")

        code, out = run_hook("cost_guard.py", {"run_cost_usd": 6.0, "max_run_cost_usd": 5.0})
        self.assertEqual(code, 2)
        self.assertEqual(out["decision"], "block")

        code, out = run_hook("cost_guard.py", {"estimated_bytes": 1024, "run_cost_usd": 0.1})
        self.assertEqual(code, 0)

    def test_label_inject(self) -> None:
        code, out = run_hook("label_inject.py", {"command": "bq query 'SELECT 1'", "ticket_key": "SAND-001"})
        self.assertEqual(code, 0)
        self.assertIn("--label=cg_ticket:sand-001", out["modified_command"])

    def test_untrusted_output(self) -> None:
        code, out = run_hook("untrusted_output.py", {"tool_name": "dak-bigquery"})
        self.assertEqual(code, 0)
        self.assertIn("UNTRUSTED_DATA", out.get("annotation", ""))

    def test_context_budget(self) -> None:
        code, out = run_hook("context_budget.py", {"tool_call_count": 10, "max_tool_calls": 60})
        self.assertEqual(code, 0)
        self.assertEqual(out["decision"], "allow")

        code, out = run_hook("context_budget.py", {"tool_call_count": 40, "max_tool_calls": 60})
        self.assertEqual(code, 0)
        self.assertEqual(out["decision"], "allow")
        self.assertIn("/compact", out.get("message", ""))

        code, out = run_hook("context_budget.py", {"tool_call_count": 60, "max_tool_calls": 60})
        self.assertEqual(code, 2)
        self.assertEqual(out["decision"], "block")

        code, out = run_hook("context_budget.py", {"token_utilization": 0.75})
        self.assertEqual(code, 0)
        self.assertIn("/compact", out.get("message", ""))

        code, out = run_hook("context_budget.py", {"token_utilization": 0.92})
        self.assertEqual(code, 2)
        self.assertEqual(out["decision"], "block")


if __name__ == "__main__":
    unittest.main()
