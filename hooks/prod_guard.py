#!/usr/bin/env python3
"""Before-tool hook: blocks commands, SQL, or MCP calls targeting non-allowlisted GCP projects, datasets, or buckets."""

from __future__ import annotations

import fnmatch
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, emit_block, get_workspace_root, load_allowlists, read_hook_input

PROJECT_FLAG_PATTERN = re.compile(r"--project(?:_id)?[=\s]+([a-z0-9-]+)", re.IGNORECASE)
# Match GCP resource names (`projects/<id>/...` at token start) or googleapis URLs, never filesystem paths like `/Users/x/capgem_projects/AI-SPOC`.
PROJECT_RESOURCE_PATTERN = re.compile(
    r"(?:googleapis\.com/[^\s\"']*?/|(?<![A-Za-z0-9_/-]))projects/([a-z0-9-]+)(?=/|$|[\s\"'])",
    re.IGNORECASE,
)
STRIP_FS_DIR_PATTERN = re.compile(
    r"""(?:(?:^|&&|;|\|\|)\s*cd|\s-C)\s+(?:"[^"]+"|'[^']+'|[^\s;&|]+)"""
)
BUCKET_PATTERN = re.compile(r"gs://([a-z0-9._-]+)", re.IGNORECASE)

# Qualified table/dataset references:
#   project:dataset.table  |  project:dataset  |  project.dataset.table  |  FROM/JOIN/INTO/TABLE dataset.table
PROJ_COLON_DS = re.compile(r"(?<![A-Za-z0-9_/-])([a-z][a-z0-9-]{3,}):([A-Za-z_][A-Za-z0-9_]*)(?:\.[A-Za-z_][A-Za-z0-9_]*)?")
THREE_PART_TABLE = re.compile(r"`?([a-z][a-z0-9-]{3,})\.([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)`?")
SQL_TWO_PART_TABLE = re.compile(
    r"\b(?:FROM|JOIN|INTO|UPDATE|TABLE|VIEW)\s+`?([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)`?",
    re.IGNORECASE,
)

IGNORED_DATASET_PREFIXES = {"information_schema", "region-us", "region-eu"}


def _matches_any(value: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(value, pat) for pat in patterns)


def _extract_text(payload: dict) -> str:
    parts = [
        str(payload.get("command") or ""),
        str(payload.get("sql") or ""),
    ]
    tool_input = payload.get("tool_input")
    if isinstance(tool_input, dict):
        parts.append(json.dumps(tool_input))
    elif tool_input:
        parts.append(str(tool_input))
    return " ".join(p for p in parts if p)


def _is_sql_or_bq_context(payload: dict) -> bool:
    cmd = str(payload.get("command") or "")
    if re.search(r"\bbq\b", cmd):
        return True
    if payload.get("sql"):
        return True
    tool_name = str(payload.get("tool_name") or payload.get("tool") or "").lower()
    if "bigquery" in tool_name or "execute_sql" in tool_name:
        return True
    target = str(payload.get("target_file") or "")
    if target.lower().endswith(".sql"):
        return True
    tool_input = payload.get("tool_input")
    if isinstance(tool_input, dict) and tool_input.get("sql"):
        return True
    return False


def check(payload: dict) -> tuple[bool, str]:
    ws = get_workspace_root(payload)
    allowlists = load_allowlists(ws)
    allowed_projects = list(allowlists.get("gcp_projects", []))
    allowed_datasets = list(allowlists.get("bigquery_datasets", []))
    allowed_buckets = list(allowlists.get("gcs_buckets", []))

    text = _extract_text(payload)
    if not text.strip():
        return True, ""

    # 1. Explicit project flags and GCP resource paths (--project, --project_id, projects/<id> resource/googleapis URL)
    # Strip cd/-C filesystem directory arguments so local paths never match projects/<id>.
    project_scan_text = STRIP_FS_DIR_PATTERN.sub(" ", text)
    for pat in (PROJECT_FLAG_PATTERN, PROJECT_RESOURCE_PATTERN):
        for proj in pat.findall(project_scan_text):
            if allowed_projects and not _matches_any(proj, allowed_projects):
                return False, f"GCP project '{proj}' is not in .cg/overlay/allowlists.yaml"
            if not allowed_projects and ("prod" in proj.lower() or "prd" in proj.lower()):
                return False, f"Blocked potential production GCP project '{proj}'"

    # 2. GCS buckets
    for bucket in BUCKET_PATTERN.findall(text):
        if allowed_buckets and not _matches_any(bucket, allowed_buckets):
            return False, f"GCS bucket '{bucket}' is not in .cg/overlay/allowlists.yaml"
        if not allowed_buckets and ("prod" in bucket.lower() or "prd" in bucket.lower()):
            return False, f"Blocked potential production GCS bucket '{bucket}'"

    # 3-5. Dataset/table references: only parse in SQL text, .sql files, BigQuery MCP calls, or bq CLI arguments
    if not _is_sql_or_bq_context(payload):
        return True, ""

    # Fail closed: if a BigQuery/SQL operation is attempted without any .cg/overlay/allowlists.yaml, deny.
    if not allowlists:
        return False, "Fail-closed: no .cg/overlay/allowlists.yaml found for BigQuery/SQL command. Open the repo containing .cg/ or run /cg-init."

    # 3. project:dataset[.table] references (bq CLI style)
    for proj, ds in PROJ_COLON_DS.findall(text):
        if allowed_projects and not _matches_any(proj, allowed_projects):
            return False, f"GCP project '{proj}' (in '{proj}:{ds}') is not allowlisted."
        if allowed_datasets and ds.lower() not in IGNORED_DATASET_PREFIXES and not _matches_any(ds, allowed_datasets):
            return False, f"BigQuery dataset '{ds}' (in '{proj}:{ds}') is not in bigquery_datasets allowlist."

    # 4. project.dataset.table references (Standard SQL 3-part)
    for proj, ds, _tbl in THREE_PART_TABLE.findall(text):
        if allowed_projects and not _matches_any(proj, allowed_projects):
            return False, f"GCP project '{proj}' (in '{proj}.{ds}') is not allowlisted."
        if allowed_datasets and ds.lower() not in IGNORED_DATASET_PREFIXES and not _matches_any(ds, allowed_datasets):
            return False, f"BigQuery dataset '{ds}' (in '{proj}.{ds}') is not in bigquery_datasets allowlist."

    # 5. SQL 2-part dataset.table references (FROM/JOIN/INTO/UPDATE/TABLE dataset.table)
    if allowed_datasets:
        for ds, _tbl in SQL_TWO_PART_TABLE.findall(text):
            if ds.lower() in IGNORED_DATASET_PREFIXES:
                continue
            # Skip if this ds is actually a project ID from a 3-part match already checked above
            if allowed_projects and _matches_any(ds, allowed_projects):
                continue
            if not _matches_any(ds, allowed_datasets):
                return False, f"BigQuery dataset '{ds}' is not in bigquery_datasets allowlist ({allowed_datasets})."

    return True, ""


def main() -> int:
    payload = read_hook_input()
    ok, reason = check(payload)
    if not ok:
        return emit_block(reason, hook="prod-guard")
    return emit_allow()


if __name__ == "__main__":
    raise SystemExit(main())
