#!/usr/bin/env python3
"""Session-end / Stop hook: ensures handoff.json is written and surfaces context-budget advisories."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, emit_block, get_active_run_dir, get_workspace_root, read_hook_input

REQUIRED_FIELDS = {"ticket_key", "workflow", "stage", "status", "completed_steps", "next_action", "gates", "updated_at"}


def check(payload: dict) -> tuple[bool, str, str]:
    ws = get_workspace_root(payload)
    run_dir = get_active_run_dir(ws, payload)
    if not run_dir:
        return True, "", "handoff-check"

    # Avoid infinite Stop continuation loops
    if payload.get("continuationActive"):
        return True, "", "handoff-check"

    handoff_file = run_dir / "handoff.json"
    if not handoff_file.exists():
        return False, f"Missing {handoff_file}. Write handoff.json before closing session.", "handoff-check"

    try:
        data = json.loads(handoff_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return False, f"Invalid JSON in handoff.json: {exc}", "handoff-check"

    missing = sorted(REQUIRED_FIELDS - set(data.keys()))
    if missing:
        return False, f"handoff.json missing required fields: {missing}", "handoff-check"

    budget_file = run_dir / "budget-state.json"
    if budget_file.exists():
        try:
            state = json.loads(budget_file.read_text(encoding="utf-8"))
            if state.get("status") in ("soft_compact", "hard_stop"):
                return False, state.get("reason", "Run /compact or checkpoint to handoff.json."), "context-budget"
        except json.JSONDecodeError:
            pass

    return True, "", "handoff-check"


def main() -> int:
    payload = read_hook_input()
    ok, reason, hook_name = check(payload)
    if not ok:
        return emit_block(reason, hook=hook_name)
    return emit_allow()


if __name__ == "__main__":
    raise SystemExit(main())
