# AI Components, Evals & Cost Controls

> Status: **Draft** — the AI model and its budget are not decided yet. They need their own ADR.

## Planned AI Building Blocks
1. **RAG (Proof Sentence Retrieval):** Ground every semantic claim in verbatim sentences from versioned native corpora (metadata filters: language, corpus, register, license).
2. **Jev (System 1 Classifier):** Evaluate for low-cost, calibrated classification tasks:
   - Corpus hygiene (native vs. translated/MT/spam filtering)
   - Register/domain tagging
   - Grounding & non-claim guardrail check (classifier-as-judge)
3. **Frontier LLM (System 2):** Used sparingly to draft readable explanations strictly from retrieved proof sentences — never as a source of linguistic truth.
4. **MCP Server:** Expose small, well-typed tools (e.g., `compare_idea`, `get_proof_sentences`, `check_cross_corpus_stability`) backed by evals.

## Evaluation Strategy
- Deterministic unit/property tests (normalization, provenance, verbatim citation check)
- Scientific evals (`docs/research/validation-and-claims.md`)
- MCP tool-call evals (correct tool selection, argument validity, refusal on unsupported/out-of-scope ideas)
- Prompt/classifier regression suite whenever prompts or thresholds change

## Cost & Rate Controls
- *TBD:* Hard token/API spend caps, caching of explanations keyed by `(snapshot_id, idea_id, prompt_version)`, and System-1-before-System-2 routing.
