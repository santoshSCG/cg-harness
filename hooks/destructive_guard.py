#!/usr/bin/env python3
"""Before-tool hook: requires explicit consent for destructive SQL or bucket operations."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, emit_ask, read_hook_input

DESTRUCTIVE_PATTERNS = [
    (re.compile(r"\bDROP\s+(TABLE|DATASET|VIEW|SCHEMA)\b", re.IGNORECASE), "DROP statement detected"),
    (re.compile(r"\bTRUNCATE\s+TABLE\b", re.IGNORECASE), "TRUNCATE TABLE detected"),
    (re.compile(r"\bDELETE\s+FROM\s+[`\"'\w.-]+\s*(?:;|$)", re.IGNORECASE), "DELETE without WHERE clause detected"),
    (re.compile(r"\b(gsutil\s+rm|gcloud\s+storage\s+rm)\b.*(-r|-R|--recursive)", re.IGNORECASE), "Recursive bucket delete detected"),
]


def check(payload: dict) -> tuple[bool, str]:
    text = str(payload.get("command") or payload.get("sql") or payload.get("tool_input") or "")
    for pat, label in DESTRUCTIVE_PATTERNS:
        if pat.search(text):
            return False, f"{label}. Explicit human consent required."
    return True, ""


def main() -> int:
    payload = read_hook_input()
    ok, reason = check(payload)
    if not ok:
        return emit_ask(reason, hook="destructive-guard")
    return emit_allow()


if __name__ == "__main__":
    raise SystemExit(main())
