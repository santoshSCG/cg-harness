#!/usr/bin/env python3
"""Deterministic checker: scans files or diffs for leaked tokens, OAuth tokens, SA keys, or credentials."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

PATTERNS = [
    (re.compile(r"ghp_[A-Za-z0-9]{36}"), "GitHub classic PAT"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{20,}"), "GitHub fine-grained PAT"),
    (re.compile(r"AIza[0-9A-Za-z\-_]{35}"), "Google API key"),
    (re.compile(r"ya29\.[0-9A-Za-z\-_]{20,}"), "Google OAuth access token"),
    (re.compile(r'"type"\s*:\s*"service_account"'), "GCP service account key JSON"),
    (re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"), "Private key block"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key"),
]


def scan_text(text: str, source: str = "<input>") -> list[str]:
    findings: list[str] = []
    for idx, line in enumerate(text.splitlines(), start=1):
        for pat, label in PATTERNS:
            if pat.search(line):
                findings.append(f"{source}:{idx}: potential {label}")
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan files for leaked secrets.")
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()

    findings: list[str] = []
    for p in args.paths:
        if p.is_file():
            findings.extend(scan_text(p.read_text(encoding="utf-8", errors="ignore"), str(p)))

    print(json.dumps({"check": "secret-scan", "passed": len(findings) == 0, "findings": findings}))
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
