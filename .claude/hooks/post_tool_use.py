#!/usr/bin/env python3
"""Gate 2: runs just after Claude writes or edits a file (the PostToolUse hook).

The file is already saved, so this can't stop anything. It tells Claude what to fix.
For an ADR, an RFC or the roadmap it checks all of them together, because one change
can break a link in another file.
"""

import json
import re
import sys
from pathlib import Path

import audit_log
from glossary import confusing_words, repo_root
from workflow_rules import check_all, is_guarded


def retired_words(path, name, root):
    if path.suffix != ".md" or not name.startswith("docs/") or name == "docs/glossary.md":
        return []
    text = path.read_text(encoding="utf-8")
    return [
        f'{name}: the word "{word}" is no longer used. {meaning}'
        for word, meaning in confusing_words(root).items()
        if "Stop using" in meaning and re.search(rf"\b{re.escape(word)}s?\b", text, re.IGNORECASE)
    ]


def main():
    event = json.load(sys.stdin)
    path = Path(event["cwd"], event["tool_input"]["file_path"]).resolve()
    root = Path(repo_root(path)).resolve()
    name = path.relative_to(root).as_posix()

    problems = retired_words(path, name, root)
    if is_guarded(name):
        problems += check_all(root)
        audit_log.record(event, "gate 2", "fail" if problems else "pass", " ".join(problems))
    if problems:
        reason = "The file is saved, but this needs a fix:\n- " + "\n- ".join(problems)
        print(json.dumps({"decision": "block", "reason": reason}))  # "block" here means "Claude must read this".


if __name__ == "__main__":
    main()
