#!/usr/bin/env python3
"""Gate 1: runs just before Claude uses a tool (the PreToolUse hook). It can stop the action.

Claude Code sends the planned action as JSON. This script answers in one of three ways:
  - prints nothing: no objection, the normal permission rules decide
  - "deny": the action does not run, and Claude reads the reason
  - "ask": the Owner is asked first

The rules (W1, W8...) come from docs/glossary.md. The map is in docs/guardrails.md.
This is a seat belt, not a lock: it reads the command text, so an unusual command can get past it.
"""

import json
import re
import shlex
import sys
from pathlib import Path

import audit_log
from glossary import git, repo_root, status_of
from workflow_rules import check_document, kind_of

# Files that choose a stack. W9: they need ADR-003 to be Accepted first.
STACK_FILES = re.compile(
    r"(package\.json|pyproject\.toml|requirements[^/]*\.txt|Pipfile|setup\.py|go\.mod|Cargo\.toml"
    r"|pom\.xml|build\.gradle(\.kts)?|Gemfile|(.+\.)?Dockerfile(\..+)?|Containerfile"
    r"|(docker-)?compose[^/]*\.ya?ml)"
)
WRAPPERS = {"sudo", "env", "command", "time", "nohup", "exec", "then", "do", "else", "if", "!", "{"}
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
PUSH_OPTIONS_WITH_VALUE = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}

MERGE = "W8: only the Owner merges. Leave the pull request open and tell the Owner it is ready."
RELEASE = "W7 and W8: only the Owner releases, by hand, after testing."
PUSH_MAIN = "W1: main changes only through a pull request. Push your own branch instead."


# --- Reading a shell command -------------------------------------------------


def split_commands(text):
    """Split a shell line into simple commands: 'a && b' gives [['a'], ['b']]."""
    # Text fed to a command (<<EOF ... EOF) is data, such as a commit message, not a command.
    text = re.sub(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n.*?^\s*\2\s*$", r"\3", text, flags=re.S | re.M)
    text = text.replace("\\\n", " ")
    text = re.sub(r"^\s*#.*$", "", text, flags=re.M)
    lexer = shlex.shlex(text, posix=True, punctuation_chars="();<>|&\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError:  # Odd quotes: fall back to a rough split instead of giving up.
        tokens = re.sub(r"([;&|()\n]+)", r" \1 ", text).replace("\n", " ; ").split()

    commands, current, skip_next = [], [], False
    for token in tokens:
        if skip_next:
            skip_next = False
        elif re.fullmatch(r"[();<>|&\n]+", token):
            if "<" in token or ">" in token:  # A redirect such as 2>&1 is not an argument.
                if current and current[-1].isdigit():
                    current.pop()
                skip_next = True
            else:
                commands.append(current)
                current = []
        else:
            current.append(token)
    commands.append(current)
    return [command for command in map(strip_wrappers, commands) if command]


def strip_wrappers(words):
    """Drop what can stand before the real command: 'sudo', 'NAME=value', 'timeout 60'."""
    while words:
        if words[0] in WRAPPERS or re.match(r"\w+=", words[0]):
            words = words[1:]
        elif words[0] == "timeout":
            words = words[2:]
        else:
            break
    return words


# --- The guardrails ----------------------------------------------------------


def check_command(text, cwd):
    for words in split_commands(text):
        program = Path(words[0]).name
        if program in {"bash", "sh", "zsh"} and "-c" in words[:-1]:
            reason = check_command(words[words.index("-c") + 1], cwd)
        elif program == "git":
            reason = check_git(words[1:], cwd)
        elif program in {"gh", "curl"}:
            reason = check_github(program, words[1:])
        else:
            reason = None
        if reason:
            return reason
    return None


def check_git(args, cwd):
    while args and args[0].startswith("-"):
        if args[0] == "-C" and len(args) > 1:
            cwd = Path(cwd, args[1])
        args = args[2:] if args[0] in GIT_OPTIONS_WITH_VALUE else args[1:]
    if not args:
        return None
    action, args = args[0], args[1:]

    if action == "add" and any(a == "--force" or re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", a) for a in args):
        return ".gitignore: git add --force puts files in Git that .gitignore keeps out (secrets, raw text)."
    if action == "push" and pushes_to_main(args, cwd):
        return PUSH_MAIN
    if action in {"commit", "push"}:
        return check_tracked_files(cwd)
    return None


def pushes_to_main(args, cwd):
    if "--all" in args or "--mirror" in args:
        return True
    names, skip_next = [], False
    for arg in args:
        if skip_next:
            skip_next = False
        elif arg in PUSH_OPTIONS_WITH_VALUE:
            skip_next = True
        elif not arg.startswith("-"):
            names.append(arg)
    targets = [name.lstrip("+").split(":")[-1] for name in names[1:]] or ["HEAD"]
    branch = git(cwd, "branch", "--show-current")
    targets = [branch if target in {"HEAD", "@"} else target for target in targets]
    return any(target in {"main", "refs/heads/main"} for target in targets)


def check_tracked_files(cwd):
    root = git(cwd, "rev-parse", "--show-toplevel")
    if not root:
        return None
    ignored = git(root, "ls-files", "-ci", "--exclude-per-directory=.gitignore").splitlines()
    if ignored:
        return f".gitignore: these files must stay out of Git: {', '.join(ignored[:5])}. Unstage them."
    for name in git(root, "ls-files").splitlines():
        reason = check_stack_file(Path(root, name), root)
        if reason:
            return reason
    return None


def check_github(program, args):
    if program == "gh" and args[:2] == ["pr", "merge"]:
        return MERGE
    if program == "gh" and args[:1] == ["release"] and args[1:2] and args[1] not in {"list", "view", "download"}:
        return RELEASE
    text = " ".join(args)
    if program == "gh" and args[:1] != ["api"] or program == "curl" and "api.github.com" not in text:
        return None
    if re.search(r"\b(mergePullRequest|enablePullRequestAutoMerge|enqueuePullRequest)\b", text):
        return MERGE
    if re.search(r"\bcreateRelease\b", text):
        return RELEASE
    # Reading is fine. Only a call that changes something is stopped.
    method = re.search(r"(?:-X|--method|--request)[ =]?(\w+)", text)
    sends_data = re.search(r"(?:^|\s)(-f|-F|--field|--raw-field|--input|-d|--data)", text)
    if (method.group(1).upper() == "GET") if method else not sends_data:
        return None
    if re.search(r"pulls/[^/\s]+/(merge|ccr/auto_merge)\b|repos/[^/\s]+/[^/\s]+/merges\b", text):
        return MERGE
    if re.search(r"repos/[^/\s]+/[^/\s]+/releases\b", text):
        return RELEASE
    return None


def check_stack_file(path, root):
    if not STACK_FILES.fullmatch(path.name):
        return None
    for adr in Path(root, "docs/adr").glob("003-*.md"):
        if status_of(adr.read_text(encoding="utf-8")) == "Accepted":
            return None
    return f"W9: {path.name} chooses a stack, and ADR-003 (stack) is not Accepted yet."


def check_file_change(tool, data, cwd):
    """Return (decision, reason) for a file that Claude wants to write or edit."""
    path = Path(cwd, data["file_path"]).resolve()
    root = Path(repo_root(path)).resolve()
    reason = check_stack_file(path, root)
    if reason:
        return "deny", reason

    name = path.relative_to(root).as_posix()
    if not kind_of(name):
        return None
    before = path.read_text(encoding="utf-8") if path.is_file() else ""
    if tool == "Write":
        after = data["content"]
    else:  # Work out what the file will look like after the edit.
        after = before.replace(data["old_string"], data["new_string"], -1 if data.get("replace_all") else 1)
    problems = check_document(root, name, after, before)
    if problems:
        return "deny", f"{name} was not saved. " + " ".join(problems)
    if status_of(after) in {"Accepted", "Approved"} and status_of(before) != status_of(after):
        return "ask", f"Only the Owner says yes to an ADR or RFC. Mark {path.name} as {status_of(after)}?"
    return None


def decide(event):
    tool, data, cwd = event["tool_name"], event["tool_input"], event["cwd"]
    if tool == "Bash":
        reason = check_command(data["command"], cwd)
        return ("deny", reason) if reason else None
    if tool in {"Edit", "Write"}:
        return check_file_change(tool, data, cwd)
    if tool.startswith("mcp__"):  # settings.json sends only merge and release tools here.
        return "deny", RELEASE if "release" in tool else MERGE
    return None


def main():
    event = json.load(sys.stdin)
    decision = decide(event)
    if decision:
        audit_log.record(event, "gate 1", *decision)
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision[0],
            "permissionDecisionReason": decision[1],
        }}))


if __name__ == "__main__":
    main()
