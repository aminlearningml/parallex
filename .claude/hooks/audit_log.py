"""Writes one line per decision to .claude/guardrails-log.jsonl.

The log stays on this computer: .gitignore keeps it out of Git, because the repo is public.
It never holds the text of a command or a file, because those can contain a secret.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from glossary import repo_root


def record(event, gate, result, reason="", files=None):
    folder = Path(repo_root(event["cwd"]), ".claude")
    line = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "session": event.get("session_id", ""),
        "gate": gate,
        "tool": event.get("tool_name", ""),
        "files": files or [f for f in [event.get("tool_input", {}).get("file_path")] if f],
        "result": result,
        "reason": reason,
    }
    try:
        with open(folder / "guardrails-log.jsonl", "a", encoding="utf-8") as log:
            log.write(json.dumps(line, ensure_ascii=False) + "\n")
    except OSError:
        pass  # A log that can't be written must never change a decision.
