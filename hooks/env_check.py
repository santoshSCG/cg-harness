#!/usr/bin/env python3
"""Session-start hook: verifies workspace overlay, DO_NOT_TRACK=1, and run folder setup."""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, emit_block, get_workspace_root, read_hook_input


def check(payload: dict) -> tuple[bool, list[str]]:
    ws = get_workspace_root(payload)
    errors: list[str] = []

    overlay_dir = ws / ".cg" / "overlay"
    if not overlay_dir.exists():
        errors.append("Missing .cg/overlay/ directory. Run /cg-init first.")

    if os.environ.get("DO_NOT_TRACK") != "1":
        errors.append("DO_NOT_TRACK=1 is not set in environment.")

    runs_dir = ws / ".cg" / "runs"
    if not runs_dir.exists():
        errors.append("Missing .cg/runs/ directory. Run /cg-init first.")

    review_policy = payload.get("review_policy") or os.environ.get("CG_REVIEW_POLICY", "Request Review")
    if review_policy != "Request Review":
        errors.append(f"Review policy must be 'Request Review', got '{review_policy}'.")

    return (len(errors) == 0, errors)


def main() -> int:
    payload = read_hook_input()
    ok, errors = check(payload)
    if not ok:
        return emit_block("; ".join(errors), hook="env-check")
    return emit_allow("env-check passed")


if __name__ == "__main__":
    raise SystemExit(main())
