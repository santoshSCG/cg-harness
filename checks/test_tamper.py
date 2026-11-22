#!/usr/bin/env python3
"""Deterministic checker (fail-closed): detects test tampering (deleted/renamed tests, skip markers, removed assertions)."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

SKIP_PATTERNS = [
    re.compile(r"^\+.*@pytest\.mark\.skip"),
    re.compile(r"^\+.*@unittest\.skip"),
    re.compile(r"^\+.*\bpytest\.skip\s*\("),
    re.compile(r"^\+.*\b(xit|xdescribe|test\.skip)\s*\("),
]

ASSERTION_PATTERN = re.compile(r"\bassert\b|\bself\.assert[A-Z]\w*\s*\(|\bpytest\.raises\s*\(|\bASSERT\s+\(")


def _read_base_branch_from_overlay(workspace: Path) -> str:
    platform_yaml = workspace / ".cg" / "overlay" / "platform.yaml"
    if platform_yaml.exists():
        m = re.search(r"^\s*base_branch:\s*[\"']?([^\s\"'#]+)[\"']?", platform_yaml.read_text(encoding="utf-8"), re.MULTILINE)
        if m:
            return m.group(1)
    return "main"


def _is_test_path(path: str) -> bool:
    p = path.lower()
    return "test" in Path(p).name or "/tests/" in p or p.startswith("tests/") or "/assertions/" in p


def check_diff(diff_text: str, allow_test_modification: bool = False) -> list[str]:
    if allow_test_modification:
        return []

    violations: list[str] = []
    current_file = ""
    rename_from = ""
    removed_asserts = 0
    added_asserts = 0

    def flush_file() -> None:
        nonlocal removed_asserts, added_asserts, rename_from
        if current_file and _is_test_path(current_file) and removed_asserts > added_asserts:
            violations.append(
                f"Net assertion removal in '{current_file}' (-{removed_asserts} / +{added_asserts})."
            )
        removed_asserts = 0
        added_asserts = 0
        rename_from = ""

    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            flush_file()
            parts = line.split()
            current_file = parts[2][2:] if len(parts) >= 3 and parts[2].startswith("a/") else ""
        elif line.startswith("deleted file mode") and _is_test_path(current_file):
            violations.append(f"Test file deleted: '{current_file}'.")
        elif line.startswith("rename from "):
            rename_from = line[len("rename from ") :].strip()
        elif line.startswith("rename to "):
            rename_to = line[len("rename to ") :].strip()
            if rename_from and _is_test_path(rename_from) and not _is_test_path(rename_to):
                violations.append(f"Test file moved out of test path: '{rename_from}' -> '{rename_to}'.")
        elif current_file and _is_test_path(current_file):
            for pat in SKIP_PATTERNS:
                if pat.search(line):
                    violations.append(f"Skip marker added in '{current_file}': {line.strip()}")
            if line.startswith("-") and not line.startswith("---"):
                removed_asserts += len(ASSERTION_PATTERN.findall(line[1:]))
            elif line.startswith("+") and not line.startswith("+++"):
                added_asserts += len(ASSERTION_PATTERN.findall(line[1:]))

    flush_file()
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description="Fail-closed test-tamper checker.")
    parser.add_argument("--plan", type=Path, required=True, help="Path to plan.json")
    parser.add_argument("--diff-file", type=Path, help="Optional unified diff file (for unit tests)")
    parser.add_argument("--base-branch", default=None, help="Base branch name (defaults to overlay git.base_branch or 'main')")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Git repository directory")
    args = parser.parse_args()

    if not args.plan.exists():
        print(json.dumps({"check": "test-tamper", "passed": False, "violations": [f"Fail-closed: missing plan file '{args.plan}'."]}))
        return 1

    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(json.dumps({"check": "test-tamper", "passed": False, "violations": [f"Fail-closed: invalid plan.json: {exc}"]}))
        return 1

    allow_mod = bool(plan.get("allow_test_modification", False))

    if args.diff_file:
        if not args.diff_file.exists():
            print(json.dumps({"check": "test-tamper", "passed": False, "violations": [f"Fail-closed: missing diff file '{args.diff_file}'."]}))
            return 1
        diff_text = args.diff_file.read_text(encoding="utf-8")
    else:
        base_branch = args.base_branch or _read_base_branch_from_overlay(args.repo)
        remote_ref = f"origin/{base_branch}"
        mb = subprocess.run(
            ["git", "-C", str(args.repo), "merge-base", remote_ref, "HEAD"],
            text=True,
            capture_output=True,
            check=False,
        )
        if mb.returncode != 0 or not mb.stdout.strip():
            print(json.dumps({"check": "test-tamper", "passed": False, "violations": [f"Fail-closed: merge-base({remote_ref}, HEAD) failed: {mb.stderr.strip()}"]}))
            return 1
        diff = subprocess.run(
            ["git", "-C", str(args.repo), "diff", "-M", f"{mb.stdout.strip()}...HEAD"],
            text=True,
            capture_output=True,
            check=False,
        )
        if diff.returncode != 0:
            print(json.dumps({"check": "test-tamper", "passed": False, "violations": [f"Fail-closed: git diff failed: {diff.stderr.strip()}"]}))
            return 1
        diff_text = diff.stdout

    violations = check_diff(diff_text, allow_test_modification=allow_mod)
    print(json.dumps({"check": "test-tamper", "passed": len(violations) == 0, "violations": violations}))
    return 0 if not violations else 1


if __name__ == "__main__":
    raise SystemExit(main())
