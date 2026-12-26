# Evals Pilot: Choosing the Pass Limits

> Done 2026-12-25 for the [known-answer eval](validation-and-claims.md). A small trial to help choose limits. It is not a Parallex result.

## Texts and Words
The same kind of sample as in the [method trial](method-trial.md): 20,000 web texts per language, about 11 million words each. **Translated text was not removed.** Each website has the same weight.

We used practice words only. The first 10 ideas were left out, so the limits were not chosen on them.

## 1. The First Plan Failed
The plan was: numbers and family words match better than feelings, after we correct for noise.

| Practice words | Pairs | Score (average) | Corrected for noise (median) |
| :--- | ---: | ---: | ---: |
| Numbers and family | 10 | 0.51 | 0.72 |
| Everyday things | 10 | 0.41 | 0.78 |
| Feelings | 15 | 0.35 | 0.85 |

After the correction, feelings scored as high or higher. The correction also breaks for rare words: *jealousy* got 5.01, when 1 should be the top. And we never knew that feelings match less. That was a guess, so it can't be the answer key.

## 2. A Score Needs Wrong Answers Next to It

| | پدر | خشم | اعتماد |
| :--- | ---: | ---: | ---: |
| **father** | **0.63** | 0.09 | -0.06 |
| **anger** | 0.02 | **0.53** | 0.01 |
| **trust** | 0.11 | 0.21 | **0.09** |

The correct pairs are in bold. *Father* and *anger* clearly beat the wrong words. *Trust* does not.

## 3. Why "Trust" Fails
- **The phrase اعتماد به نفس (self-confidence)** is 438 of the 2,117 uses. It is closer to *confidence* (0.26) than to *trust* (0.08), so it is a trap to separate. But without it, *trust* only moves from 0.09 to 0.11, which is within chance.
- **The word can't be seen clearly.** Self-match compares a word with itself in two random halves of its websites. پدر gets 0.63 from 591 websites. اعتماد gets 0.17 from 1,097. So counting uses is not enough.

Noise may not be the whole reason. We did not test whether the mix of topics matters.

## 4. The Self-Match Limit
We saw the pattern on 35 practice pairs, then tested it on 207 other pairs. "Right" means the correct word was in the top 5 of 249.

| Limit | Pairs answered | Right |
| :--- | ---: | ---: |
| None | 207 | 79% |
| 0.3 | 143 | 87% |
| **0.4** | **98** | **92%** |
| 0.5 | 49 | 94% |
| 0.6 | 16 | 88% |

Above 0.4 we lose many answers and gain little. **The price:** 74 of the 109 pairs that 0.4 refuses were right. **It is not perfect:** *child* and کودک passed the limit, but the correct word was 13th.

## 5. How Many Words the Test Needs
The chance to pass, if each word is a separate try:

| Pass line | Right 92% of the time | Right 70% | Right 50% |
| :--- | ---: | ---: | ---: |
| 3 of 5 | 99.5% | 84% | 50% |
| 4 of 5 | 95% | 53% | 19% |
| **40 of 50** | **99.8%** | **8%** | **under 0.1%** |

With 5 words, luck decides too much. That is why the main test has 50.

## 6. Does a Difference Survive in Wikipedia?
We took random Wikipedia articles, about 10 million words per language, and used the same practice words. Each article has the same weight.

A **difference** here is an anchor word that is linked much more strongly to the word in one language than in the other. For example, "law" is near *father* in 2.2% of uses in web texts, and near پدر in 0.2%. The likely reason is *father-in-law*. In Wikipedia it is 1.7% and 0.6%.

We used the 67 pairs that pass 0.4 in both sources, and took the biggest differences in web texts for each.

| Biggest differences per pair | Also in Wikipedia | By chance |
| :--- | ---: | ---: |
| 3 | 53% | 13% |
| 5 | 46% | 13% |
| 10 | 38% | 12% |

"By chance" compares with the Wikipedia differences of another pair. "Also in Wikipedia" means the same direction and a gap of at least 0.5 in link strength. Claude chose that limit for the pilot, so the Engine's design must choose it again.

**Feelings are hard to see in Wikipedia.** None of 9 feeling words passed 0.4 there. For امید (hope), about half of 25 random uses were names, by Claude's reading: people called Omid, films, and a political list.

## 7. Phrases
A simple rule from the [stack trial](stack-trial.md), against sentences labeled by linguists:

| Phrase | Real ones found | Wrong ones taken | Precision | Recall | Result |
| :--- | ---: | ---: | ---: | ---: | :--- |
| دوست داشتن | 142 of 143 | 2 | 99% | 99% | Passes |
| صبر کردن | 19 of 22 | 4 | 83% | 86% | Fails, and too few examples |
| به دل گرفتن | 9 of 9 | 9 | 50% | 100% | Fails, and too few examples |

*Corrected on 2026-12-26:* the last row is *to hold a grudge*, not دلم گرفته (*I feel sad*), as we first wrote. There are better rules now, in [RFC-008](../rfcs/008-phrases.md).

## What This Can't Show
- Claude, an AI, chose the word pairs. A native speaker has not checked them. For example, در means "door", but mostly "in".
- The 207 pairs were also the anchor pairs. We only hid the pair being tested, so the real test may be harder.
- 0.4 fits this sample and this way of counting. If the Engine counts differently, we must check that 0.4 still works, on practice words only.
