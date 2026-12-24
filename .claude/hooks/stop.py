#!/usr/bin/env python3
"""Gate 2: runs when Claude is about to finish its answer (the Stop hook).

It checks all ADRs, RFCs and the roadmap together. It waits until Claude is done, because
halfway through a job a link may point to a file that Claude is still going to write.
It also sees files that were changed with a shell command.
"""

import json
import sys

import audit_log
from glossary import git, repo_root
from workflow_rules import FOLDERS, ROADMAP, check_all, is_guarded


def changed_files(root, base):
    """Workflow files that differ from `base`: committed, not committed yet, or new."""
    paths = [*FOLDERS, ROADMAP]
    changed = git(root, "diff", "--name-only", base, "--", *paths) if base else ""
    new = git(root, "ls-files", "--others", "--exclude-standard", "--", *paths)
    return [name for name in (changed + "\n" + new).splitlines() if is_guarded(name)]


def main():
    event = json.load(sys.stdin)
    root = repo_root(event["cwd"])
    # The point where this branch left main. Without a main to compare with, use the last commit.
    base = git(root, "merge-base", "origin/main", "HEAD") or git(root, "rev-parse", "--verify", "HEAD")
    changed = changed_files(root, base)
    if not changed:
        return
    problems = check_all(root, base)
    audit_log.record(event, "gate 2", "fail" if problems else "pass", " ".join(problems), files=changed)
    if not problems:
        return
    text = "\n- ".join(["The workflow files break these rules:", *problems])
    if event.get("stop_hook_active"):
        # Claude already had one more try. Let it stop, so it can't loop, and tell the Owner.
        print(json.dumps({"systemMessage": text}))
    else:
        reason = text + "\nFix them. If a fix needs the Owner's decision, don't guess: ask."
        print(json.dumps({"decision": "block", "reason": reason}))


if __name__ == "__main__":
    main()
