#!/usr/bin/env python3
"""Session-start hook: loads active ticket state and latest handoff into context."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, get_active_run_dir, get_workspace_root, read_hook_input


def load_handoff(payload: dict) -> dict | None:
    ws = get_workspace_root(payload)
    run_dir = get_active_run_dir(ws, payload)
    if not run_dir:
        return None
    handoff_file = run_dir / "handoff.json"
    if not handoff_file.exists():
        return None
    return json.loads(handoff_file.read_text(encoding="utf-8"))


def main() -> int:
    payload = read_hook_input()
    handoff = load_handoff(payload)
    if not handoff:
        return emit_allow("No active run handoff found.")
    return emit_allow(
        f"Resuming {handoff.get('ticket_key')} at stage {handoff.get('stage')}",
        extra={"injected_context": handoff},
    )


if __name__ == "__main__":
    raise SystemExit(main())
