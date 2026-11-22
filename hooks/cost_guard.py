#!/usr/bin/env python3
"""Before-tool hook (Tier 2): enforces BigQuery dry-run byte limit and per-run cost cap."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, emit_ask, emit_block, read_hook_input

DEFAULT_MAX_BYTES = 10 * 1024 * 1024 * 1024  # 10 GiB
DEFAULT_MAX_RUN_USD = 5.0


def check(payload: dict) -> tuple[str, str]:
    max_bytes = int(payload.get("max_query_bytes") or DEFAULT_MAX_BYTES)
    max_usd = float(payload.get("max_run_cost_usd") or DEFAULT_MAX_RUN_USD)
    est_bytes = int(payload.get("estimated_bytes") or 0)
    run_usd = float(payload.get("run_cost_usd") or 0.0)

    if run_usd > max_usd:
        return "block", f"Run cost (${run_usd:.2f}) exceeds per-run cap (${max_usd:.2f})."
    if est_bytes > max_bytes:
        return "ask", f"Query dry-run estimate ({est_bytes} bytes) exceeds limit ({max_bytes} bytes)."
    return "allow", ""


def main() -> int:
    payload = read_hook_input()
    decision, reason = check(payload)
    if decision == "block":
        return emit_block(reason, hook="cost-guard")
    if decision == "ask":
        return emit_ask(reason, hook="cost-guard")
    return emit_allow()


if __name__ == "__main__":
    raise SystemExit(main())
