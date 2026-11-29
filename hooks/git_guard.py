#!/usr/bin/env python3
"""Before-tool hook: blocks bare pushes, force pushes, protected/non-cg/ pushes, and self-merge/self-approve gh commands."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit_allow, emit_block, get_workspace_root, load_allowlists, read_hook_input

GH_PR_MERGE_RE = re.compile(r"\bgh\s+pr\s+merge\b")
GH_PR_REVIEW_RE = re.compile(r"\bgh\s+pr\s+review\b")
GH_APPROVE_FLAG_RE = re.compile(r"(?:\s--approve\b|\s-a\b)")
GH_API_RE = re.compile(r"\bgh\s+api\b")
GH_API_MERGE_RE = re.compile(r"(?:/pulls/\d+/merge\b|\bmergePullRequest\b)", re.IGNORECASE)
GH_API_APPROVE_RE = re.compile(
    r"(?:/pulls/\d+/reviews\b.*\bAPPROVE\b|\bAPPROVE\b.*/pulls/\d+/reviews\b|\baddPullRequestReview\b.*\bAPPROVE\b)",
    re.IGNORECASE,
)


def check(payload: dict) -> tuple[bool, str]:
    cmd = str(payload.get("command") or "")

    # Gate 2 integrity: block agent self-merge or self-approval via gh CLI.
    if GH_PR_MERGE_RE.search(cmd):
        return False, "Self-merging PRs via 'gh pr merge' is blocked by git-guard (Gate 2 requires human review/merge)."
    if GH_PR_REVIEW_RE.search(cmd) and GH_APPROVE_FLAG_RE.search(cmd):
        return False, "Self-approving PRs via 'gh pr review --approve' is blocked by git-guard (Gate 2 requires a different human reviewer)."
    if GH_API_RE.search(cmd) and (GH_API_MERGE_RE.search(cmd) or GH_API_APPROVE_RE.search(cmd)):
        return False, "Merging or approving PRs via 'gh api' is blocked by git-guard (Gate 2 requires a different human reviewer)."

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
