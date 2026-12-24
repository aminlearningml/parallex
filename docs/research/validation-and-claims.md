# Validation Plan & Claim Boundaries

> Status: **Draft** — concrete thresholds & datasets locked before Phase 1 completion.

## 1. Hard Non-Claims (Output Guardrails)
Every generated explanation, report, or MCP tool response must obey:
1. **No causality:** Never state language *makes* or *causes* speakers to think/believe X.
2. **No homogenization:** Attribute patterns to the specific corpus/register/period, not "Persians think" or "English speakers believe."
3. **Zero ungrounded claims:** Every claimed neighbor or divergence must link to >= N real proof sentences with corpus ID + license tag.

## 2. Evals
### A. Known-Answer Eval
- Hypothesis: Concrete/universal categories (numbers, immediate family) show significantly higher cross-lingual alignment than abstract/emotion categories.
- Metric: the match score from [ADR-002](../adr/002-comparison-method.md), corrected for noise, with a 95% range. The pass limit is set with the first 10 ideas, before we look at their results.

### B. Cross-Corpus Stability Eval
- Hypothesis: Genuine lexical differences persist when swapping Source A for Source B within each language.
- Test: Compare divergence rankings and top unique neighbors across Corpus Pair 1 vs. Corpus Pair 2.

### C. Anchor Sensitivity Eval (Addresses "The Hard Part")
- Test: Bootstrap / drop random subsets of anchor word pairs and measure how much rankings and unique neighbors shift.
- Output: A **confidence score** alongside every result. Higher means more sure.

### D. Grounding & Hallucination Eval (RAG + Jev + LLM)
- Check that every sentence cited exists verbatim in the referenced corpus version.
- Check that LLM summaries do not assert semantic differences absent from the retrieved proof sentences.

### E. Human Bilingual Evaluation (`fa` <-> `en`)
- Small rubric with bilingual reviewers rating:
  1. Accuracy of proof sentence sense
  2. Recognizability of claimed difference
  3. Whether phrasing respects non-claims (no stereotyping)
- Baseline reference from brief: 2020 study achieved ~0.33 agreement on Dutch–English (for score-only output).
