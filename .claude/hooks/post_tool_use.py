#!/usr/bin/env python3
"""Runs just after Claude writes or edits a file (the PostToolUse hook).

The file is already saved, so this can't stop anything. It tells Claude what to fix.
"""

import json
import re
import sys
from pathlib import Path

from glossary import allowed_statuses, confusing_words, repo_root, status_of


def problems_in(path, root):
    name = path.relative_to(root).as_posix()
    if path.suffix != ".md" or not name.startswith("docs/") or name == "docs/glossary.md":
        return []
    text, problems = path.read_text(encoding="utf-8"), []

    term = {"adr": "ADR", "rfcs": "RFC"}.get(path.parent.name)
    if term and not path.name.startswith("0000-"):  # 0000 is the template.
        allowed = allowed_statuses(root, term)
        if allowed and status_of(text) not in allowed:
            problems.append(f"An {term} needs a Status line with one of: {', '.join(allowed)}.")

    for word, meaning in confusing_words(root).items():
        if "Stop using" in meaning and re.search(rf"\b{re.escape(word)}s?\b", text, re.IGNORECASE):
            problems.append(f'The word "{word}" is no longer used. {meaning}')
    return problems


def main():
    event = json.load(sys.stdin)
    path = Path(event["cwd"], event["tool_input"]["file_path"]).resolve()
    root = Path(repo_root(path)).resolve()
    problems = problems_in(path, root)
    if problems:
        reason = f"{path.name} does not match docs/glossary.md. " + " ".join(problems)
        print(json.dumps({"decision": "block", "reason": reason}))  # "block" here means "Claude must read this".


if __name__ == "__main__":
    main()
