#!/usr/bin/env python3
"""Deterministic checker (fail-closed): verifies changed files stay within plan.json allowed_files."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path


def _read_base_branch_from_overlay(workspace: Path) -> str:
    platform_yaml = workspace / ".cg" / "overlay" / "platform.yaml"
    if platform_yaml.exists():
        m = re.search(r"^\s*base_branch:\s*[\"']?([^\s\"'#]+)[\"']?", platform_yaml.read_text(encoding="utf-8"), re.MULTILINE)
        if m:
            return m.group(1)
    return "main"


def _git_changed_files_from_merge_base(base_branch: str, repo_dir: Path) -> tuple[bool, list[str], str]:
    remote_ref = f"origin/{base_branch}"
    mb = subprocess.run(
        ["git", "-C", str(repo_dir), "merge-base", remote_ref, "HEAD"],
        text=True,
        capture_output=True,
        check=False,
    )
    if mb.returncode != 0 or not mb.stdout.strip():
        return False, [], f"Failed to resolve merge-base({remote_ref}, HEAD): {mb.stderr.strip()}"

    merge_base = mb.stdout.strip()
    diff = subprocess.run(
        ["git", "-C", str(repo_dir), "diff", "--name-only", f"{merge_base}...HEAD"],
        text=True,
        capture_output=True,
        check=False,
    )
    if diff.returncode != 0:
        return False, [], f"git diff failed: {diff.stderr.strip()}"
    files = [line.strip() for line in diff.stdout.splitlines() if line.strip()]
    return True, files, ""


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
    if not allowed_files:
        return ["Fail-closed: plan.json declares no allowed_files."]
    violations: list[str] = []
    for f in changed_files:
        norm = Path(f).as_posix().lstrip("./")
        if not norm or norm.startswith(".cg/"):
            continue
        if norm not in allowed_files:
            violations.append(f"Out-of-scope file modified: '{norm}'")
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description="Fail-closed scope checker against plan.json.")
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--unit-id", default=None)
    parser.add_argument("--files", nargs="*", help="Explicit list of changed files (for unit tests)")
    parser.add_argument("--base-branch", default=None, help="Base branch name (defaults to overlay git.base_branch or 'main')")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Git repository directory")
    args = parser.parse_args()

    if not args.plan.exists():
        print(json.dumps({"check": "scope-check", "passed": False, "violations": [f"Fail-closed: missing plan file '{args.plan}'."]}))
        return 1

    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(json.dumps({"check": "scope-check", "passed": False, "violations": [f"Fail-closed: invalid plan.json: {exc}"]}))
        return 1

    allowed = collect_allowed_files(plan, args.unit_id)
    if not allowed:
        print(json.dumps({"check": "scope-check", "passed": False, "violations": ["Fail-closed: plan.json has empty allowed_files."]}))
        return 1

    if args.files is not None:
        changed = args.files
    else:
        base_branch = args.base_branch or _read_base_branch_from_overlay(args.repo)
        ok, changed, err = _git_changed_files_from_merge_base(base_branch, args.repo)
        if not ok:
            print(json.dumps({"check": "scope-check", "passed": False, "violations": [f"Fail-closed: {err}"]}))
            return 1

    violations = check_scope(changed, allowed)
    print(json.dumps({"check": "scope-check", "passed": len(violations) == 0, "violations": violations}))
    return 0 if not violations else 1


if __name__ == "__main__":
    raise SystemExit(main())
