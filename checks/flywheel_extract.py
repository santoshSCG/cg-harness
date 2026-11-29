#!/usr/bin/env python3
"""Strictly read-only post-run Quality Flywheel proposal extractor (never mutates overlay or tests)."""

from __future__ import annotations

import argparse
import datetime as dt
import json
from collections import Counter
from pathlib import Path
from typing import Any


def extract_proposals(run_dir: Path, runs_root: Path, overlay_dir: Path, recurrence_threshold: int = 2) -> dict[str, Any]:
    run_record_path = run_dir / "run-record.json"
    if not run_record_path.exists():
        raise FileNotFoundError(f"Fail-closed: missing {run_record_path}")
    run_record = json.loads(run_record_path.read_text(encoding="utf-8"))
    ticket_key = run_record.get("ticket_key", run_dir.name)

    proposals: list[dict[str, Any]] = []
    seq = 1

    def add_prop(ptype: str, target: str, section: str, evidence: list[str], addition: str) -> None:
        nonlocal seq
        proposals.append(
            {
                "id": f"FP-{seq:03d}",
                "proposal_type": ptype,
                "target_file": target,
                "target_section": section,
                "evidence": evidence,
                "proposed_addition": addition,
                "status": "pending",
            }
        )
        seq += 1

    # 1. Standards proposals from blocking findings or recurring warnings across sibling runs
    review_path = run_dir / "review.json"
    if review_path.exists():
        review = json.loads(review_path.read_text(encoding="utf-8"))
        for f in review.get("findings", []):
            if f.get("severity") == "blocking":
                add_prop(
                    "standards_rule",
                    ".cg/overlay/standards.md",
                    "## Data Safety & Testing",
                    [f"{ticket_key}/review.json: blocking finding on {f.get('file', 'unknown')}"],
                    f"- {f.get('message', '').strip()}",
                )

    # Check recurring warnings across runs_root
    warn_counter: Counter[str] = Counter()
    warn_runs: dict[str, list[str]] = {}
    if runs_root.exists():
        for sibling in sorted(runs_root.iterdir()):
            rp = sibling / "review.json"
            if sibling.is_dir() and rp.exists():
                try:
                    srev = json.loads(rp.read_text(encoding="utf-8"))
                    for f in srev.get("findings", []):
                        if f.get("severity") == "warning":
                            sig = f.get("message", "").strip()
                            if sig:
                                warn_counter[sig] += 1
                                warn_runs.setdefault(sig, []).append(sibling.name)
                except json.JSONDecodeError:
                    continue

    for sig, count in warn_counter.items():
        if count >= recurrence_threshold:
            add_prop(
                "standards_rule",
                ".cg/overlay/standards.md",
                "## Data Safety & Testing",
                [f"Recurring warning in {count} runs: {', '.join(warn_runs[sig])}"],
                f"- {sig}",
            )

    # 2. Golden assertion proposal for wrong-answer / transformation-bug
    if run_record.get("ticket_type") in ("wrong-answer", "transformation-bug"):
        golden_file = overlay_dir / "golden" / "questions.yaml"
        existing = golden_file.read_text(encoding="utf-8") if golden_file.exists() else ""
        if ticket_key not in existing:
            yaml_snippet = (
                f"- id: GQ-{ticket_key}\n"
                f'  question: "Regression check for {ticket_key}"\n'
                f"  expected_facts:\n"
                f'    - "Regression assertion for {ticket_key} passes"\n'
                f'  gold_table: "gold_orders"\n'
                f'  assertion_sql: "SELECT SUM(net_amount) AS total FROM gold_orders WHERE region = \'EU\'"\n'
                f"  expect:\n"
                f"    column: total\n"
                f"    equals: 90.0"
            )
            add_prop(
                "golden_question",
                ".cg/overlay/golden/questions.yaml",
                "questions",
                [f"{ticket_key}/run-record.json: ticket_type={run_record.get('ticket_type')}"],
                yaml_snippet,
            )

    return {
        "ticket_key": ticket_key,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "proposals": proposals,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Strictly read-only Quality Flywheel proposal extractor.")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--runs-root", type=Path, required=True)
    parser.add_argument("--overlay-dir", type=Path, required=True)
    parser.add_argument("--recurrence-threshold", type=int, default=2)
    parser.add_argument("--out-json", type=Path, default=None)
    parser.add_argument("--out-md", type=Path, default=None)
    args = parser.parse_args()

    try:
        result = extract_proposals(args.run_dir, args.runs_root, args.overlay_dir, args.recurrence_threshold)
    except Exception as exc:
        print(json.dumps({"check": "flywheel-extract", "passed": False, "error": str(exc)}))
        return 1

    out_json = args.out_json or (args.run_dir / "flywheel-proposals.json")
    out_md = args.out_md or (args.run_dir / "flywheel-proposals.md")
    out_json.write_text(json.dumps(result, indent=2), encoding="utf-8")

    lines = [f"# Quality Flywheel Proposals — {result['ticket_key']}", ""]
    for p in result["proposals"]:
        lines.extend(
            [
                f"## {p['id']} ({p['proposal_type']} -> `{p['target_file']}`)",
                f"- **Evidence:** {'; '.join(p['evidence'])}",
                f"- **Status:** `{p['status']}`",
                "```",
                p["proposed_addition"],
                "```",
                "",
            ]
        )
    out_md.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
