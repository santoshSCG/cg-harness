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


def main() -> int:
    parser = argparse.ArgumentParser(description="Run behavioural SQL assertions.")
    parser.add_argument("--assertions", type=Path, required=True, help="JSON file of assertions")
    parser.add_argument("--sqlite-db", type=Path, help="Local SQLite DB for sandbox mode")
    parser.add_argument("--bq-project", help="GCP project ID for BigQuery mode")
    args = parser.parse_args()

    assertions = json.loads(args.assertions.read_text(encoding="utf-8"))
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
