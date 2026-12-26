# Validation Plan & Claim Boundaries

> Status: **Draft**. The rules for known answers (A), the second source (B), people as judges (E) and phrases (F) are agreed. C and D have no limits yet.

## 1. Hard Non-Claims (Output Guardrails)
Every generated explanation, report, or MCP tool response must obey:
1. **No causality:** Never state language *makes* or *causes* speakers to think/believe X.
2. **No homogenization:** Attribute patterns to the specific corpus/register/period, not "Persians think" or "English speakers believe."
3. **Zero ungrounded claims:** Every claimed neighbor or divergence must link to >= N real proof sentences with corpus ID + license tag.
4. **No claim of sameness:** "no big gap" never means "the same". A smaller difference can be hidden ([RFC-004](../rfcs/004-how-big-a-gap.md#what-no-big-gap-means)).

## 2. Evals
### A. Known-Answer Eval
**Question:** can the tool find answers we already know? If not, we can't trust what it says about hard ideas.

The Owner agreed to these limits on 2026-12-25, before the Engine ran on the first 10 ideas. The reasons and numbers are in the [evals pilot](evals-pilot.md).

| Step | Rule |
| :--- | :--- |
| **Can we see the word?** | Its self-match is 0.4 or more in both languages. If not, the answer is "not enough text". We add more text. We don't lower the limit. |
| **What is a right answer?** | For an English word, the correct Persian word is in the top 5 of about 250 Persian words. |
| **Main test** | At least 40 of 50 everyday word pairs are right. All 50 pass the self-match limit, none come from the first 10 ideas, and the Owner checks the pairs first ([list](everyday-pairs.md)). |
| **Quick look** | At least 3 of the 5 easy ideas are right. |

The tool must pass both the main test and the quick look. The results are in [Real Runs](real-runs.md).

**Goals behind the main test:** a good tool passes at least 95% of the time, and a weak one at most 5%. If each word is a separate try, a tool that is right 92% of the time passes 99.8% of the time, and one that is right half the time almost never passes. Related words can fail together, so the real chances are less exact.

**Hard ideas have no pass or fail.** If *love* and عشق don't match, that may be a finding. "Feelings match less than family words" is something we want to find out, so we report it as a result.

**Not fully blind:** the [method trial](method-trial.md) already scored three, mother, water, bread, love and fear on a small sample. We chose the limits on other words.

**The fixed list** has 246 Persian words ([choices.csv](../../apps/engine/word-lists/choices.csv)). A longer list makes the test harder, so we don't change it between runs.

Phrases such as دوست داشتن have their own test (F).

### B. Cross-Corpus Stability Eval
**Question:** does a difference come back when we change the texts?

We look for each difference in web texts and again in Wikipedia. [RFC-010](../rfcs/010-wikipedia.md) says how. There is no pass or fail for the whole tool. Every difference gets one label:

| Label | Meaning |
| :--- | :--- |
| **Seen in both sources** | The same difference, in the same direction, in web texts and in Wikipedia. Only these count as a finding. |
| **Seen only in web texts** | We show it, but say that it may only be a habit of web pages. |
| **Couldn't test** | The word's self-match in Wikipedia is under 0.4. This is not the same as failing. |

**When does a big gap from the web texts come back?** The Owner agreed to this rule on 2026-12-26. In Wikipedia, all three must be true:
1. **Same direction:** the same language has more of it.
2. **Size:** the gap is 1.0 or more. That is half the limit for web texts, which stays 2.0 ([RFC-004](../rfcs/004-how-big-a-gap.md)).
3. **Not luck:** we draw the articles again at random, 100 times, and there is still a gap at least 95 times.

If not, the label is "seen only in web texts". The limit is lower than on the web because we don't search here: we only look again at a gap that we already found. We chose it with practice words and old exam words, before anyone looked at a hard idea in Wikipedia. We don't change it after that.

**What "came back" doesn't show:** that a gap is special, or why it is there. Everyday words have gaps that come back too. The proof sentences must still show the reason ([RFC-005](../rfcs/005-proof-sentences.md)).

**Why:** in the [pilot](evals-pilot.md), about half of the biggest differences in web texts also appeared in Wikipedia. So one source alone is close to a coin flip.

**In Wikipedia, each article counts once.** Our rule "each website counts once" can't work there, because Wikipedia is one website.

**Expect gaps:** none of the 9 feeling words we tried was clear enough in the Wikipedia sample. More articles may help. If not, we may need another source that is richer in feelings, with its own ADR.

### C. Anchor Sensitivity Eval (Addresses "The Hard Part")
- Test: Bootstrap / drop random subsets of anchor word pairs and measure how much rankings and unique neighbors shift.
- Output: A **confidence score** alongside every result. Higher means more sure.

### D. Grounding & Hallucination Eval (RAG + Jev + LLM)
- Check that every sentence cited exists verbatim in the referenced corpus version.
- Check that LLM summaries do not assert semantic differences absent from the retrieved proof sentences.

### E. People as Judges (`fa` <-> `en`)
**Question:** when the tool says a sentence shows a certain use of a word, do people read it the same way?

1. **Two judges** who speak both languages well. The Owner is one. Claude, an AI, can't be a judge.
2. **20 sentences:** 15 proof sentences, 3 for each hard idea, and 5 trick sentences that don't show the use. The trick sentences catch a judge who says yes to everything.
3. **Blind:** judges don't see each other's answers, the tool's score, or which sentences are tricks.
4. **Context:** they see the sentences before and after.
5. **Answers:** yes, no, both fit, something else, can't tell, or sounds translated.

**Pass:** both judges say yes for at least 12 of the 15 proof sentences. When they disagree, we report "people disagree" and don't pick a winner.

Judges also check that the wording has no stereotypes and follows the non-claims above. With two judges and 20 sentences this is a small test. It can show a clear problem, but it can't prove that a difference is true for all speakers.

For comparison, the 2020 study in the brief reached about 0.33 agreement with people for Dutch and English, with scores only.

### F. Phrases
**Question:** can the tool find a phrase such as دوست داشتن in a sentence?

It can go wrong in two ways: it misses a real one, or it takes a wrong one. We measure both, for each phrase:

| Measure | Meaning | Pass |
| :--- | :--- | ---: |
| **Precision** | Of everything we took, how much was right? | at least 95% |
| **Recall** | Of all the real ones, how many did we find? | at least 80% |

- **Precision comes first**, because a wrong sentence goes into the map and nobody sees it there. A missed sentence only means less text.
- **Recall still matters.** If we always miss split forms such as دوستش دارم, the map leans to one side.
- **At least 50 real examples per phrase.** We start with sentences that linguists have labeled ([stack trial](stack-trial.md)). If there are fewer than 50, the family of the phrase decides, and every phrase is also read on web pages, by its form and by its meaning. The three tests are in [RFC-008](../rfcs/008-phrases.md). *Changed on 2026-12-26: the Owner doesn't label sentences.*
- A phrase that fails is not used until its rule is better.
