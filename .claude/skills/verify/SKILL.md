---
name: verify
description: Verify changes end-to-end before committing or opening a PR. Runs available checks, container builds, tests, and data/claim integrity checks, reporting real command output.
---

# Verify Before Commit / PR

## Process
1. Check `git status` and `git diff --stat` to confirm only intended files changed.
2. Run the checks for what changed:
   - Docs: validate JSON/YAML syntax (e.g., `.claude/settings.json`), check internal Markdown links/paths, and confirm no secrets or raw data files are staged.
   - Engine: run its check command from `CLAUDE.md`. It builds the container and runs the linter, the style check, the tests and the boundary tests. Also run any eval that the change can affect.
3. For any output involving semantic differences or explanations, verify **Core Invariants**:
   - Every claimed difference references real corpus sentences with provenance & license metadata.
   - No causal or stereotyping language.
   - No raw licensed corpus or `.env` secrets committed.
4. Report **exact commands run and observed pass/fail output**. Do not claim "verified" without real output; if a check cannot run yet, say why clearly.
