#!/usr/bin/env python3
"""Diagnostic probe hook (B4): captures raw stdin payload and hook env vars to a JSONL file."""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
from pathlib import Path

PROBE_LOG = Path(os.environ.get("CG_HOOK_PROBE_LOG", "/tmp/cg-harness-hook-probe.jsonl"))


def main() -> int:
    event_hint = sys.argv[1] if len(sys.argv) > 1 else "unknown"
    raw_stdin = sys.stdin.read()
    try:
        parsed = json.loads(raw_stdin) if raw_stdin.strip() else None
    except json.JSONDecodeError:
        parsed = None

    record = {
        "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
        "event_hint": event_hint,
        "cwd": os.getcwd(),
        "env": {
            k: os.environ.get(k)
            for k in ("PLUGIN_ROOT", "CLAUDE_PLUGIN_ROOT", "ANTIGRAVITY_PLUGIN_ROOT", "CG_WORKSPACE")
            if os.environ.get(k) is not None
        },
        "raw_stdin": raw_stdin,
        "parsed": parsed,
    }
    PROBE_LOG.parent.mkdir(parents=True, exist_ok=True)
    with PROBE_LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")

    print(json.dumps({"decision": "allow"} if event_hint == "PreToolUse" else {}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
