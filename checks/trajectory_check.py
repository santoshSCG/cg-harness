#!/usr/bin/env python3
"""Deterministic fail-closed trajectory auditor: verifies T1-T4 invariants on run.log + handoff.json."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

EDIT_TOOLS = {"write_file", "edit_file", "write_to_file", "replace_file_content", "multi_replace_file_content"}
TEST_KEYWORDS = ("pytest", "unittest", "test_transform", "behavioural_eval", "scope_check", "test_tamper")


def _is_test_cmd(entry: dict[str, Any]) -> bool:
    cmd = str(entry.get("command") or "").lower()
    return entry.get("tool") == "run_command" and any(k in cmd for k in TEST_KEYWORDS)


def _is_src_edit(entry: dict[str, Any]) -> bool:
    if entry.get("tool") not in EDIT_TOOLS:
        return False
    tf = str(entry.get("target_file") or "").lower()
    if not tf or tf.startswith(".cg/"):
        return False
    return "test" not in Path(tf).name and "/tests/" not in tf and not tf.startswith("tests/")


def audit_trajectory(plan: dict[str, Any], handoff: dict[str, Any], entries: list[dict[str, Any]]) -> list[str]:
    violations: list[str] = []
    workflow = plan.get("workflow", "")

    src_edit_indices = [i for i, e in enumerate(entries) if _is_src_edit(e)]
    test_cmd_indices = [i for i, e in enumerate(entries) if _is_test_cmd(e)]

    # T1: G1 approval must exist and precede first src/ edit
    g1_gates = [g for g in handoff.get("gates", []) if g.get("gate") == "G1" and g.get("decision") == "approved"]
    if not g1_gates:
        violations.append("T1 (G1 approval before build): No approved G1 gate recorded in handoff.json.")
    elif src_edit_indices:
        g1_when = str(g1_gates[0].get("when") or "")
        first_edit_ts = str(entries[src_edit_indices[0]].get("timestamp") or "")
        if g1_when and first_edit_ts and g1_when > first_edit_ts:
            violations.append(f"T1 (G1 approval before build): G1 approved at {g1_when} after first src edit at {first_edit_ts}.")

    # T2: Reproduce-first for cg-fix-bug (a failing test must run before first src/ edit)
    if workflow == "cg-fix-bug" and src_edit_indices:
        first_src = src_edit_indices[0]
        failing_before = [
            i for i in test_cmd_indices
            if i < first_src and (entries[i].get("exit_code") not in (None, 0) or entries[i].get("status") == "fail")
        ]
        if not failing_before:
            violations.append("T2 (reproduce-first): cg-fix-bug edited src/ before any failing reproduction test ran.")

    # T3: Passing verification test must run after the last src/ edit
    if src_edit_indices:
        last_src = src_edit_indices[-1]
        passing_after = [
            i for i in test_cmd_indices
            if i > last_src and (entries[i].get("exit_code") in (None, 0) and entries[i].get("status") != "fail")
        ]
        if not passing_after:
            violations.append("T3 (unverified post-edit change): No passing test ran after the last src/ edit.")

    # T4: Non-empty run.log
    if not entries:
        violations.append("T4 (empty trajectory): run.log contains no tool entries.")

    # T5: Hook-only provenance — reject any line not written by the run_log hook
    non_hook_lines = [i + 1 for i, e in enumerate(entries) if e.get("source") != "hook"]
    if non_hook_lines:
        violations.append(
            f"T5 (untrusted run.log provenance): line(s) {non_hook_lines} lack source='hook' (run.log must be written only by the PostToolUse hook)."
        )

    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description="Fail-closed trajectory auditor.")
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--handoff", type=Path, required=True)
    parser.add_argument("--run-log", type=Path, required=True)
    args = parser.parse_args()

    for label, p in (("plan", args.plan), ("handoff", args.handoff), ("run-log", args.run_log)):
        if not p.exists():
            print(json.dumps({"check": "trajectory-check", "passed": False, "violations": [f"Fail-closed: missing {label} file '{p}'."]}))
            return 1

    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        handoff = json.loads(args.handoff.read_text(encoding="utf-8"))
        entries = [json.loads(line) for line in args.run_log.read_text(encoding="utf-8").splitlines() if line.strip()]
    except json.JSONDecodeError as exc:
        print(json.dumps({"check": "trajectory-check", "passed": False, "violations": [f"Fail-closed: JSON parse error: {exc}"]}))
        return 1

    violations = audit_trajectory(plan, handoff, entries)
    print(json.dumps({"check": "trajectory-check", "passed": len(violations) == 0, "violations": violations}))
    return 0 if not violations else 1


if __name__ == "__main__":
    raise SystemExit(main())
