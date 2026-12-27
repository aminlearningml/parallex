# Roadmap

> Owner: **You**. Claude proposes edits; you approve scope changes.

The roadmap has two stages. Each stage has its own phases.

1. **Engine (now, this is V1):** the technology, plus a dashboard to monitor, report and analyze.
2. **Product (later):** what people could do with it. We decide this after we see what the Engine finds.

# Stage 1: Engine

## Current Phase: Phase 0 — Discovery & Feasibility
Goal: Answer the open question from the brief, and make the decisions below, **before** committing to a stack or writing pipeline code.

- [x] **ADR-001:** Native Persian (`fa`) & English (`en`) corpora and licensing (`docs/data/corpora-and-licensing.md`)
- [x] **First 10 ideas:** chosen for Phase 1 ([list](research/first-ten-ideas.md))
- [ ] **Idea list:** choose the ~100 ideas (moved out of ADR-001)
- [x] **ADR-002:** Analysis method (distributional representation, multi-anchor alignment, confidence scoring, proof retrieval, Persian normalization)
- [x] **ADR-003:** Tech stack, service boundaries, and containerized local dev environment ([decision](adr/003-tech-stack.md))
- [x] **Baseline Evals:** Define concrete pass/fail evals in `docs/research/validation-and-claims.md` (known answers, cross-corpus stability, bilingual human check)
- [x] **ADR-005:** Everyday language: personal blogs, forums, films and series ([decision](adr/005-everyday-language.md))

## Phase 1 — Thin End-to-End Vertical Slice (~10 Ideas)
Goal: Prove the whole pipeline end-to-end on a tiny set (e.g., 5 concrete/aligned ideas like numbers/family + 5 abstract/divergent ideas like emotions).

The first design is [RFC-001](rfcs/001-first-run.md): from web texts to known answers. The next one is [RFC-002](rfcs/002-translated-text.md): keep translated texts out. Then [RFC-003](rfcs/003-several-words-per-idea.md): several words for one idea. Then [RFC-004](rfcs/004-how-big-a-gap.md): when a gap is a difference. Then [RFC-005](rfcs/005-proof-sentences.md): real sentences that show why. The next design, [RFC-006](rfcs/006-ai-reader.md), asks if a panel of AI models may read those sentences after it passes an exam. The first exam [failed](research/real-runs.md#exam-the-ai-reader-2026-12-26), so no AI reads them for now. Its grammar part is chosen in [ADR-006](adr/006-grammar-tool.md): a grammar program, not a chat model. One free model reads for meaning and context ([ADR-007](adr/007-reading-model.md)). The second try is [RFC-012](rfcs/012-dictionary-reader.md): a dictionary lists the meanings ([ADR-009](adr/009-dictionary.md)), and the AI only picks one. It [failed its exam](research/real-runs.md#exam-the-second-ai-reader-2026-12-27) too, so no AI reader judges a gap for now. [RFC-008](rfcs/008-phrases.md) is about phrases such as دوست داشتن. [ADR-008](adr/008-one-word-or-two.md) says who settles if something like شیر برنج is one word or two. [RFC-009](rfcs/009-personal-writing.md) picks personal blogs for a corpus of their own. [RFC-010](rfcs/010-wikipedia.md) reads Wikipedia, to see if a difference comes back there. [RFC-011](rfcs/011-film-look-up.md) looks up a word in film talk: seen or not seen, never a proof.

- [ ] Reproducible containerized ingestion + Persian/English normalization + provenance manifest
- [ ] Distributional learning + multi-anchor alignment + confidence score
- [ ] Grounded proof sentence retrieval (RAG) + citation integrity check
- [x] Automated run of the known-answer eval ([results](research/real-runs.md))
- [ ] Observability basics (structured logs, run metrics, cost tracking)

## Phase 2 — V1 Pipeline (~100 Ideas + Production Engineering)
- [ ] Scale to ~100 ideas across two independent corpora per language (cross-corpus stability eval)
- [ ] Integrate **Jev** (System 1) where justified (e.g., native/translated filtering, register tagging, grounding check)
- [ ] Expose analysis core via a small **MCP server** with evals
- [ ] Agentic flow where it is genuinely useful, with evals and cost limits (what it does is decided in an ADR)
- [ ] Event-driven / CQRS separation where it genuinely fits (immutable pipeline snapshots vs. cached query read model)
- [ ] Security, rate limits, auth (if exposed), audit trail, CI/CD, runbook & simulated incident postmortem
- [ ] Human bilingual evaluation pass + map export/visualization

## Dashboard
How it is built: [ADR-004](adr/004-dashboard.md). What it shows: [RFC-007](rfcs/007-dashboard.md). First on the Owner's computer only. When it goes public is decided later.
- [ ] Monitor, report on and analyze the Engine
- [ ] Anyone can view the results without signing up, with rate and cost limits. The controls stay private

# Stage 2: Product
Not planned yet. Its phases are written after we see what the Engine finds.

## Later, Not Now (Explicitly Out of Scope for Stage 1)
- Public UX beyond viewing the dashboard results, sharing features, social/X bot
- Large-scale belief surveys (flag non-profit licensing restrictions if ever revisited commercially)
- Expanding beyond Persian and English
- The language map: ancestors and borrowed words. It is needed when a third language comes
