"""Unit tests for cg-harness JSON schemas and skill-map.yaml (stdlib-compatible)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS_DIR = ROOT / "schemas"


class TestSchemasAndSkillMap(unittest.TestCase):
    EXPECTED_SCHEMAS = [
        "brief.schema.json",
        "spec.schema.json",
        "plan.schema.json",
        "impact.schema.json",
        "test-report.schema.json",
        "review.schema.json",
        "handoff.schema.json",
        "run-record.schema.json",
        "triage-card.schema.json",
        "flywheel-proposals.schema.json",
    ]

    def test_all_schemas_exist_and_parse(self) -> None:
        for name in self.EXPECTED_SCHEMAS:
            path = SCHEMAS_DIR / name
            self.assertTrue(path.exists(), f"Missing schema: {name}")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data.get("type"), "object")
            self.assertIn("required", data)

    def test_plan_schema_requires_unit_type_and_requirement_ids(self) -> None:
        plan_schema = json.loads((SCHEMAS_DIR / "plan.schema.json").read_text(encoding="utf-8"))
        unit_required = set(
            plan_schema["properties"]["sections"]["items"]["properties"]["units"]["items"]["required"]
        )
        self.assertIn("unit_type", unit_required)
        self.assertIn("requirement_ids", unit_required)

    def test_handoff_and_run_record_require_gates(self) -> None:
        for name in ("handoff.schema.json", "run-record.schema.json"):
            schema = json.loads((SCHEMAS_DIR / name).read_text(encoding="utf-8"))
            self.assertIn("gates", schema["required"])
            gate_req = set(schema["properties"]["gates"]["items"]["required"])
            self.assertEqual(gate_req, {"gate", "decision", "who", "when", "note"})

    def test_run_record_has_field_test_metrics(self) -> None:
        schema = json.loads((SCHEMAS_DIR / "run-record.schema.json").read_text(encoding="utf-8"))
        req = set(schema["required"])
        for field in (
            "ticket_type",
            "size_bucket",
            "human_minutes_per_gate",
            "wall_clock_minutes",
            "baseline_estimate_minutes",
            "baseline_source",
            "reopened_14d",
        ):
            self.assertIn(field, req, f"run-record.schema.json missing required field {field}")
        gate_props = schema["properties"]["gates"]["items"]["properties"]
        for gfield in ("gate_presented_at", "presented_at_source", "gate_decided_at", "human_minutes", "self_report_minutes"):
            self.assertIn(gfield, gate_props)

    def test_skill_map_covers_plan_unit_types(self) -> None:
        plan_schema = json.loads((SCHEMAS_DIR / "plan.schema.json").read_text(encoding="utf-8"))
        unit_types = plan_schema["properties"]["sections"]["items"]["properties"]["units"]["items"][
            "properties"
        ]["unit_type"]["enum"]
        skill_map_text = (ROOT / "skill-map.yaml").read_text(encoding="utf-8")
        for ut in unit_types:
            self.assertIn(f"  {ut}:", skill_map_text, f"skill-map.yaml missing unit_type {ut}")
        self.assertGreaterEqual(skill_map_text.count("default_model_tier:"), len(unit_types))

    def test_agents_md_stays_within_static_context_ceiling(self) -> None:
        agents_md = (ROOT / "rules" / "AGENTS.md").read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(agents_md), 50, "rules/AGENTS.md exceeds 50-line static context ceiling")

    def test_run_record_schema_supports_token_routing_and_flywheel(self) -> None:
        schema = json.loads((SCHEMAS_DIR / "run-record.schema.json").read_text(encoding="utf-8"))
        props = schema["properties"]
        for key in ("routing_policy", "token_usage", "flywheel_proposals"):
            self.assertIn(key, props)


if __name__ == "__main__":
    unittest.main()
