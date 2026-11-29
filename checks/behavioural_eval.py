#!/usr/bin/env python3
"""Deterministic behavioural eval runner: executes SQL assertions on SQLite (sandbox) or BigQuery."""

from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
from pathlib import Path
from typing import Any


def run_sqlite_assertions(db_path: Path, assertions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        for item in assertions:
            cur = conn.execute(item["assertion_sql"])
            row = cur.fetchone()
            col = item["expect"]["column"]
            expected = item["expect"]["equals"]
            actual = row[col] if row is not None else None
            passed = actual == expected
            results.append(
                {
                    "id": item["id"],
                    "question": item.get("question", ""),
                    "passed": passed,
                    "expected": expected,
                    "actual": actual,
                }
            )
    finally:
        conn.close()
    return results


def run_bq_assertions(project_id: str, assertions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for item in assertions:
        proc = subprocess.run(
            ["bq", "query", f"--project_id={project_id}", "--use_legacy_sql=false", "--format=json", item["assertion_sql"]],
            text=True,
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            results.append({"id": item["id"], "passed": False, "error": proc.stderr.strip()})
            continue
        rows = json.loads(proc.stdout) if proc.stdout.strip() else []
        col = item["expect"]["column"]
        expected = item["expect"]["equals"]
        actual = rows[0].get(col) if rows else None
        # bq json returns strings for integers sometimes
        passed = str(actual) == str(expected)
        results.append({"id": item["id"], "passed": passed, "expected": expected, "actual": actual})
    return results


def _coerce_scalar(val: str) -> Any:
    s = val.strip().strip('"').strip("'")
    if s.lower() == "true":
        return True
    if s.lower() == "false":
        return False
    try:
        return int(s) if "." not in s else float(s)
    except ValueError:
        return s


def load_assertions(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() not in (".yaml", ".yml"):
        data = json.loads(text)
        return data["questions"] if isinstance(data, dict) and "questions" in data else data

    try:
        import yaml  # type: ignore

        loaded = yaml.safe_load(text)
        if isinstance(loaded, dict) and isinstance(loaded.get("questions"), list):
            return loaded["questions"]
        return loaded if isinstance(loaded, list) else []
    except Exception:
        pass

    # Stdlib parser for nested questions: [{id, question, assertion_sql, expect: {column, equals}}]
    items: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    in_expect = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip() or line.strip().startswith(("version:", "questions:")):
            continue
        stripped = line.lstrip()
        if stripped.startswith("- id:"):
            if cur:
                items.append(cur)
            cur = {"id": _coerce_scalar(stripped.split(":", 1)[1]), "expect": {}}
            in_expect = False
        elif cur is not None:
            if stripped.startswith("expect:"):
                in_expect = True
            elif in_expect and ":" in stripped and (len(line) - len(stripped)) >= 4:
                k, v = stripped.split(":", 1)
                cur["expect"][k.strip()] = _coerce_scalar(v)
            elif ":" in stripped and not stripped.startswith("- "):
                in_expect = False
                k, v = stripped.split(":", 1)
                if v.strip():
                    cur[k.strip()] = _coerce_scalar(v)
    if cur:
        items.append(cur)
    return items


def main() -> int:
    parser = argparse.ArgumentParser(description="Run behavioural SQL assertions.")
    parser.add_argument("--assertions", type=Path, required=True, help="JSON or YAML file of assertions")
    parser.add_argument("--sqlite-db", type=Path, help="Local SQLite DB for sandbox mode")
    parser.add_argument("--bq-project", help="GCP project ID for BigQuery mode")
    args = parser.parse_args()

    assertions = load_assertions(args.assertions)
    if args.sqlite_db:
        results = run_sqlite_assertions(args.sqlite_db, assertions)
    elif args.bq_project:
        results = run_bq_assertions(args.bq_project, assertions)
    else:
        raise SystemExit("Provide either --sqlite-db or --bq-project")

    passed = all(r["passed"] for r in results)
    pass_rate = (sum(1 for r in results if r["passed"]) / len(results)) if results else 1.0
    print(json.dumps({"check": "behavioural-eval", "passed": passed, "pass_rate": pass_rate, "results": results}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
