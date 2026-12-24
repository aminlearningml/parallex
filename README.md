# Parallex

A research-first analysis pipeline measuring what gets lost when an idea moves between two languages — starting with **Persian (`fa`) and English (`en`)** across ~100 seed ideas.

Read `docs/brief/one-page-brief.md` for the source-of-truth project brief and `docs/00-roadmap.md` for what we are (and are not) building right now.

## How This Repo Is Run (Claude Code "Team" Workflow)
- **You own:** roadmap, decisions (ADRs), specs/acceptance criteria, and PR approval.
- **Claude assists:** research, drafting options/trade-offs, containerized implementation, verification, and plain-language walkthroughs.
- **One focused thread at a time**. Start fresh threads between milestones.

## Quickstart Inside Claude Desktop Projects / VS Code
1. Leave `autoMode` / `defaultMode` in your **user** config (`~/.claude/settings.json`) or the UI mode selector — project `.claude/settings.json` only holds safe `allow`/`ask`/`deny` rules.
2. Start **Session 1 (Data Feasibility Spike)** by running `/discover` and asking to investigate Persian & English native corpora and licensing.
3. For every milestone:
   - `/discover` -> debate options & lock an ADR
   - `/spec-and-slice` -> agree on design, tests/evals, and a small build plan
   - Build in a branch inside containers -> `/verify` runs before commits
   - Run the `reviewer` subagent (fresh context) + `/explain-and-review` before merging

https://unreachablelink-test.dummy/somelink
