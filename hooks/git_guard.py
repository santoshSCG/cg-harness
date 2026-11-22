#!/usr/bin/env python3
"""Before-tool hook: blocks bare pushes, force pushes (flags or +refspec), and pushes to protected or non-cg/ branches."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, emit_block, get_workspace_root, load_allowlists, read_hook_input


def check(payload: dict) -> tuple[bool, str]:
    cmd = str(payload.get("command") or "")
    if "git" not in cmd or "push" not in cmd:
        return True, ""

    if re.search(r"(\s--force\b|\s-f\b|\s--force-with-lease\b)", cmd):
        return False, "Force push is blocked by git-guard."

    ws = get_workspace_root(payload)
    allowlists = load_allowlists(ws)
    protected = set(allowlists.get("protected_branches", ["main", "master", "production", "release"]))
    prefixes = allowlists.get("allowed_branch_prefixes", ["cg/"])

    tokens = cmd.split()
    try:
        push_idx = tokens.index("push")
    except ValueError:
        return True, ""

    positional = [t for t in tokens[push_idx + 1 :] if not t.startswith("-")]
    if len(positional) < 2:
        return False, "Bare 'git push' without explicit remote and cg/ branch is blocked by git-guard."

    refspec = positional[-1]
    if refspec.startswith("+"):
        return False, f"Force push via refspec '{refspec}' is blocked by git-guard."

    branch = refspec.split(":")[-1].removeprefix("refs/heads/")
    if branch in protected:
        return False, f"Pushing directly to protected branch '{branch}' is blocked."
    if prefixes and not any(branch.startswith(p) for p in prefixes):
        return False, f"Branch '{branch}' must start with one of {prefixes}."

    return True, ""


def main() -> int:
    payload = read_hook_input()
    ok, reason = check(payload)
    if not ok:
        return emit_block(reason, hook="git-guard")
    return emit_allow()


if __name__ == "__main__":
    raise SystemExit(main())
