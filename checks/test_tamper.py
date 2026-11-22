#!/usr/bin/env python3
"""Deterministic checker: detects test tampering (deleted tests, skip markers, removed assertions)."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SKIP_PATTERNS = [
    re.compile(r"^\+.*@pytest\.mark\.skip"),
    re.compile(r"^\+.*@unittest\.skip"),
    re.compile(r"^\+.*\bpytest\.skip\s*\("),
    re.compile(r"^\+.*\b(xit|xdescribe|test\.skip)\s*\("),
]


def _is_test_path(path: str) -> bool:
    p = path.lower()
    return "test" in Path(p).name or "/tests/" in p or p.startswith("tests/")


def check_diff(diff_text: str, allow_test_modification: bool = False) -> list[str]:
    if allow_test_modification:
        return []

    violations: list[str] = []
    current_file = ""
    removed_asserts = 0
    added_asserts = 0

    def flush_file() -> None:
        nonlocal removed_asserts, added_asserts
        if current_file and _is_test_path(current_file) and removed_asserts > added_asserts:
            violations.append(
                f"Net assertion removal in '{current_file}' (-{removed_asserts} / +{added_asserts})."
            )
        removed_asserts = 0
        added_asserts = 0

    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            flush_file()
            parts = line.split()
            current_file = parts[2][2:] if len(parts) >= 3 and parts[2].startswith("a/") else ""
        elif line.startswith("deleted file mode") and _is_test_path(current_file):
            violations.append(f"Test file deleted: '{current_file}'.")
        elif current_file and _is_test_path(current_file):
            for pat in SKIP_PATTERNS:
                if pat.search(line):
                    violations.append(f"Skip marker added in '{current_file}': {line.strip()}")
            if line.startswith("-") and not line.startswith("---") and re.search(r"\bassert\b", line):
                removed_asserts += 1
            elif line.startswith("+") and not line.startswith("+++") and re.search(r"\bassert\b", line):
                added_asserts += 1

    flush_file()
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description="Check git diff for test tampering.")
    parser.add_argument("--plan", type=Path, help="Path to plan.json")
    parser.add_argument("--diff-file", type=Path, help="Optional unified diff file instead of git diff")
    parser.add_argument("--base", default="HEAD", help="Git base ref (default: HEAD)")
    args = parser.parse_args()

    allow_mod = False
    if args.plan and args.plan.exists():
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        allow_mod = bool(plan.get("allow_test_modification", False))

    if args.diff_file:
        diff_text = args.diff_file.read_text(encoding="utf-8")
    else:
        proc = subprocess.run(["git", "diff", args.base], text=True, capture_output=True, check=False)
        diff_text = proc.stdout

    violations = check_diff(diff_text, allow_test_modification=allow_mod)
    print(json.dumps({"check": "test-tamper", "passed": len(violations) == 0, "violations": violations}))
    return 0 if not violations else 1


if __name__ == "__main__":
    raise SystemExit(main())
