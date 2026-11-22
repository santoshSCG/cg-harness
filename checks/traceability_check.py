#!/usr/bin/env python3
"""Deterministic checker: verifies R-XX requirement traceability from spec.json to plan.json and detects unit cycles."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def check_traceability(spec: dict, plan: dict) -> list[str]:
    errors: list[str] = []
    spec_ids = {r["id"] for r in spec.get("requirements", []) if "id" in r}
    mapped_ids: set[str] = set()
    units_by_id: dict[str, list[str]] = {}

    for section in plan.get("sections", []):
        for unit in section.get("units", []):
            uid = unit.get("id", "<unknown>")
            units_by_id[uid] = list(unit.get("dependencies", []))
            for rid in unit.get("requirement_ids", []):
                mapped_ids.add(rid)
                if spec_ids and rid not in spec_ids:
                    errors.append(f"Unit '{uid}' references unknown requirement ID '{rid}'.")

    missing = sorted(spec_ids - mapped_ids)
    for rid in missing:
        errors.append(f"Requirement '{rid}' from spec.json is not mapped to any unit in plan.json.")

    # Detect dependency cycles (DFS)
    state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done

    def dfs(node: str) -> bool:
        state[node] = 1
        for dep in units_by_id.get(node, []):
            if dep not in units_by_id:
                errors.append(f"Unit '{node}' depends on unknown unit '{dep}'.")
                continue
            if state.get(dep, 0) == 1:
                errors.append(f"Dependency cycle detected involving unit '{node}' -> '{dep}'.")
                return True
            if state.get(dep, 0) == 0 and dfs(dep):
                return True
        state[node] = 2
        return False

    for uid in units_by_id:
        if state.get(uid, 0) == 0:
            dfs(uid)

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify requirement traceability from spec to plan.")
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    args = parser.parse_args()

    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    errors = check_traceability(spec, plan)
    print(json.dumps({"check": "traceability-check", "passed": len(errors) == 0, "errors": errors}))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
