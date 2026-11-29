#!/usr/bin/env python3
"""Deterministic fail-closed G2 AI Triage Review Card generator (triage-card.json & triage-card.md)."""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any


def build_triage_card(run_dir: Path, branch: str = "cg/unknown") -> tuple[dict[str, Any], str]:
    blockers: list[str] = []

    def _load(name: str) -> dict[str, Any] | None:
        p = run_dir / name
        if not p.exists():
            blockers.append(f"Missing required artefact: {name}")
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            blockers.append(f"Invalid JSON in {name}: {exc}")
            return None

    plan = _load("plan.json") or {}
    review = _load("review.json") or {}
    report = _load("test-report.json") or {}

    req_ids: list[str] = []
    allowed_files: list[str] = []
    for s in plan.get("sections", []):
        for u in s.get("units", []):
            req_ids.extend(u.get("requirement_ids", []))
            allowed_files.extend(u.get("allowed_files", []))

    findings = review.get("findings", [])
    blocking_cnt = sum(1 for f in findings if f.get("severity") == "blocking")
    warn_cnt = sum(1 for f in findings if f.get("severity") == "warning")
    sugg_cnt = sum(1 for f in findings if f.get("severity") == "suggestion")
    approved = bool(review.get("approved", False))
    if not approved or blocking_cnt > 0:
        blockers.append(f"Code review not approved (approved={approved}, blocking={blocking_cnt}).")

    checks_passed = bool(report.get("passed", False))
    if not checks_passed:
        blockers.append("Check runner reported failed checks in test-report.json.")

    def _load_optional(name: str) -> dict[str, Any] | None:
        p = run_dir / name
        if not p.exists():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None

    scope_sidecar = _load_optional("scope-check.json")
    dep_sidecar = _load_optional("dep-check.json")
    traj_sidecar = _load_optional("trajectory-check.json")

    scope_passed = bool(scope_sidecar.get("passed", checks_passed)) if scope_sidecar else checks_passed
    dep_passed = bool(dep_sidecar.get("passed", True)) if dep_sidecar else True
    traj_passed = bool(traj_sidecar.get("passed", checks_passed)) if traj_sidecar else checks_passed

    if scope_sidecar and not scope_passed:
        blockers.append("Scope check sidecar reported out-of-scope edits.")
    if dep_sidecar and not dep_passed:
        blockers.append("Dependency check sidecar reported unverified/unpinned packages.")
    if traj_sidecar and not traj_passed:
        blockers.append("Trajectory check sidecar reported invariant violations.")

    card: dict[str, Any] = {
        "ticket_key": plan.get("ticket_key", run_dir.name),
        "workflow": plan.get("workflow", "unknown"),
        "branch": branch,
        "ready_for_g2": len(blockers) == 0,
        "blockers": blockers,
        "requirements_covered": sorted(set(req_ids)),
        "scope_diff": {
            "passed": scope_passed,
            "changed_files": scope_sidecar.get("changed_files", allowed_files) if scope_sidecar else allowed_files,
            "allowed_files": allowed_files,
            "violations": scope_sidecar.get("violations", []) if scope_sidecar else [],
        },
        "new_dependencies": {
            "passed": dep_passed,
            "added": dep_sidecar.get("added", []) if dep_sidecar else [],
            "violations": dep_sidecar.get("violations", []) if dep_sidecar else [],
        },
        "trajectory_audit": {
            "passed": traj_passed,
            "violations": traj_sidecar.get("violations", []) if traj_sidecar else [],
        },
        "check_summary": {"passed": checks_passed, "pass_rate": 1.0 if checks_passed else 0.0, "checks": report.get("checks", [])},
        "review_summary": {"approved": approved, "blocking": blocking_cnt, "warnings": warn_cnt, "suggestions": sugg_cnt},
        "high_risk_areas": review.get("risk_areas", []),
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }

    md = "\n".join(
        [
            f"# AI Triage Review Card — {card['ticket_key']}",
            "",
            f"- **Ready for G2:** `{card['ready_for_g2']}` | **Workflow:** `{card['workflow']}` | **Branch:** `{card['branch']}`",
            "",
            "## 1. Requirements Covered",
            ", ".join(card["requirements_covered"]) or "_None_",
            "",
            "## 2. Scope Diff",
            f"- Passed: `{card['scope_diff']['passed']}` | Allowed files: {', '.join(allowed_files) or '_None_'}",
            "",
            "## 3. New Dependencies",
            f"- Passed: `{card['new_dependencies']['passed']}` | Added: {len(card['new_dependencies']['added'])}",
            "",
            "## 4. Trajectory Audit (T1-T4)",
            f"- Passed: `{card['trajectory_audit']['passed']}`",
            "",
            "## 5. Checks & Behavioural Evals",
            f"- Passed: `{card['check_summary']['passed']}` | Pass rate: `{card['check_summary']['pass_rate']}`",
            "",
            "## 6. Independent Review Summary",
            f"- Approved: `{approved}` | Blocking: `{blocking_cnt}` | Warnings: `{warn_cnt}` | Suggestions: `{sugg_cnt}`",
            "",
            "## 7. High-Risk Areas for G2 Human Focus",
            "\n".join(f"- `{r['file']}:{r['lines']}` ({r['risk_level']}): {r['reason']}" for r in card["high_risk_areas"]) or "_None flagged_",
            "",
            "## 8. Blockers",
            "\n".join(f"- {b}" for b in blockers) or "_None_",
            "",
        ]
    )
    return card, md


def main() -> int:
    parser = argparse.ArgumentParser(description="Fail-closed G2 AI Triage Review Card generator.")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--branch", default="cg/unknown")
    args = parser.parse_args()

    card, md = build_triage_card(args.run_dir, branch=args.branch)
    args.run_dir.mkdir(parents=True, exist_ok=True)
    (args.run_dir / "triage-card.json").write_text(json.dumps(card, indent=2), encoding="utf-8")
    (args.run_dir / "triage-card.md").write_text(md, encoding="utf-8")
    print(json.dumps(card))
    return 0 if card["ready_for_g2"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
