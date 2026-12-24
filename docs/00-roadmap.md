# Roadmap

> Owner: **You**. Claude proposes edits; you approve scope changes.

## Current Phase: Phase 0 — Discovery & Feasibility
Goal: Answer the open question from the brief, and make the decisions below, **before** committing to a stack or writing pipeline code.

- [ ] **ADR-001:** Native Persian (`fa`) & English (`en`) corpora, licensing, and ~100 seed ideas (`docs/data/corpora-and-licensing.md`)
- [ ] **ADR-002:** Analysis method (distributional representation, multi-anchor alignment, uncertainty scoring, proof retrieval, Persian normalization)
- [ ] **ADR-003:** Tech stack, service boundaries, and containerized local dev environment
- [ ] **Baseline Evals:** Define concrete pass/fail checks in `docs/research/validation-and-claims.md` (known answers, cross-corpus stability, bilingual human check)

## Phase 1 — Thin End-to-End Vertical Slice (~10 Ideas)
Goal: Prove the whole pipeline end-to-end on a tiny set (e.g., 5 concrete/aligned ideas like numbers/family + 5 abstract/divergent ideas like emotions).

- [ ] Reproducible containerized ingestion + Persian/English normalization + provenance manifest
- [ ] Distributional learning + multi-anchor alignment + confidence score
- [ ] Grounded proof sentence retrieval (RAG) + citation integrity check
- [ ] Automated eval run against the known-answer check
- [ ] Observability basics (structured logs, run metrics, cost tracking)

## Phase 2 — V1 Pipeline (~100 Ideas + Production Engineering)
- [ ] Scale to ~100 ideas across two independent corpora per language (cross-corpus stability test)
- [ ] Integrate **Jev** (System 1) where justified (e.g., native/translated filtering, register tagging, grounding check)
- [ ] Expose analysis core via a small **MCP server** with evals
- [ ] Agentic flow where it is genuinely useful, with evals and cost limits (what it does is decided in an ADR)
- [ ] Event-driven / CQRS separation where it genuinely fits (immutable pipeline snapshots vs. cached query read model)
- [ ] Security, rate limits, auth (if exposed), audit trail, CI/CD, runbook & simulated incident postmortem
- [ ] Human bilingual evaluation pass + map export/visualization

## Before Public Release
- [ ] A version anyone can try without signing up, with rate and cost limits (its form is decided later)

## Later, Not Now (Explicitly Out of Scope for V1)
- Public UX, sharing features, social/X bot
- Large-scale belief surveys (flag non-profit licensing restrictions if ever revisited commercially)
- Expanding beyond Persian and English
