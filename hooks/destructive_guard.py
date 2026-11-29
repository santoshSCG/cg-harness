#!/usr/bin/env python3
"""Before-tool hook: denies destructive SQL, BigQuery, or bucket operations by default unless approved at G1 in plan.json."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, emit_block, get_active_run_dir, get_workspace_root, read_hook_input

DESTRUCTIVE_PATTERNS = [
    ("drop", re.compile(r"\bDROP\s+(TABLE|DATASET|VIEW|SCHEMA)\b", re.IGNORECASE), "DROP statement detected"),
    ("truncate", re.compile(r"\bTRUNCATE\s+TABLE\b", re.IGNORECASE), "TRUNCATE TABLE detected"),
    ("create_or_replace", re.compile(r"\bCREATE\s+OR\s+REPLACE\s+(TABLE|VIEW)\b", re.IGNORECASE), "CREATE OR REPLACE TABLE/VIEW detected"),
    ("delete_unbounded", re.compile(r"\bDELETE\s+FROM\s+[`\"'\w.:-]+\s*(?:;|$)", re.IGNORECASE), "DELETE without WHERE clause detected"),
    ("delete_unbounded", re.compile(r"\bDELETE\s+FROM\s+[`\"'\w.:-]+\s+WHERE\s+(?:1\s*=\s*1|TRUE)\b", re.IGNORECASE), "Unbounded DELETE (WHERE 1=1 / TRUE) detected"),
    ("merge_delete", re.compile(r"\bMERGE\b[\s\S]*\bTHEN\s+DELETE\b", re.IGNORECASE), "MERGE ... THEN DELETE detected"),
    ("bq_rm", re.compile(r"\bbq\s+rm\b", re.IGNORECASE), "bq rm operation detected"),
    ("bq_replace", re.compile(r"\bbq\s+(?:load|query)\b.*--replace\b", re.IGNORECASE), "bq --replace overwrite detected"),
    ("bucket_delete", re.compile(r"\b(gsutil\s+rm|gcloud\s+storage\s+rm)\b.*(-r|-R|--recursive|\*)", re.IGNORECASE), "Recursive or wildcard bucket delete detected"),
]


def _is_approved_in_plan(payload: dict, op_code: str, text: str) -> bool:
    ws = get_workspace_root(payload)
    run_dir = get_active_run_dir(ws, payload)
    if not run_dir:
        return False
    plan_file = run_dir / "plan.json"
    handoff_file = run_dir / "handoff.json"
    if not plan_file.exists() or not handoff_file.exists():
        return False
    try:
        plan = json.loads(plan_file.read_text(encoding="utf-8"))
        handoff = json.loads(handoff_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False

    # Require G1 approval in handoff.json
    g1_approved = any(
        isinstance(g, dict) and g.get("gate") == "G1" and g.get("decision") == "approved"
        for g in handoff.get("gates", [])
    )
    if not g1_approved:
        return False

    active_raw = str(handoff.get("active_unit_id") or "")
    active_ids = {u.strip() for u in active_raw.split(",") if u.strip()}
    for sec in plan.get("sections", []):
        for unit in sec.get("units", []):
            if active_ids and unit.get("id") not in active_ids:
                continue
            allowed = unit.get("allowed_destructive") or []
            for entry in allowed:
                s = str(entry).strip()
                if s and (s.lower() == op_code.lower() or s in text):
                    return True
    return False


def check(payload: dict) -> tuple[bool, str]:
    parts = [str(payload.get("command") or ""), str(payload.get("sql") or "")]
    ti = payload.get("tool_input")
    if isinstance(ti, dict):
        parts.append(json.dumps(ti))
    elif ti:
        parts.append(str(ti))
    text = " ".join(p for p in parts if p)
    for op_code, pat, label in DESTRUCTIVE_PATTERNS:
        if pat.search(text):
            if _is_approved_in_plan(payload, op_code, text):
                return True, ""
            return False, f"{label}. Denied by default unless listed in plan.json allowed_destructive for the active unit and approved at G1."
    return True, ""


def main() -> int:
    payload = read_hook_input()
    ok, reason = check(payload)
    if not ok:
        return emit_block(reason, hook="destructive-guard")
    return emit_allow()


if __name__ == "__main__":
    raise SystemExit(main())
