"""Shared helpers for cg-harness hooks (stdlib-only; supports Antigravity protojson contract)."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

_IS_ANTIGRAVITY = False
_AGY_EVENT = ""


def normalize_hook_payload(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize Antigravity toolCall/args, nested tool_input, and flat test payloads into one shape."""
    global _IS_ANTIGRAVITY, _AGY_EVENT
    data = dict(raw)

    if "conversationId" in data or "toolCall" in data or "workspacePaths" in data:
        _IS_ANTIGRAVITY = True
        if data.get("hookEventName"):
            _AGY_EVENT = str(data["hookEventName"])
        elif "toolCall" in data:
            _AGY_EVENT = "PreToolUse"
        elif "terminationReason" in data:
            _AGY_EVENT = "Stop"
        else:
            _AGY_EVENT = "SessionStart"

    tool_call = data.get("toolCall")
    if isinstance(tool_call, dict):
        if not data.get("tool_name") and tool_call.get("name"):
            data["tool_name"] = tool_call["name"]
        args = tool_call.get("args")
        if isinstance(args, dict) and not data.get("tool_input"):
            data["tool_input"] = args

    ws_paths = data.get("workspacePaths")
    if isinstance(ws_paths, list) and ws_paths and not data.get("workspace_root"):
        data["workspace_root"] = ws_paths[0]

    tool_input = data.get("tool_input")
    if isinstance(tool_input, dict):
        for key in ("command", "CommandLine"):
            if not data.get("command") and tool_input.get(key):
                data["command"] = tool_input[key]
                break
        for key in ("sql", "query", "Query"):
            if not data.get("sql") and tool_input.get(key):
                data["sql"] = tool_input[key]
                break
        for key in ("target_file", "file_path", "path", "Path", "TargetFile"):
            if not data.get("target_file") and tool_input.get(key):
                data["target_file"] = tool_input[key]
                break
        for key in ("new_content", "content", "Content", "CodeContent", "Replacement", "ReplacementContent"):
            if not data.get("new_content") and tool_input.get(key):
                data["new_content"] = tool_input[key]
                break
        for key in ("old_content", "Target", "TargetContent"):
            if not data.get("old_content") and tool_input.get(key):
                data["old_content"] = tool_input[key]
                break

    if not data.get("target_file") and data.get("file_path"):
        data["target_file"] = data["file_path"]
    if not data.get("target_file") and data.get("path"):
        data["target_file"] = data["path"]
    return data


def read_hook_input() -> dict[str, Any]:
    """Read JSON hook event payload from stdin and normalize into one internal shape."""
    raw = sys.stdin.read().strip()
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return normalize_hook_payload(parsed) if isinstance(parsed, dict) else {"raw": parsed}
    except json.JSONDecodeError:
        return {"raw": raw}


def get_workspace_root(payload: dict[str, Any] | None = None) -> Path:
    """Resolve workspace root from payload (workspace_root/workspacePaths/cwd), CG_WORKSPACE, or os.getcwd()."""
    if payload:
        for key in ("workspace_root", "cwd"):
            if payload.get(key):
                return Path(payload[key]).resolve()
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
            elif v.startswith("[") and v.endswith("]"):
                inner = v[1:-1].strip()
                result[k] = [x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip()] if inner else []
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
    if _IS_ANTIGRAVITY:
        if _AGY_EVENT == "PreToolUse":
            print(json.dumps({"decision": "allow"}))
        else:
            print("{}")
        return 0
    out: dict[str, Any] = {"decision": "allow"}
    if message:
        out["message"] = message
    if extra:
        out.update(extra)
    print(json.dumps(out))
    return 0


def is_antigravity_mode() -> bool:
    return _IS_ANTIGRAVITY


def get_antigravity_event() -> str:
    return _AGY_EVENT


def emit_block(reason: str, hook: str) -> int:
    if _IS_ANTIGRAVITY:
        if _AGY_EVENT == "PreToolUse":
            print(json.dumps({"decision": "deny", "reason": f"[{hook}] {reason}"}))
        elif _AGY_EVENT == "Stop":
            print(json.dumps({"decision": "continue", "reason": f"[{hook}] {reason}"}))
        elif _AGY_EVENT == "SessionStart":
            print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": f"[{hook}] {reason}"}}]}))
        else:
            # PostToolUse and any other event must strictly emit {} under protojson
            print("{}")
        return 0
    print(json.dumps({"decision": "block", "hook": hook, "reason": reason}))
    return 2


def emit_ask(reason: str, hook: str) -> int:
    if _IS_ANTIGRAVITY:
        print(json.dumps({"decision": "ask", "reason": f"[{hook}] {reason}"}))
        return 0
    print(json.dumps({"decision": "ask", "hook": hook, "reason": reason}))
    return 2
