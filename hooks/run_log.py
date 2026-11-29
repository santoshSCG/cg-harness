#!/usr/bin/env python3
"""After-tool hook: appends sanitized tool call, trajectory, and optional token telemetry to run.log."""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, get_active_run_dir, get_workspace_root, read_hook_input

SECRET_REDACT_PATTERNS = [
    re.compile(r"ghp_[A-Za-z0-9]{36}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
    re.compile(r"ya29\.[0-9A-Za-z\-_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
]

OPTIONAL_TELEMETRY_KEYS = (
    "stage",
    "agent",
    "model",
    "input_tokens",
    "output_tokens",
    "cached_input_tokens",
)


def _sanitize_command(cmd: object) -> str | None:
    if not cmd:
        return None
    text = str(cmd)
    for pat in SECRET_REDACT_PATTERNS:
        text = pat.sub("[REDACTED]", text)
    return text[:240]


def record(payload: dict) -> Path | None:
    ws = get_workspace_root(payload)
    run_dir = get_active_run_dir(ws, payload)
    if not run_dir:
        return None
    log_path = run_dir / "run.log"
    entry: dict = {
        "source": "hook",
        "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
        "tool": payload.get("tool_name") or payload.get("tool") or "unknown",
        "target_file": payload.get("target_file") or None,
        "command": _sanitize_command(payload.get("command")),
        "exit_code": payload.get("exit_code"),
        "duration_ms": payload.get("duration_ms"),
        "status": payload.get("status", "ok"),
    }
    for key in OPTIONAL_TELEMETRY_KEYS:
        if payload.get(key) is not None:
            entry[key] = payload[key]
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")
    return log_path


def main() -> int:
    payload = read_hook_input()
    record(payload)
    return emit_allow()


if __name__ == "__main__":
    raise SystemExit(main())
