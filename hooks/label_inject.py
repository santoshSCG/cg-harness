#!/usr/bin/env python3
"""Before-tool hook (Tier 2): injects ticket key label into bq and gcloud operations for billing attribution."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, read_hook_input


def inject_label(command: str, ticket_key: str) -> str:
    if not ticket_key or not command:
        return command
    safe_key = re.sub(r"[^a-z0-9_-]", "-", ticket_key.lower())
    if command.startswith("bq ") and "--label" not in command:
        return command.replace("bq ", f"bq --label=cg_ticket:{safe_key} ", 1)
    if command.startswith("gcloud ") and "--labels" not in command and ("builds submit" in command or "dataproc" in command):
        return f"{command} --labels=cg_ticket={safe_key}"
    return command


def main() -> int:
    payload = read_hook_input()
    cmd = str(payload.get("command") or "")
    ticket_key = str(payload.get("ticket_key") or os.environ.get("CG_TICKET_KEY") or "")
    modified = inject_label(cmd, ticket_key)
    extra = {"modified_command": modified} if modified != cmd else None
    return emit_allow(extra=extra)


if __name__ == "__main__":
    raise SystemExit(main())
