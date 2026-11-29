#!/usr/bin/env python3
"""Deterministic fail-closed checker: catches unpinned, blocked, typosquatted, or unallowlisted dependencies."""

from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
from pathlib import Path

POPULAR_PACKAGES = {
    "requests", "pandas", "numpy", "pytest", "pydantic", "fastapi", "flask", "django",
    "sqlalchemy", "scipy", "scikit-learn", "pyyaml", "jsonschema", "openpyxl", "dbt-core",
    "google-cloud-bigquery", "google-cloud-storage", "apache-airflow",
}

DEP_FILES = {"requirements.txt", "pyproject.toml", "package.json"}


def _is_dep_file(path_str: str) -> bool:
    name = Path(path_str).name.lower()
    if name in DEP_FILES:
        return True
    return (name.startswith("requirements") or name.startswith("constraints")) and name.endswith(".txt")
PINNED_PY = re.compile(r"^([A-Za-z0-9_.-]+)==([A-Za-z0-9_.*+-]+)$")
UNPINNED_PY = re.compile(r"^([A-Za-z0-9_.-]+)(?:[~><!]=.*)?$")


def _load_allowlists(repo: Path) -> tuple[set[str], set[str], bool]:
    path = repo / ".cg" / "overlay" / "allowlists.yaml"
    allowed: set[str] = set()
    blocked: set[str] = set()
    allow_ranges = False
    if not path.exists():
        return allowed, blocked, allow_ranges
    current = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if line.startswith("allowed_packages:"):
            current = "allowed"
        elif line.startswith("blocked_packages:"):
            current = "blocked"
        elif line.startswith("allow_semver_ranges:"):
            allow_ranges = "true" in line.lower()
            current = None
        elif re.match(r"^\s*-\s+", line) and current in ("allowed", "blocked"):
            val = re.sub(r"^\s*-\s+", "", line).strip().strip('"').strip("'").lower()
            (allowed if current == "allowed" else blocked).add(val)
        elif not line.startswith(" "):
            current = None
    return allowed, blocked, allow_ranges


def _is_typosquat(pkg: str) -> str | None:
    low = pkg.lower()
    if low in POPULAR_PACKAGES:
        return None
    for pop in POPULAR_PACKAGES:
        ratio = difflib.SequenceMatcher(None, low, pop).ratio()
        if ratio >= 0.80 and abs(len(low) - len(pop)) <= 2:
            return pop
    return None


def check_diff_text(diff_text: str, allowed: set[str], blocked: set[str], allow_ranges: bool = False) -> tuple[list[str], list[str]]:
    added: list[str] = []
    violations: list[str] = []
    current_file = ""

    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            parts = line.split()
            current_file = parts[3][2:] if len(parts) >= 4 and parts[3].startswith("b/") else ""
        elif current_file and _is_dep_file(current_file) and line.startswith("+") and not line.startswith("+++"):
            entry = line[1:].strip().split("#", 1)[0].strip()
            if not entry or entry.startswith(("-", "[", "{", "}")):
                continue
            added.append(entry)
            m_pin = PINNED_PY.match(entry)
            if m_pin:
                pkg = m_pin.group(1).lower()
            else:
                m_unpin = UNPINNED_PY.match(entry)
                pkg = m_unpin.group(1).lower() if m_unpin else entry.lower()
                if not allow_ranges:
                    violations.append(f"unpinned: '{entry}' in {current_file} must use exact pin (==)")

            if pkg in blocked:
                violations.append(f"blocked: '{pkg}' is in blocked_packages")
            typo = _is_typosquat(pkg)
            if typo:
                violations.append(f"typosquat: '{pkg}' closely resembles popular package '{typo}'")
            if allowed and pkg not in allowed:
                violations.append(f"unverified: '{pkg}' is not in allowed_packages")
            elif not allowed and pkg not in POPULAR_PACKAGES and not typo:
                violations.append(f"unverified: '{pkg}' is not in popular or allowed packages")

    return added, violations


def main() -> int:
    parser = argparse.ArgumentParser(description="Fail-closed dependency & slopsquatting checker.")
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--base-branch", default="main")
    parser.add_argument("--diff-file", type=Path, default=None)
    args = parser.parse_args()

    allowed, blocked, allow_ranges = _load_allowlists(args.repo)

    if args.diff_file:
        if not args.diff_file.exists():
            print(json.dumps({"check": "dep-check", "passed": False, "added": [], "violations": [f"Fail-closed: missing diff file '{args.diff_file}'."]}))
            return 1
        diff_text = args.diff_file.read_text(encoding="utf-8")
    else:
        remote_ref = f"origin/{args.base_branch}"
        mb = subprocess.run(["git", "-C", str(args.repo), "merge-base", remote_ref, "HEAD"], text=True, capture_output=True, check=False)
        if mb.returncode != 0 or not mb.stdout.strip():
            print(json.dumps({"check": "dep-check", "passed": False, "added": [], "violations": [f"Fail-closed: merge-base({remote_ref}, HEAD) failed."]}))
            return 1
        diff = subprocess.run(["git", "-C", str(args.repo), "diff", f"{mb.stdout.strip()}...HEAD"], text=True, capture_output=True, check=False)
        if diff.returncode != 0:
            print(json.dumps({"check": "dep-check", "passed": False, "added": [], "violations": ["Fail-closed: git diff failed."]}))
            return 1
        diff_text = diff.stdout

    added, violations = check_diff_text(diff_text, allowed, blocked, allow_ranges)
    print(json.dumps({"check": "dep-check", "passed": len(violations) == 0, "added": added, "violations": violations}))
    return 0 if not violations else 1


if __name__ == "__main__":
    raise SystemExit(main())
