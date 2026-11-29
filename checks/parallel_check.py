#!/usr/bin/env python3
"""Deterministic fail-closed checker: partitions plan.json sections into parallel-safe swarm waves."""

from __future__ import annotations

import argparse
import json
from collections import deque
from pathlib import Path
from typing import Any


def _norm(p: str) -> str:
    s = Path(p).as_posix().rstrip("/")
    while s.startswith("./"):
        s = s[2:]
    return s


def _paths_overlap(a: str, b: str) -> bool:
    if a == b:
        return True
    if a.endswith("*") or b.endswith("*"):
        pa = a.rstrip("*").rstrip("/")
        pb = b.rstrip("*").rstrip("/")
        return pb.startswith(pa) or pa.startswith(pb)
    return a.startswith(b + "/") or b.startswith(a + "/")


def analyze_section(section: dict[str, Any]) -> dict[str, Any]:
    sid = section.get("id", "<unknown>")
    units = section.get("units", [])
    if not units:
        return {"passed": False, "section_id": sid, "mode": "sequential", "waves": [], "errors": [f"Section '{sid}' has no units."]}

    errors: list[str] = []
    by_id: dict[str, dict[str, Any]] = {}
    for u in units:
        uid = u.get("id", "")
        if not uid:
            errors.append(f"Unit missing id in section '{sid}'.")
            continue
        allowed = [_norm(f) for f in u.get("allowed_files", []) if str(f).strip()]
        if not allowed:
            errors.append(f"Fail-closed: unit '{uid}' has empty allowed_files.")
        for f in allowed:
            if f == ".cg" or f.startswith(".cg/"):
                errors.append(f"Unit '{uid}' declares forbidden .cg/ path '{f}' in allowed_files.")
        by_id[uid] = {**u, "_allowed": allowed}

    # Check dependencies & detect cycles via Kahn's topological layering
    indeg: dict[str, int] = {uid: 0 for uid in by_id}
    adj: dict[str, list[str]] = {uid: [] for uid in by_id}
    for uid, u in by_id.items():
        for dep in u.get("dependencies", []):
            if dep not in by_id:
                errors.append(f"Unit '{uid}' depends on unknown intra-section unit '{dep}'.")
            else:
                adj[dep].append(uid)
                indeg[uid] += 1

    if errors:
        return {"passed": False, "section_id": sid, "mode": "sequential", "waves": [], "errors": errors}

    waves: list[dict[str, Any]] = []
    ready = deque(sorted(uid for uid, d in indeg.items() if d == 0))
    visited = 0
    wave_num = 0
    exec_override = section.get("execution_mode", "auto")

    while ready:
        wave_num += 1
        current = sorted(ready)
        ready.clear()
        visited += len(current)

        # Pairwise allowed_files intersection check
        conflicts: list[dict[str, Any]] = []
        for i in range(len(current)):
            for j in range(i + 1, len(current)):
                u1, u2 = current[i], current[j]
                for f1 in by_id[u1]["_allowed"]:
                    for f2 in by_id[u2]["_allowed"]:
                        if _paths_overlap(f1, f2):
                            conflicts.append({"file": f1 if f1 == f2 else f"{f1} <-> {f2}", "units": [u1, u2]})

        if exec_override == "sequential" or len(current) < 2 or conflicts:
            w_mode = "sequential"
        else:
            w_mode = "swarm"

        waves.append({"wave": wave_num, "mode": w_mode, "unit_ids": current, "conflicts": conflicts})

        next_ready: list[str] = []
        for uid in current:
            for nxt in adj[uid]:
                indeg[nxt] -= 1
                if indeg[nxt] == 0:
                    next_ready.append(nxt)
        ready.extend(sorted(next_ready))

    if visited != len(by_id):
        return {
            "passed": False,
            "section_id": sid,
            "mode": "sequential",
            "waves": [],
            "errors": [f"Dependency cycle detected in section '{sid}'."],
        }

    overall_mode = "swarm" if any(w["mode"] == "swarm" for w in waves) else "sequential"
    return {"passed": True, "section_id": sid, "mode": overall_mode, "waves": waves, "errors": []}


def main() -> int:
    parser = argparse.ArgumentParser(description="Fail-closed parallel wave eligibility checker.")
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--section", default=None)
    parser.add_argument("--require-parallel", action="store_true")
    args = parser.parse_args()

    if not args.plan.exists():
        print(json.dumps({"check": "parallel-check", "passed": False, "errors": [f"Fail-closed: missing plan '{args.plan}'."]}))
        return 1

    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(json.dumps({"check": "parallel-check", "passed": False, "errors": [f"Fail-closed: invalid JSON: {exc}"]}))
        return 1

    sections = plan.get("sections", [])
    if not sections:
        print(json.dumps({"check": "parallel-check", "passed": False, "errors": ["Fail-closed: plan has no sections."]}))
        return 1

    target = None
    if args.section:
        for s in sections:
            if s.get("id") == args.section:
                target = s
                break
        if target is None:
            print(json.dumps({"check": "parallel-check", "passed": False, "errors": [f"Unknown section '{args.section}'."]}))
            return 1
    else:
        target = sections[0]

    res = analyze_section(target)
    res["check"] = "parallel-check"

    if not res["passed"]:
        print(json.dumps(res))
        return 1

    if args.require_parallel and any(len(w["unit_ids"]) >= 2 and w["mode"] != "swarm" for w in res["waves"]):
        res["passed"] = False
        res["errors"].append("--require-parallel set, but at least one multi-unit wave fell back to sequential.")
        print(json.dumps(res))
        return 1

    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
