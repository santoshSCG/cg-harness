#!/usr/bin/env python3
"""Before-tool hook: blocks commands or MCP calls targeting non-allowlisted GCP resources."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, emit_block, get_workspace_root, load_allowlists, read_hook_input

PROJECT_PATTERNS = [
    re.compile(r"--project[=\s]+([a-z0-9-]+)", re.IGNORECASE),
    re.compile(r"projects/([a-z0-9-]+)", re.IGNORECASE),
]
BUCKET_PATTERN = re.compile(r"gs://([a-z0-9._-]+)", re.IGNORECASE)


def check(payload: dict) -> tuple[bool, str]:
    ws = get_workspace_root(payload)
    allowlists = load_allowlists(ws)
    allowed_projects = set(allowlists.get("gcp_projects", []))
    allowed_buckets = set(allowlists.get("gcs_buckets", []))

    command = str(payload.get("command") or payload.get("tool_input") or "")

    for pat in PROJECT_PATTERNS:
        for match in pat.findall(command):
            if allowed_projects and match not in allowed_projects:
                return False, f"GCP project '{match}' is not in .cg/overlay/allowlists.yaml"
            if not allowed_projects and ("prod" in match.lower()):
                return False, f"Blocked potential production GCP project '{match}'"

    for bucket in BUCKET_PATTERN.findall(command):
        if allowed_buckets and bucket not in allowed_buckets:
            return False, f"GCS bucket '{bucket}' is not in .cg/overlay/allowlists.yaml"
        if not allowed_buckets and ("prod" in bucket.lower()):
            return False, f"Blocked potential production GCS bucket '{bucket}'"

    return True, ""


def main() -> int:
    payload = read_hook_input()
    ok, reason = check(payload)
    if not ok:
        return emit_block(reason, hook="prod-guard")
    return emit_allow()


if __name__ == "__main__":
    raise SystemExit(main())
