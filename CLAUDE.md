# Parallex: Project Guide

Read `docs/brief/one-page-brief.md` and `docs/00-roadmap.md` before proposing work.

## Core Invariants (Non-Negotiable)
1. **No AI opinion as evidence.** Every reported semantic difference MUST cite real, native-language sentences retrieved from a versioned corpus. LLMs may help explain or summarize; they may never invent differences.
2. **Native text only.** Do not mix translated text into monolingual corpora without explicit tagging and isolation.
3. **Track provenance & licenses.** Every corpus source, anchor list, and snapshot must carry source, license tag, and version metadata.
4. **No causal or stereotyping claims.** Describe observed distributional patterns in a given corpus — never claim language causes belief or that all speakers think alike.
5. **Container-first local dev.** Once a stack is chosen in an ADR, all services, tests, and pipelines run cleanly inside local containers.
6. **Human stays in control.** Never push directly to `main`. Never guess stack, infra, or data sources before we decide them in an ADR.

## How to Work With Me (Steering & Clarity)
- Prefer **clear, plain-language summaries** first, then link to details or offer to expand.
- **Pause and ask before committing** to irreversible decisions (stack, data sources, architecture changes, large refactors, adding dependencies).
- When presenting options, use a compact comparison table (pros, cons, risks, reversibility) and state your recommendation + why.
- Avoid dumping walls of boilerplate. Break work into understandable chunks so I can follow the reasoning and steer early.
- When building something non-trivial (e.g., Persian normalization, alignment, RAG, Jev, MCP, CQRS), briefly explain the *why* and trade-offs.

## Token Discipline
- Delegate noisy exploration (web research, large file scans, log reading) to the `researcher` subagent so the main thread stays clean.
- Work in one focused session per milestone; recommend starting a fresh session once a milestone is merged.
- Keep `CLAUDE.md` short — add procedures to `.claude/skills/`, facts to `docs/`, and hard guardrails to `.claude/settings.json` or CI.

## Current Commands
- Stack: `docs/adr/003-tech-stack.md`.
- Start the Engine: `docker compose -f apps/engine/compose.yaml run --rm --build engine`
- Get the texts (add `--blocks 8` for a quick try): the same command with `parallex corpus` at the end
- Find the texts that look native (after the texts are there): the same command with `parallex origin` at the end. It marks the Persian texts twice, with a strict and a simple filter
- Get the personal blog texts, apart from the main texts (add `--blocks 8` for a quick try): the same command with `parallex personal` at the end. Then `parallex origin --personal` leaves out the ones with a sign of a translation. For the next steps on these texts alone, put `--data /data/personal` before the step, such as `parallex --data /data/personal learning`. Never open an exam there
- Get the Wikipedia articles, the second source (add `--blocks 8` for a quick try): the same command with `parallex wikipedia` at the end. It leaves out the translated ones, and counts nearby words (RFC-010). To only count again, add `--count-only`. After it, a practice run also looks up its gaps there, and `parallex kind` says if a gap came back. Never look at a hard idea there without asking the Owner
- Get the lines of Persian films, only to look up a word (RFC-011): the same command with `parallex films` at the end. Only on the Owner's own computer, never in the cloud. Claude never reads these lines, and they never go into Git, a public page or an AI model. To look up a word: `parallex films "شیر" --meaning "milk, not a lion"` makes a page with buttons. The page gives the command with `--answers "1y 2n 3?"`, which says seen, not seen or too few lines. The Owner writes the meaning and the answers. `parallex films --delete` removes everything
- Get the dictionary that lists the meanings of a word (RFC-012): the same command with `parallex dictionary` at the end. The first time it downloads 2.0 GB. It says how many of our words are there. It stays in `data/`, never in Git. Never add or join a meaning by hand
- Count nearby words in the native texts (after `origin`): the same command with `parallex learning` at the end. A big gap counts only when both filters show it, so it counts Persian twice
- Practice run (after the counting): the same command with `parallex run --reason "why"` at the end. Every run needs a reason, in one sentence. Its numbers stay in `data/`, never in Git
- The real run opens the exam, **once**: the same command with `parallex run --real --reason "why"` at the end. Only the Owner decides when. Never run it to try something out
- The exam for ideas with several words opens **once** too: the same command with `parallex exam --reason "why"` at the end. Only the Owner decides when. Never run it, or score its words, to try something out
- Prepare old runs for the dashboard, once: the same command with `parallex history` at the end. It marks nothing again
- Make the page with sentences to read (after `learning`): the same command with `parallex proof` at the end. The page stays in `data/`, never in Git. Never tell the Owner what is in its file with answers before they have answered
- The same for the gaps of one idea: `parallex proof "cabinet"`. A hard idea opens only after a passed practice run. The page says what to type next: `parallex reason`, `parallex count`, `parallex words`, `parallex meaning`, `parallex kind`. The Owner writes the reason, names the forgotten words and chooses the kind, never Claude
- Find the pairs of words that test the AI reader (after `origin` and `dictionary`), once: the same command with `parallex ai-words` at the end. It shows only numbers. Never open `exam-words-never-open.json`, never print a word from it, and never make the files again to get other words
- Practice for the AI reader (RFC-012), at most three: the same command with `parallex ai-practice` at the end makes the questions. Then `apps/engine/tools/ai_reader.py` asks the model, on the computer itself, not in the container. Then `parallex ai-mark <folder>` marks it, once. Its results stay in `data/`, never in Git. This reader failed its exam on 2026-12-27, so never use it for real gaps. Never change the question in `ai_reader.py`: a test stops that, because part 1 of the exam was passed with exactly this question
- The exam for the AI reader opens **once**: the same command with `parallex ai-exam` at the end. Then ask the model and mark it, as in a practice, with the folder `exam`. It was opened on 2026-12-27 and failed. Never open it again
- Compare the cards of the phrases with linguists' labels (RFC-008): the same command with `python tools/check_labels.py /data/labels` at the end. `parallex learning` counts a phrase as one word, but only if its card passed its tests
- Every check of the Engine (style, tests, boundaries): `docker compose -f apps/engine/compose.yaml run --rm --build engine ./check.sh`
- Fix the style of the code: the same command with `ruff format .` in place of `./check.sh`
- Start the dashboard and the Engine, then open `localhost:4000`: `docker compose -f apps/dashboard/compose.yaml up --build`. Buttons on the page turn the Engine on and off (practice runs only)
- Every check of the dashboard: `docker compose -f apps/dashboard/compose.yaml run --rm --build dashboard ./check.sh`
- Workflow checks: `python3 .claude/hooks/test_hooks.py` and `python3 .claude/hooks/workflow_rules.py`

## Docs Map
- Brief: `docs/brief/one-page-brief.md`
- Roadmap & scope boundary: `docs/00-roadmap.md`
- Shared words & rules (use these terms): `docs/glossary.md`
- Guardrails & hooks: `docs/guardrails.md`
- Data & licenses: `docs/data/corpora-and-licensing.md`
- Scientific evals & non-claims: `docs/research/validation-and-claims.md`
- Architecture & DDD boundaries: `docs/architecture/`
- Decisions & designs: `docs/adr/` and `docs/rfcs/`
