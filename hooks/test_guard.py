#!/usr/bin/env python3
"""Before-tool hook: blocks test weakening (skip markers, assertion removal, test deletion)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, emit_block, get_active_run_dir, get_workspace_root, read_hook_input

SKIP_PATTERNS = [
    re.compile(r"@pytest\.mark\.skip"),
    re.compile(r"@unittest\.skip"),
    re.compile(r"\bpytest\.skip\s*\("),
    re.compile(r"\bxit\s*\(|\bxdescribe\s*\(|\btest\.skip\s*\("),
]

ASSERTION_PATTERN = re.compile(
    r"\bassert\b|\bself\.assert[A-Z]\w*\s*\(|\bpytest\.raises\s*\(|\bASSERT\s+\(",
    re.MULTILINE,
)


def _is_test_file(path_str: str) -> bool:
    p = path_str.lower()
    return "test" in Path(p).name or "/tests/" in p or p.startswith("tests/") or "/assertions/" in p


def _count_assertions(text: str) -> int:
    return len(ASSERTION_PATTERN.findall(text))


def _plan_allows_test_mod(ws: Path, payload: dict) -> bool:
    run_dir = get_active_run_dir(ws, payload)
    if not run_dir or not (run_dir / "plan.json").exists():
        return False
    plan = json.loads((run_dir / "plan.json").read_text(encoding="utf-8"))
    return bool(plan.get("allow_test_modification", False))


def check(payload: dict) -> tuple[bool, str]:
    ws = get_workspace_root(payload)
    if _plan_allows_test_mod(ws, payload):
        return True, ""

    target = str(payload.get("target_file") or payload.get("path") or "")
    old_text = str(payload.get("old_content") or "")
    new_text = str(payload.get("new_content") or payload.get("content") or "")
    action = str(payload.get("action") or "")

    if target and _is_test_file(target):
        if action == "delete":
            return False, f"Deleting test file '{target}' is blocked unless plan.json allows test modification."

        # On full-file rewrite without old_content, read existing file from disk so assertions cannot be silently dropped
        if not old_text:
            disk_path = Path(target) if Path(target).is_absolute() else (ws / target)
            if disk_path.exists() and disk_path.is_file():
                old_text = disk_path.read_text(encoding="utf-8", errors="ignore")

        for pat in SKIP_PATTERNS:
            if pat.search(new_text) and not pat.search(old_text):
                return False, f"Adding test skip marker in '{target}' is blocked."

        if old_text:
            old_asserts = _count_assertions(old_text)
            new_asserts = _count_assertions(new_text)
            if new_asserts < old_asserts:
                return False, f"Removing assertions in '{target}' ({old_asserts} -> {new_asserts}) is blocked."

    return True, ""


def main() -> int:
    payload = read_hook_input()
    ok, reason = check(payload)
    if not ok:
        return emit_block(reason, hook="test-guard")
    return emit_allow()


if __name__ == "__main__":
    raise SystemExit(main())
