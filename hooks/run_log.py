#!/usr/bin/env python3
"""After-tool hook: appends tool call metadata and timing to .cg/runs/<KEY>/run.log."""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, get_active_run_dir, get_workspace_root, read_hook_input


def record(payload: dict) -> Path | None:
    ws = get_workspace_root(payload)
    run_dir = get_active_run_dir(ws, payload)
    if not run_dir:
        return None
    log_path = run_dir / "run.log"
    entry = {
        "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
        "tool": payload.get("tool_name") or payload.get("tool") or "unknown",
        "duration_ms": payload.get("duration_ms"),
        "status": payload.get("status", "ok"),
    }
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")
    return log_path


def main() -> int:
    payload = read_hook_input()
    record(payload)
    return emit_allow()


if __name__ == "__main__":
    raise SystemExit(main())
