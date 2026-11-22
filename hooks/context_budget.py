#!/usr/bin/env python3
"""After-tool hook (Tier 2): tracks session size and signals a clean handoff/restart past threshold."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, emit_block, read_hook_input

DEFAULT_MAX_TOOL_CALLS = 60


def main() -> int:
    payload = read_hook_input()
    count = int(payload.get("tool_call_count") or 0)
    limit = int(payload.get("max_tool_calls") or DEFAULT_MAX_TOOL_CALLS)
    if count >= limit:
        return emit_block(
            f"Context budget reached ({count}/{limit} tool calls). Write handoff.json and restart in a fresh session.",
            hook="context-budget",
        )
    return emit_allow()


if __name__ == "__main__":
    raise SystemExit(main())
