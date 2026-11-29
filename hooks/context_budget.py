#!/usr/bin/env python3
"""Two-tier context budget hook (soft /compact at 40/0.70, hard stop at 60/0.90).

Antigravity protojson contract:
- PostToolUse: writes .cg/runs/<KEY>/budget-state.json and prints strictly {} (exit 0).
- PreToolUse: reads budget-state.json and emits {"decision": "deny", "reason": "..."} on hard_stop.
- Flat test payloads: soft warning -> exit 0; hard stop -> exit 2.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (
    emit_allow,
    emit_block,
    get_active_run_dir,
    get_antigravity_event,
    get_workspace_root,
    is_antigravity_mode,
    read_hook_input,
)

DEFAULT_COMPACT_TOOL_CALLS = 40
DEFAULT_MAX_TOOL_CALLS = 60
SOFT_UTILIZATION = 0.70
HARD_UTILIZATION = 0.90


def evaluate_budget(payload: dict) -> tuple[str, str]:
    count = int(payload.get("tool_call_count") or 0)
    compact_limit = int(payload.get("compact_at_tool_calls") or DEFAULT_COMPACT_TOOL_CALLS)
    max_limit = int(payload.get("max_tool_calls") or DEFAULT_MAX_TOOL_CALLS)
    util = float(payload.get("token_utilization") or 0.0)

    if count >= max_limit or util >= HARD_UTILIZATION:
        reason = (
            f"Context budget reached ({count}/{max_limit} tool calls, util={util:.2f}). "
            "Write handoff.json and run /compact or restart in a fresh session."
        )
        return "hard_stop", reason
    if count >= compact_limit or util >= SOFT_UTILIZATION:
        reason = (
            f"Context budget soft limit ({count}/{max_limit} tool calls, util={util:.2f}). "
            "Run /compact or checkpoint to .cg/runs/<KEY>/handoff.json before continuing."
        )
        return "soft_compact", reason
    return "ok", ""


def main() -> int:
    payload = read_hook_input()
    ws = get_workspace_root(payload)
    run_dir = get_active_run_dir(ws, payload)

    if is_antigravity_mode():
        event = get_antigravity_event()
        if event == "PreToolUse":
            if run_dir and (run_dir / "budget-state.json").exists():
                try:
                    state = json.loads((run_dir / "budget-state.json").read_text(encoding="utf-8"))
                    if state.get("status") == "hard_stop":
                        return emit_block(state.get("reason", "Context budget hard stop."), hook="context-budget")
                except json.JSONDecodeError:
                    pass
            return emit_allow()
        # PostToolUse: compute/persist budget-state.json and emit strictly {}
        status, reason = evaluate_budget(payload)
        if run_dir:
            state = {
                "tool_call_count": int(payload.get("tool_call_count") or 0),
                "token_utilization": float(payload.get("token_utilization") or 0.0),
                "status": status,
                "reason": reason,
            }
            (run_dir / "budget-state.json").write_text(json.dumps(state), encoding="utf-8")
        print("{}")
        return 0

    status, reason = evaluate_budget(payload)
    if status == "hard_stop":
        return emit_block(reason, hook="context-budget")
    if status == "soft_compact":
        return emit_allow(message=reason, extra={"status": "soft_compact"})
    return emit_allow()


if __name__ == "__main__":
    raise SystemExit(main())
