#!/usr/bin/env python3
"""Before-tool hook: blocks file writes outside files declared in active plan.json."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, emit_block, get_active_run_dir, get_workspace_root, read_hook_input


def _collect_allowed_files(plan: dict, active_unit_id: str | None) -> set[str]:
    allowed: set[str] = set()
    unit_ids = {u.strip() for u in str(active_unit_id).split(",") if u.strip()} if active_unit_id else set()
    for section in plan.get("sections", []):
        for unit in section.get("units", []):
            if unit_ids and unit.get("id") not in unit_ids:
                continue
            for f in unit.get("allowed_files", []):
                allowed.add(Path(f).as_posix().lstrip("./"))
    return allowed


def check(payload: dict) -> tuple[bool, str]:
    target = payload.get("target_file") or payload.get("path")
    if not target:
        return True, ""

    ws = get_workspace_root(payload)
    target_path = Path(str(target))
    try:
        rel = target_path.resolve().relative_to(ws).as_posix()
    except ValueError:
        rel = target_path.as_posix().lstrip("./")

    if rel.startswith(".cg/"):
        return True, ""

    run_dir = get_active_run_dir(ws, payload)
    if not run_dir or not (run_dir / "plan.json").exists():
        return True, ""

    plan = json.loads((run_dir / "plan.json").read_text(encoding="utf-8"))
    active_unit_id = payload.get("unit_id") or os.environ.get("CG_UNIT_ID")
    if not active_unit_id and (run_dir / "handoff.json").exists():
        handoff = json.loads((run_dir / "handoff.json").read_text(encoding="utf-8"))
        active_unit_id = handoff.get("active_unit_id")

    allowed = _collect_allowed_files(plan, active_unit_id)
    if allowed and rel not in allowed:
        return False, f"File '{rel}' is outside declared plan.json scope ({sorted(allowed)})."
    return True, ""


def main() -> int:
    payload = read_hook_input()
    ok, reason = check(payload)
    if not ok:
        return emit_block(reason, hook="scope-guard")
    return emit_allow()


if __name__ == "__main__":
    raise SystemExit(main())
