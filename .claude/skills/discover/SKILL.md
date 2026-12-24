---
name: discover
description: Structured product, data, research, or architecture discovery sparring partner. Compares options and trade-offs with clear tables and stops for human decisions before writing implementation code.
disable-model-invocation: true
---

# Discovery & Architecture Sparring

Use this workflow to explore open questions (corpora, licenses, Persian/English normalization, analysis methods, stack, boundaries) **without jumping ahead to code**.

## Process
1. Read `docs/brief/one-page-brief.md`, `docs/00-roadmap.md`, and relevant files in `docs/`.
2. Delegate heavy web or repo scanning to the `researcher` subagent so the main thread stays clean and focused.
3. Frame the decision clearly:
   - What question are we answering right now?
   - What constraints from the brief apply (native-only text, provenance/licensing, no AI opinion as evidence, container-first dev, ~100 ideas)?
   - What assumptions are still unverified?
4. Present 2–4 realistic options in a concise comparison table (Pros, Cons/Risks, Cost/Complexity, Reversibility).
5. Give a clear recommendation with plain-language reasoning, explicitly calling out trade-offs and any concepts worth understanding deeply.
6. **Stop and ask the user** to steer or decide before creating or accepting an ADR.
7. Once decided, draft the matching ADR using `docs/adr/0000-template.md` and update the relevant `docs/` file.

## Hard Rule
- Do NOT scaffold application code or pick a stack/vendor silently during `/discover`.
