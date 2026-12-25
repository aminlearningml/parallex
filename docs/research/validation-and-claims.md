# Validation Plan & Claim Boundaries

> Status: **Draft** — concrete thresholds & datasets locked before Phase 1 completion.

## 1. Hard Non-Claims (Output Guardrails)
Every generated explanation, report, or MCP tool response must obey:
1. **No causality:** Never state language *makes* or *causes* speakers to think/believe X.
2. **No homogenization:** Attribute patterns to the specific corpus/register/period, not "Persians think" or "English speakers believe."
3. **Zero ungrounded claims:** Every claimed neighbor or divergence must link to >= N real proof sentences with corpus ID + license tag.

## 2. Evals
### A. Known-Answer Eval
**Question:** can the tool find answers we already know? If not, we can't trust what it says about hard ideas.

The Owner agreed to these limits on 2026-12-25, before the Engine ran on the first 10 ideas. The reasons and numbers are in the [evals pilot](evals-pilot.md).

| Step | Rule |
| :--- | :--- |
| **Can we see the word?** | Its self-match is 0.4 or more in both languages. If not, the answer is "not enough text". We add more text. We don't lower the limit. |
| **What is a right answer?** | For an English word, the correct Persian word is in the top 5 of about 250 Persian words. |
| **Main test** | At least 40 of 50 everyday word pairs are right. All 50 pass the self-match limit, none come from the first 10 ideas, and the Owner checks the pairs first. |
| **Quick look** | At least 3 of the 5 easy ideas are right. |

The tool must pass both the main test and the quick look.

**Goals behind the main test:** a good tool passes at least 95% of the time, and a weak one at most 5%. If each word is a separate try, a tool that is right 92% of the time passes 99.8% of the time, and one that is right half the time almost never passes. Related words can fail together, so the real chances are less exact.

**Hard ideas have no pass or fail.** If *love* and عشق don't match, that may be a finding. "Feelings match less than family words" is something we want to find out, so we report it as a result.

**Not fully blind:** the [method trial](method-trial.md) already scored three, mother, water, bread, love and fear on a small sample. We chose the limits on other words.

**Still open:**
- The 50 pairs. They must not be used as anchor pairs in the same test.
- The fixed list of about 250 Persian words. A longer list makes the test harder.
- Phrases such as دوست داشتن need their own test. The pilot could only read single words.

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
