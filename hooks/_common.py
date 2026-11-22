"""Shared helpers for cg-harness Tier 1 hooks (stdlib-only for zero-dep reliability)."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any


def read_hook_input() -> dict[str, Any]:
    """Read JSON hook event payload from stdin, returning {} on empty input."""
    raw = sys.stdin.read().strip()
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"raw": raw}


def get_workspace_root(payload: dict[str, Any] | None = None) -> Path:
    """Resolve workspace root from payload, CG_WORKSPACE env var, or cwd."""
    if payload and payload.get("workspace_root"):
        return Path(payload["workspace_root"]).resolve()
    env_ws = os.environ.get("CG_WORKSPACE")
    if env_ws:
        return Path(env_ws).resolve()
    return Path.cwd().resolve()


def _parse_simple_yaml(text: str) -> dict[str, Any]:
    """Minimal YAML parser for flat maps and string lists (fallback when PyYAML is absent)."""
    try:
        import yaml  # type: ignore

        loaded = yaml.safe_load(text)
        return loaded if isinstance(loaded, dict) else {}
    except Exception:
        pass

    result: dict[str, Any] = {}
    current_key: str | None = None
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if re.match(r"^\s*-\s+", line) and current_key is not None:
            val = re.sub(r"^\s*-\s+", "", line).strip().strip('"').strip("'")
            if not isinstance(result.get(current_key), list):
                result[current_key] = []
            result[current_key].append(val)
        elif ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            k = k.strip()
            v = v.strip()
            current_key = k
            if v == "[]":
                result[k] = []
            elif v == "{}":
                result[k] = {}
            elif v:
                result[k] = v.strip('"').strip("'")
            else:
                result[k] = []
    return result


def load_allowlists(ws: Path) -> dict[str, Any]:
    path = ws / ".cg" / "overlay" / "allowlists.yaml"
    if not path.exists():
        return {}
    return _parse_simple_yaml(path.read_text(encoding="utf-8"))


def get_active_run_dir(ws: Path, payload: dict[str, Any] | None = None) -> Path | None:
    ticket_key = None
    if payload and payload.get("ticket_key"):
        ticket_key = str(payload["ticket_key"])
    elif os.environ.get("CG_TICKET_KEY"):
        ticket_key = os.environ["CG_TICKET_KEY"]

    runs_dir = ws / ".cg" / "runs"
    if ticket_key:
        candidate = runs_dir / ticket_key
        return candidate if candidate.exists() else None

    active_file = runs_dir / ".active"
    if active_file.exists():
        key = active_file.read_text(encoding="utf-8").strip()
        if key and (runs_dir / key).exists():
            return runs_dir / key
    return None


def emit_allow(message: str = "", extra: dict[str, Any] | None = None) -> int:
    out: dict[str, Any] = {"decision": "allow"}
    if message:
        out["message"] = message
    if extra:
        out.update(extra)
    print(json.dumps(out))
    return 0


def emit_block(reason: str, hook: str) -> int:
    print(json.dumps({"decision": "block", "hook": hook, "reason": reason}))
    return 2


def emit_ask(reason: str, hook: str) -> int:
    print(json.dumps({"decision": "ask", "hook": hook, "reason": reason}))
    return 2
