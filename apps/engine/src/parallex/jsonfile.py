"""Writes the files that the dashboard reads."""

import json
from pathlib import Path


def write_json(file: Path, content: dict) -> None:
    """Writes a whole file or nothing, so the dashboard never reads half of one."""
    half = file.with_suffix(".half")
    half.write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")
    half.replace(file)
