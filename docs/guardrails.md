# Guardrails: Which Rule Runs at Which Hook

A **guardrail** is an agreed rule that a machine enforces. A **hook** is a moment in Claude's work when Claude Code runs our own script. This page says which rule sits at which moment.

It adds no new rules. The rules live in the [glossary](glossary.md), and the scripts are in `.claude/hooks/`.

## Where the Hooks Run

| Where Claude works | Do the hooks run? |
| :--- | :--- |
| Claude Code on the Owner's computer, in this repo | Yes, after the Owner trusts the folder |
| A cloud session with only this repo | Yes |
| A thread in a Claude project (cloud) | **No.** [Claude's docs](https://code.claude.com/docs/en/claude-projects) say project threads skip a repo's hooks. There, only GitHub's rules and `CLAUDE.md` apply |

This is why Gate 2 also runs on GitHub, as the check **Workflow rules**. It sees every pull request, wherever the change was made.

## The Hooks

| Moment | Hook | What it does | Rule | Does GitHub already do it? |
| :--- | :--- | :--- | :--- | :--- |
| The Owner sends a message | `UserPromptSubmit` | If the message has a word that had two meanings, gives Claude the agreed meaning | Glossary, part 1 | No |
| **Gate 1:** before a tool runs | `PreToolUse` | Stops a merge | W8 | **No.** GitHub asks for 0 approvals, so it would let Claude merge |
| | | Stops a release | W7, W8 | No |
| | | Stops a push to `main` | W1 | Yes. The hook only says it earlier |
| | | Stops a commit or push with files that `.gitignore` keeps out | `.gitignore` | Partly. Its secret scan runs after the push, when the file is already public |
| | | Stops stack files, such as `package.json`, until ADR-003 is Accepted | W9 | No |
| | | Does not save an ADR or RFC with a wrong ID or status word, or a status that goes back | W12, W13 | Yes, later, in Workflow rules |
| | | Asks the Owner before an ADR becomes Accepted or an RFC becomes Approved | Glossary, actions | No |
| After a file is written | `PostToolUse` | Tells Claude to replace the word we stopped using | Glossary, part 1 | No |
| **Gate 2:** Claude is about to finish | `Stop` | If a workflow file changed, checks all ADRs, RFCs and the roadmap together. If a rule is broken, Claude has to go on and fix it | W12 to W16 | Yes, later, in Workflow rules |
| A long conversation was shortened | `SessionStart` (`compact`) | Gives Claude the agreed meanings again | Glossary, part 1 | No |

**Why most of them sit at `PreToolUse`:** it is the only one here that can stop an action before it happens. `PostToolUse` runs when the file is already saved, so it can only ask for a fix.

**Why `PermissionRequest` is not used:** it runs when Claude Code is already about to ask the Owner, and it can only answer for them. To *make* Claude ask, `PreToolUse` returns "ask".

**Why there are two gates:** Gate 1 sees one file, before it is saved, so it can stop a mistake inside that file. Gate 2 sees all the files together, so it can find a broken link between them.

**Why Gate 2 waits until Claude finishes:** halfway through a job, an RFC may link to an ADR that Claude is still going to write. Checking then would be a false alarm. Gate 2 sends Claude back only once per answer, so it can't loop. If a problem is still there, the Owner sees a message.

## The Guardrail Files

Claude must ask the Owner before it edits `.claude/hooks/` or `.claude/settings.json` (W17), so it can't loosen its own rules unseen. This is an `ask` rule in `.claude/settings.json`, not a hook. Like the hooks, it does not work in project threads. There, the Owner sees the change in the pull request.

## The Log

Each time Gate 1 stops something or asks, and each time Gate 2 checks changed workflow files, one line goes into `.claude/guardrails-log.jsonl`: the time, session, gate, tool, files, result and reason.

The log stays on your computer, because this repo is public. It never holds the text of a command or a file, because those can contain a secret.

## Rules That Are Not Hooks

| Rule | Why not | Who checks it |
| :--- | :--- | :--- |
| W2 checks passed | GitHub does it | GitHub |
| W3 to W6, W11 | They need judgment | Owner |
| W10 feature code needs an Approved RFC | There is no code yet, so a script can't tell what feature code is | Owner |
| P1 to P7 | They are about results, so they belong in the product's code and evals | Later, with the design |

## Limits

- This is a seat belt, not a lock. The scripts read the text of a command, so an unusual command can get past them. The locks are on GitHub.
- Gate 1 doesn't see a file that is changed with a shell command. Gate 2 and the GitHub check do.
- The `ask` rule covers Claude's edit tools and common shell commands such as `sed`. An unusual command can get past it, but the change still shows in the pull request.
- GitHub compares a status with `main` by file name, so it can't see a status go back if the file is also renamed.
- If the `PreToolUse` script breaks, Claude's action is stopped (`onFailure: "block"`). If another script breaks, work goes on, and GitHub still checks the pull request.
- The scripts need `python3` and nothing else. This does not choose the project's stack.

## Test Them

```sh
python3 .claude/hooks/test_hooks.py      # the hooks themselves
python3 .claude/hooks/workflow_rules.py  # our workflow files
```
