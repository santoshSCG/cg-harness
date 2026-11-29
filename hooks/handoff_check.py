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

    # Cross-check handoff.json against run-record.json so handoff cannot lag behind recorded gates (including G2).
    run_record_file = run_dir / "run-record.json"
    if run_record_file.exists():
        try:
            rr = json.loads(run_record_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            rr = {}
        rr_gates = [g for g in rr.get("gates", []) if isinstance(g, dict) and g.get("gate")]
        ho_gates = {
            g.get("gate"): g.get("decision")
            for g in data.get("gates", [])
            if isinstance(g, dict) and g.get("gate")
        }
        missing_gates = [g["gate"] for g in rr_gates if g["gate"] not in ho_gates]
        if missing_gates:
            return (
                False,
                f"handoff.json is behind run-record.json: missing gate(s) {missing_gates}. Update handoff.json at every stage end.",
                "handoff-check",
            )
        if ho_gates.get("G2") == "approved" and str(data.get("stage", "")).startswith(("plan", "build")):
            return (
                False,
                f"handoff.json stage '{data.get('stage')}' is behind approved G2 gate in run-record.json.",
                "handoff-check",
            )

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
