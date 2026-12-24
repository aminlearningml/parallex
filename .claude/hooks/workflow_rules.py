#!/usr/bin/env python3
"""The rules for our workflow files: ADRs, RFCs and the roadmap (W12 to W16 in docs/glossary.md).

Gate 1 (pre_tool_use.py) uses check_document() before a file is saved.
Gate 2 (post_tool_use.py) uses check_all() after a file is saved.
GitHub runs this file on every pull request:  python3 .claude/hooks/workflow_rules.py --base origin/main
"""

import re
import sys
from pathlib import Path

from glossary import allowed_statuses, git, repo_root, status_of

FOLDERS = {"docs/adr": "ADR", "docs/rfcs": "RFC"}
ROADMAP = "docs/00-roadmap.md"
TEMPLATE = "000-template.md"


def kind_of(name):
    """'ADR' or 'RFC' for a workflow document, None for any other file and for the templates."""
    folder, _, file = name.rpartition("/")
    return FOLDERS.get(folder) if file.endswith(".md") and file != TEMPLATE else None


def is_guarded(name):
    return name == ROADMAP or kind_of(name) is not None


# --- One document (Gate 1) ---------------------------------------------------


def check_document(root, name, text, before=""):
    """Problems inside one ADR or RFC. `before` is its text before the change."""
    kind, file = kind_of(name), name.rpartition("/")[2]
    problems = []

    number = re.match(r"(\d{3})-[a-z0-9]", file)
    if not number:
        problems.append(f"W12: name it with a three-digit ID, such as {name.rpartition('/')[0]}/001-short-name.md.")
    elif not re.search(rf"^# {kind}-{number.group(1)}\b", text, re.MULTILINE):
        problems.append(f'W12: the title must start with the ID in the file name: "# {kind}-{number.group(1)}: ...".')

    allowed = allowed_statuses(root, kind)
    old, new = status_of(before), status_of(text)
    if new not in allowed:
        problems.append(f"The {kind} needs a Status line with one of: {', '.join(allowed)}.")
    elif old in allowed and allowed.index(new) < allowed.index(old):
        problems.append(f"W13: a status only moves forward, so {old} can't go back to {new}.")
    return problems


# --- All documents together (Gate 2) -----------------------------------------


def linked_adrs(text, field):
    """The ADR IDs on one line of the header, such as 'Related ADRs: ADR-001, ADR-002'."""
    line = re.search(rf"^\W*{field}\b.*$", text, re.MULTILINE)
    return re.findall(r"ADR-\w+", line.group(0)) if line else []


def find_circle(links):
    """Follow the links from each document. Return the first path that comes back to itself."""

    def follow(name, path):
        if name in path:
            return path[path.index(name):] + [name]
        for target in links.get(name, []):
            circle = follow(target, path + [name])
            if circle:
                return circle
        return None

    return next(filter(None, (follow(name, []) for name in links)), None)


def check_all(root, base=None):
    """Problems in any workflow file. With `base`, also compare each status with that Git version."""
    root, problems, documents = Path(root), [], {}
    for folder in FOLDERS:
        for path in sorted((root / folder).glob("*.md")):
            name = path.relative_to(root).as_posix()
            if not kind_of(name):
                continue
            text = path.read_text(encoding="utf-8")
            before = git(root, "show", f"{base}:{name}") if base else ""
            problems += [f"{name}: {problem}" for problem in check_document(root, name, text, before)]
            doc_id = f"{kind_of(name)}-{path.name[:3]}"
            if doc_id in documents:
                problems.append(f"{name}: W12: {doc_id} is already used by {documents[doc_id][0]}.")
            documents[doc_id] = (name, text)

    # W14: every linked ADR exists, and the links never go in a circle.
    for field in ("Related ADRs", "Status"):
        links = {doc_id: linked_adrs(text, field) for doc_id, (_, text) in documents.items()}
        for doc_id, targets in links.items():
            for target in targets:
                if target not in documents:
                    problems.append(f"{documents[doc_id][0]}: W14: it links to {target}, which does not exist.")
        circle = find_circle(links)
        if circle:
            problems.append(f"W14: these links go in a circle: {' -> '.join(circle)}.")

    status = {doc_id: status_of(text) for doc_id, (_, text) in documents.items()}

    # W15. An RFC that is already Implemented may keep an ADR that was replaced later.
    needed = {"Approved": {"Accepted"}, "Implemented": {"Accepted", "Superseded"}}
    for doc_id, (name, text) in documents.items():
        if doc_id.startswith("RFC") and status[doc_id] in needed:
            for adr in linked_adrs(text, "Related ADRs"):
                if adr in status and status[adr] not in needed[status[doc_id]]:
                    problems.append(f"{name}: W15: it is {status[doc_id]}, but {adr} is {status[adr] or 'not Accepted'}.")

    # W16. A Superseded ADR was Accepted once, so its box stays ticked.
    roadmap = root / ROADMAP
    text = roadmap.read_text(encoding="utf-8") if roadmap.is_file() else ""
    for adr in re.findall(r"^\s*[-*] \[[xX]\] \**(ADR-\w+)", text, re.MULTILINE):
        if status.get(adr) not in {"Accepted", "Superseded"}:
            problems.append(f"{ROADMAP}: W16: the box of {adr} is ticked, but {adr} is not Accepted.")
    return problems


def main():
    base = sys.argv[2] if sys.argv[1:2] == ["--base"] else None
    root = repo_root(Path.cwd())
    if base and not git(root, "rev-parse", "--verify", f"{base}^{{commit}}"):
        sys.exit(f"Can't find {base}, so the status moves (W13) can't be checked.")
    problems = check_all(root, base)
    print("\n".join(problems) or "All workflow files follow the rules.")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
