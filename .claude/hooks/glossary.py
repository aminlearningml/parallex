"""Reads docs/glossary.md, so the hooks never keep their own copy of a word or a status."""

import re
import subprocess
from pathlib import Path

STATUS = re.compile(r"^\s*[-*>]*\s*\**Status:?\**:?\s*(\w+)[ \t]*(.*)$", re.MULTILINE)


def git(cwd, *args):
    result = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def repo_root(path):
    """The repo that holds a file or folder, even if the file does not exist yet."""
    path = Path(path)
    folder = next(p for p in (path, *path.parents) if p.is_dir())
    return git(folder, "rev-parse", "--show-toplevel") or str(folder)


def status_of(text):
    """The Status of an ADR or RFC. A line that lists every choice is a template, not a status."""
    match = STATUS.search(text)
    return match.group(1) if match and "|" not in match.group(2) else ""


def table_rows(root):
    """Every table row in the glossary, as a list of cells."""
    path = Path(root, "docs/glossary.md")
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines if line.startswith("|")]


def confusing_words(root):
    """Section 1: {'seed': 'Say **idea** for ...'}. One row can hold several words: a / b / c."""
    words = {}
    for row in table_rows(root):
        if len(row) == 3 and row[0].startswith("**"):
            for word in row[0].strip("*").split(" / "):
                words[word] = row[2]
    return words


def allowed_statuses(root, term):
    """Section 2: allowed_statuses(root, 'RFC') gives ['Draft', 'Approved', 'Implemented']."""
    for row in table_rows(root):
        if len(row) == 5 and row[0] == f"**{term}**":
            return row[3].split(", ")
    return []
