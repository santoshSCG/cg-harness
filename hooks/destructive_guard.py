#!/usr/bin/env python3
"""Before-tool hook: requires explicit consent for destructive SQL, BigQuery, or bucket operations."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, emit_ask, read_hook_input

DESTRUCTIVE_PATTERNS = [
    (re.compile(r"\bDROP\s+(TABLE|DATASET|VIEW|SCHEMA)\b", re.IGNORECASE), "DROP statement detected"),
    (re.compile(r"\bTRUNCATE\s+TABLE\b", re.IGNORECASE), "TRUNCATE TABLE detected"),
    (re.compile(r"\bCREATE\s+OR\s+REPLACE\s+(TABLE|VIEW)\b", re.IGNORECASE), "CREATE OR REPLACE TABLE/VIEW detected"),
    (re.compile(r"\bDELETE\s+FROM\s+[`\"'\w.:-]+\s*(?:;|$)", re.IGNORECASE), "DELETE without WHERE clause detected"),
    (re.compile(r"\bDELETE\s+FROM\s+[`\"'\w.:-]+\s+WHERE\s+(?:1\s*=\s*1|TRUE)\b", re.IGNORECASE), "Unbounded DELETE (WHERE 1=1 / TRUE) detected"),
    (re.compile(r"\bMERGE\b[\s\S]*\bTHEN\s+DELETE\b", re.IGNORECASE), "MERGE ... THEN DELETE detected"),
    (re.compile(r"\bbq\s+rm\b", re.IGNORECASE), "bq rm operation detected"),
    (re.compile(r"\bbq\s+(?:load|query)\b.*--replace\b", re.IGNORECASE), "bq --replace overwrite detected"),
    (re.compile(r"\b(gsutil\s+rm|gcloud\s+storage\s+rm)\b.*(-r|-R|--recursive|\*)", re.IGNORECASE), "Recursive or wildcard bucket delete detected"),
]


def check(payload: dict) -> tuple[bool, str]:
    parts = [str(payload.get("command") or ""), str(payload.get("sql") or "")]
    ti = payload.get("tool_input")
    if isinstance(ti, dict):
        parts.append(json.dumps(ti))
    elif ti:
        parts.append(str(ti))
    text = " ".join(p for p in parts if p)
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
