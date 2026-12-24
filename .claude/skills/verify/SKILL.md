---
name: verify
description: Verify changes end-to-end before committing or opening a PR. Runs available checks, container builds, tests, and data/claim integrity checks, reporting real command output.
---

# Verify Before Commit / PR

## Process
1. Check `git status` and `git diff --stat` to confirm only intended files changed.
2. Run all checks currently configured in the repo (update this skill as soon as ADR-003 locks the stack):
   - Docs-only phase: validate JSON/YAML syntax (e.g., `.claude/settings.json`), check internal Markdown links/paths, and confirm no secrets or raw data files are staged.
   - Code phase (after ADR-003): build local containers, run formatter/linter/typecheck, unit & integration tests, and any relevant evals or citation-integrity checks.
3. For any output involving semantic differences or explanations, verify **Core Invariants**:
   - Every claimed difference references real corpus sentences with provenance & license metadata.
   - No causal or stereotyping language.
   - No raw licensed corpus or `.env` secrets committed.
4. Report **exact commands run and observed pass/fail output**. Do not claim "verified" without real output; if a check cannot run yet, say why clearly.
