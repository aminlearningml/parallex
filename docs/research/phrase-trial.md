# Phrase Trial: Can We Find Them, and Do They Mean the Idea?

> Done 2026-12-26 for [RFC-008](../rfcs/008-phrases.md). A trial to help the design. It is not a Parallex result, and no hard idea was scored.

## The Texts We Used
| Text | What for |
| :--- | :--- |
| 35,104 sentences that linguists labeled ([PerDT and Seraji](../data/corpora-and-licensing.md)) | Is this one verb, or two words that only stand close? |
| 23,919 Persian and 23,552 English web texts, about 13 million words each, from our two corpora | How do people really use it? **Translated text was not removed** |

We wrote the labeled sentences without the half-space, because our web texts don't have it either.

## 1. Finding a Verb of Two Words
We took the 49 two-word verbs that linguists labeled most often, such as فکر کردن (to think). We built the rule on one half of the sentences and measured it on the other half: 2,573 real uses.

| Rule | Precision | Recall |
| :--- | ---: | ---: |
| **Simple:** the first word, and the verb within 3 words | 86.6% | 95.2% |
| **Better:** almost nothing may stand in between | **96.2%** | **90.7%** |
| What eval F asks | 95% | 80% |

"Almost nothing" means only the small words that belong to the verb: می and نمی, forms of خواستن (*دوست خواهم داشت*), هم and نیز. For each verb, the rule also knows if a word such as به must stand before it.

**A free grammar tool,** [Stanza](https://stanfordnlp.github.io/stanza/), read 2,160 sentences that it had not seen in training, with 819 real uses:

| | Precision | Recall |
| :--- | ---: | ---: |
| Better rule | 93.7% | 93.8% |
| Grammar tool | 92.7% | 97.6% |

It finds more, but it is not more often right. It read about 190 words per second on one processor core. The rule needs less than half a minute for 13 million words. Both score lower here, partly because the two sets of labels don't follow the same habits.

**The phrases of our ideas:**

| Phrase | Found | Wrong |
| :--- | ---: | ---: |
| دوست داشتن | 148 of 149 | 1 |
| صبر کردن | 19 of 22 | 0 |
| دلم گرفته | **only 1 labeled example** | |

The 3 missed uses of صبر کردن all have a second noun, as in *صبر و حوصله کردن*.

**A mistake in our [stack trial](stack-trial.md), corrected on 2026-12-26:** it said that the simple rule found "9 of 9" for دل گرفتن. All 9 were *به دل گرفتن*, to hold a grudge. That is another phrase. So the labels never told us anything about دلم گرفته.

## 2. Labels Are Not Enough
On the labeled sentences, an earlier rule that allowed other words in between was perfect for دوست داشتن: 149 of 149, and none wrong. On web texts we read 25 of its finds with a word in between, and **14 were wrong**. For example *دوست زیاد دارم*, "I have many friends".

The labeled sentences are mostly edited text. So we must also read web texts. We did that again with the better rule, 50 finds per phrase, one per website:

| Phrase | Right |
| :--- | ---: |
| دوست داشتن | 49 of 50 |
| صبر کردن | 50 of 50 |
| دلم گرفته, with its own rule | 14 of 14, all we found. One is unclear |

## 3. Does It Mean the Idea?
We read 20 random uses, one per website. Our rule: 15 of 20 must mean the idea.

| What we read | Means the idea | What the others were |
| :--- | ---: | :--- |
| دوست داشتن, all uses | **10 of 20** | 9 were "want to", as in *دوست دارید بدانید* (would you like to know). 1 was a typing mistake |
| دوست داشتن with someone or something, as in *تو را دوست دارم* | 19 of 20 | Unclear |
| love | 18 of 20 | "I'd love the time away", a song title |
| "afraid of" | 15 of 20 | Advice and "not afraid of being criticized" |
| صبر without صبر کردن | 17 of 20 | "Wait" and "waiting game" |
| خوش شانس، بدشانس, with their other forms | 19 of 20 | A lucky draw |

For *love* we counted liking a thing too, because the Owner described دوست داشتن as "a mother, or pizza".

About 36% of all uses of دوست داشتن have someone or something that our simple test can see.

*Afraid* alone had about 11 of 20 ([words for fear](fear-words.md)). "Afraid of" is 119 of the 445 uses of *afraid* here.

For luck we already read شانس alone: 6 of 20 mean luck. Most of the others mean "chance", as in شانس موفقیت.

## 4. Is There Enough Text?
| | Uses in the 13 million words | Rough guess for the 241 million native words we count today |
| :--- | ---: | ---: |
| دوست داشتن with someone or something | 794 | 14,000 |
| خوش شانس، بدشانس, with their other forms | 149 | 2,700 |
| دلم گرفته | 15 | 270 |

For comparison: هراس has 1,303 uses there, and its self-match is 0.49. Our limit is 0.4. So دلم گرفته probably needs four to five times as much text.

## 5. A Problem in Our Bridge Words
**دوست is one of our 174 anchor pairs, as *friend / دوست*. But 62% of its uses are the verb دوست داشتن.** So when a Persian page says "I like this film", the Engine sees a friend near the film.

We missed it because the [word check](word-check.md) only read words that looked doubtful. Of the Persian anchor words and answer words that we could test, one more has a big share with another meaning: گوش (ear), where 35% are verbs such as گوش دادن (to listen).

It touches every run so far. But a first check on practice words shows that leaving out both pairs hardly changes the big gaps, and the words of the second exam score the same. We have not checked this for the hard ideas.

## 6. The Blind Reading of 2026-12-26 (Tests 2 and 3)
This time we read **native texts**, and none of the texts from the trial above. Half of the Persian sentences come from texts that the strict filter keeps ([RFC-002](../rfcs/002-translated-text.md)), half from texts that only the simple rule keeps. The reader was a fresh Claude session that didn't write the cards. It read 606 sentences, one per website in each set, without knowing what the Engine chose. The cards and the limits were in Git before.

| Phrase | Finds that are right (at least 48 of 50) | Share we find (at least 80%) | Means the idea (at least 15 of 20) | Known answers |
| :--- | ---: | ---: | ---: | ---: |
| دوست داشتن | 50 | about 97% | 20, only with someone or something | 10 of 10 |
| صبر کردن | 50 | about 99% | 17, for صبر that is left over | 10 of 10 |
| خوش شانس | 50 | about 99% | 16 | no labels |
| بد شانس | 50 | about 100% | 20 | no labels |
| afraid of | 50 | about 100% | 16 | no labels |

**All five pass. Read by one AI.** For the last three, no known answer tested the reader. For خوش شانس and بد شانس, the 50 places that the Engine did not take are places with شانس close by, because خوش or بد alone says nothing. For خوش شانس there were only 36 such websites.

**What we saw:**
- **The verb صبر نمودن slips through.** It is a formal way to say صبر کردن, "please wait". Our card doesn't know it, so it counts as patience. With these 3 sentences as misses, we still find about 95%.
- **Everyday endings of خوش شانس are missing** on the card, such as *شانسیه* and *شانسن*. They are rare.
- **خوش شانس often stands in translated texts, also in texts that we call native.** At least 5 of its 20 sentences for meaning look like machine translation, such as lists of stone crushers: 4 from the simple rule and 1 from the strict filter. We saw this after the reading, when we knew the answers, so it is only a sign.
- **Most phrases are rarer in the texts that the strict filter keeps.** In a million words it has 2.4 uses of خوش شانس, against 9.8 in the texts that only the simple rule keeps. For صبر کردن it is 12.8 against 32.3. The strict filter drops many stories and everyday texts, so this doesn't prove that the others are translated.
- **So there is less text for luck than we thought:** about 1,400 uses in the 241 million words, not 2,700. This is for the strict filter. It is close to هراس with its 1,303 uses, which passed with 0.49, and the limit is 0.4.

**What was not fully blind:** the reader's session was shown a project note with some numbers of the first trial before it read. It told us so. It had not seen which sentences the Engine chose.

## 7. The Second Blind Reading (Step 3)
Step 3 needed one new card and two bridge words read again. We drew 170 new sentences in the same way. The same Claude session as in part 6 read them, so it knew its own first answers, and the shares of part 5.

| What it read | Result | Needed |
| :--- | ---: | ---: |
| **گوش دادن**, "to listen", also with کردن and فرا: finds that are right | 50 of 50 | 48 |
| The share of it that we find | about 100% | 80% |
| Its labels from linguists | 65 labels, precision 100%, recall 96.9% | 95%, 80% |
| Known answers | 10 of 10 | 9 |
| **صبر نمودن**, now on the card of صبر کردن | 20 of 20 | |
| **گوش** that is left is an ear | 19 of 20 | 15 |
| **دوست** that is left is a friend | **13 of 20** | 15 |

- **So the pair *friend / دوست* goes out.** Of the 7 others, 3 are "a friendly country", 3 are surnames and 1 is دوست‌داشتنی (lovable). If "a friendly country" counts, it is 16. But our rule for the reader said "a person", and we don't change a rule after we saw the result.
- *To listen* also has rarer forms, such as گوش سپردن. We don't take these out: they are 3 of the 50 places that are left.
- With the first forms, the labels of گوش دادن gave a recall of 80.0%, because linguists write فرادادن as one word. We added that. So for the labels this is practice. The 50 finds were fresh.

**The practice run:** we counted the same 260 million native words three times: without phrases, with phrases, and also without the pair *friend / دوست*. All eight tests passed each time, and as many pairs were right.

## What This Can't Show
- **Claude, an AI, read the sentences.** Nobody has checked its counts, and some uses were unclear.
- 20 or 50 uses give a rough number.
- We looked at the labeled sentences of our own phrases while we built the rule. So 148 of 149 is practice, not an exam.
- The texts of parts 1 to 5 are unfiltered. Part 6 uses native texts.
