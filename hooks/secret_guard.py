#!/usr/bin/env python3
"""Before-tool hook: blocks writing tokens, OAuth tokens, SA keys, or credentials into files or commands."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, emit_block, read_hook_input

SECRET_PATTERNS = [
    (re.compile(r"ghp_[A-Za-z0-9]{36}"), "GitHub classic PAT"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{20,}"), "GitHub fine-grained PAT"),
    (re.compile(r"AIza[0-9A-Za-z\-_]{35}"), "Google API key"),
    (re.compile(r"ya29\.[0-9A-Za-z\-_]{20,}"), "Google OAuth access token"),
    (re.compile(r'"type"\s*:\s*"service_account"'), "GCP service account key JSON"),
    (re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"), "Private key block"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key"),
]


def check(payload: dict) -> tuple[bool, str]:
    text = " ".join(
        str(payload.get(k) or "")
        for k in ("content", "new_content", "command", "tool_input", "body")
    )
    for pat, label in SECRET_PATTERNS:
        if pat.search(text):
            return False, f"Potential secret detected ({label}). Never write credentials into files, commits, or tickets."
    return True, ""


def main() -> int:
    payload = read_hook_input()
    ok, reason = check(payload)
    if not ok:
        return emit_block(reason, hook="secret-guard")
    return emit_allow()


if __name__ == "__main__":
    raise SystemExit(main())
