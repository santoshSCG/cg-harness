#!/usr/bin/env python3
"""Deterministic checker: verifies changed files stay within plan.json allowed_files."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


def collect_allowed_files(plan: dict, unit_id: str | None = None) -> set[str]:
    allowed: set[str] = set()
    for section in plan.get("sections", []):
        for unit in section.get("units", []):
            if unit_id and unit.get("id") != unit_id:
                continue
            for f in unit.get("allowed_files", []):
                allowed.add(Path(f).as_posix().lstrip("./"))
    return allowed


def check_scope(changed_files: list[str], allowed_files: set[str]) -> list[str]:
    violations: list[str] = []
    for f in changed_files:
        norm = Path(f).as_posix().lstrip("./")
        if not norm or norm.startswith(".cg/"):
            continue
        if allowed_files and norm not in allowed_files:
            violations.append(f"Out-of-scope file modified: '{norm}'")
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description="Check changed files against plan.json scope.")
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--unit-id", default=None)
    parser.add_argument("--files", nargs="*", help="Explicit list of changed files (defaults to git diff --name-only)")
    parser.add_argument("--base", default="HEAD")
    args = parser.parse_args()

    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    allowed = collect_allowed_files(plan, args.unit_id)

    if args.files is not None:
        changed = args.files
    else:
        proc = subprocess.run(["git", "diff", "--name-only", args.base], text=True, capture_output=True, check=False)
        changed = [line.strip() for line in proc.stdout.splitlines() if line.strip()]

    violations = check_scope(changed, allowed)
    print(json.dumps({"check": "scope-check", "passed": len(violations) == 0, "violations": violations}))
    return 0 if not violations else 1


if __name__ == "__main__":
    raise SystemExit(main())
