# AI Reader Trial: Can Free Models Read for Us?

> Done 2026-12-25 and 2026-12-26 for [RFC-006](../rfcs/006-ai-reader.md), step 1. A trial to help us choose tools. It is not a Parallex result, and no hard idea was scored.

## The Short Answer
- **Chat models are not good enough at grammar.** We tried four. None passed, alone or as a pair.
- **A small free program made only for grammar passed our limits,** on two sets of labeled sentences.
- **On web pages it just missed our limit** when it worked alone: 95 of 100 right, where we asked for 96.
- **Two grammar programs that must agree passed on web pages:** 97 of 100. We use only their "yes".
- **For meaning and context, one free chat model is enough in practice:** Gemma 4 26B. A second vote did not help.
- **On Persian sentences labeled by other people, it first failed, and passed with better instructions.** At first it often didn't notice that a word has another meaning: it refused 69 of 100, and needed 90. On 200 new pairs it refused 93.

Parts 1 to 3 are about Persian grammar. Parts 4 and 5 are about meaning: part 4 in Persian and English, part 5 only in Persian.

## The Grammar Question
Do these two words form one verb here, as in صبر کردن, or do they only stand near each other? Linguists already answered it, in the [labeled sentences](../data/corpora-and-licensing.md) of PerDT and Seraji.

To pass, 95% of the "yes" answers must be right (precision), and at least 80% of the real verbs must be found (recall). These are the limits of eval F.

## 1. Chat Models
All of them ran on our own computers, for free.

**First test, 80 sentences from PerDT.** We tried several ways of asking, and show the best one for each model. So these numbers look a bit too good.

| Model | Precision | Recall |
| :--- | ---: | ---: |
| Gemma 4 26B, with time to think | 88% (38 of 43) | 95% |
| Gemma 4 12B, explains first | 78% (35 of 45) | 88% |
| Qwen3.5 9B, one-word answers | 88% (22 of 25) | 55% |
| Ministral 3 8B, one-word answers | 86% (6 of 7) | 15% |

**Second test, 100 new sentences from PerDT,** with a clearer explanation of the rule. We left out the kinds of sentences that linguists label both ways, so this test is a bit easier.

| Model | Precision | Recall |
| :--- | ---: | ---: |
| Gemma 4 26B, with time to think | 87% (48 of 55) | 96% |
| Qwen3.5 9B, one-word answers | 97% (28 of 29) | 56% |
| Qwen3.5 9B, with time to think | 100% (13 of 13) | 26% |
| Both say yes: Gemma thinks, Qwen in one word | 97% (28 of 29) | 56% |

- **Qwen ran out of space** in 46 of 100 sentences when it could think, and then gave no answer.
- **The pair added nothing here.** Gemma agreed with every one-word "yes" of Qwen, also with the wrong one.

**Hidden word,** on the 10 puzzles that the Owner had solved: Gemma 26B and Gemma 12B 8 of 10, Qwen 6, Ministral 5.

## 2. A Program Made for Grammar
[Stanza](https://stanfordnlp.github.io/stanza/) is a free program from Stanford. It marks how the words in a sentence belong together. Its Persian model learned from the PerDT sentences, so we tested it only on sentences that were kept out of its training. We changed no setting.

| Sentences | Which cases | Precision | Recall |
| :--- | :--- | ---: | ---: |
| PerDT test part, 1,455 sentences | Clear cases, chosen as in the second test above | **99.0%** (572 of 578) | **98.6%** (572 of 580) |
| | Unclear ones too | 96.4% (757 of 785) | 97.2% (757 of 779) |
| Seraji test part, 600 sentences | Clear cases | **96.9%** (154 of 159) | **96.9%** (154 of 159) |
| | Unclear ones too | 96.4% (345 of 358) | 93.2% (345 of 370) |

It needed less than a minute for each set, on four processor cores and without a graphics chip.

**Is this fair to the chat models?** They got 100 sentences from the training part of PerDT, which we can't give to Stanza. So we made 200 sets of 100 cases from the test part, built in the same way. On average Stanza found 49 of 50, with fewer than 1 wrong "yes".

**We corrected one thing after the first count.** Seraji writes the same fact in two ways: sometimes the noun points to the verb, and sometimes the verb points to the noun, also with the label "compound". Our first count read only the first way, and gave 80% precision for the clear cases. 26 of the 31 "wrong" answers were of the second kind, such as آغاز شد. The table reads both ways.

**How this fits the [phrase trial](phrase-trial.md):** there, Stanza had 93% precision and 98% recall, on another selection: 49 fixed verbs, from both sets together. We did not check if the two ways of writing in Seraji explain the difference.

## 3. The Grammar Program on Web Pages
The labeled sentences are mostly edited text. So we also took sentences from our `native` web texts, one per website. Half or more were pairs that Stanza calls one verb ("finds"), and the rest were pairs that it did not take. We mixed them, added 10 pairs with a known answer, and read them without seeing what Stanza had said.

We wrote the rules of each round before we saw its sentences. The limit was the one of [RFC-008](../rfcs/008-phrases.md): 48 of 50 finds right, and about 80% found.

| Round | What was new | Finds that are right | Found, a rough estimate | Passed? |
| :--- | :--- | ---: | ---: | :--- |
| 1 | Nothing | 40 of 50 | 78% to 82% | No |
| 2 | We first repair the writing: missing half-spaces, and Arabic ي and ك | 45 of 50 | 82% to 85% | No |
| 3, the last | A clearer rule: a fixed expression with a small word, such as در نظر گرفتن, also counts | 95 of 100 | 80% to 86% | **No, by one** |

- **Repairing the writing helped.** In round 1, most mistakes came from words that Stanza had cut wrongly, such as می پردازیم and بهره مند.
- **In round 3, two of the five mistakes** were a word that describes something plus شدن or کردن, as in برقی کردن (to make electric).
- **What it misses** are mostly verbs with a word in between or with داشتن, such as *فعالیت دارند*.
- **Unsure cases counted against Stanza.**
- **The known answers:** the reader got 10, 9 and 9 of 10. We allowed one mistake.

We stopped after round 3, because trying until something passes proves nothing. What came next is a different setup, with one test.

### Two Programs That Must Agree
The second program is Stanza too, but its model learned from Seraji, so from other linguists. A "yes" counts only when both say it.

**Practice,** on the sentences of rounds 2 and 3: about 96% of the shared "yes" answers were right, but they found only about 77%. A better program won't solve that. The linguists of PerDT label خبر دادن and حضور داشتن as a verb with an object, not as one verb, and the programs learned it from them.

**So the Owner changed the job, before the test:** only a "yes" counts. Without a "yes" we know nothing, and the AI readers get no hint. For this job we report how much is found, without a limit.

**The test,** once, with 100 finds on websites we had not used before:

| | Result | Limit |
| :--- | ---: | :--- |
| Shared "yes" that is right | **97 of 100** | 96 |
| Found, a rough estimate | 84% to 86% | none |
| Known answers that the reader got right | 10 of 10 | 9 |

With 100 sentences, the real share can be anywhere from about 92% to 99%.

**The weak spot of all these tests:** Claude, an AI, wrote the rules and read the sentences. No linguist has checked them.

## 4. Meaning and Context
Here a model gets one sentence, one word in it, and a reason. Does the reason fit? Both tests were half Persian and half English, on sentences from our `native` web texts, one website per sentence for each word. We wrote the limits before any model saw the questions. They are the shares of part 3 of the exam in [RFC-006](../rfcs/006-ai-reader.md): yes to 80% of the right reasons, and no to 95% of the wrong ones.

**First test, 40 questions.** Ten words with two clearly different meanings, such as *cabinet* (furniture, or ministers). Claude picked clear sentences.

| Way of asking (explains first) | Right accepted | Wrong refused |
| :--- | ---: | ---: |
| Needed | 16 of 20 | 19 of 20 |
| Gemma, meaning | 20 | 20 |
| Gemma, context | 20 | 19 |
| Qwen, meaning | 18 | 20 |
| Qwen, context | 20 | 19 |

This was too easy to choose between them.

**Second test, 100 questions.** 50 sentences taken by chance, not for being clear. Each came twice: once with a right reason, and once with an almost right one, where only the meaning or only the topic was wrong. For *supply chain*, "a group of shops with the same owner" is almost right.

| Setup | Right accepted | Almost right refused | Passed? |
| :--- | ---: | ---: | :--- |
| Needed | 40 of 50 | 48 of 50 | |
| **One specialist: Gemma** | **49** | **48** | **Yes** |
| One specialist: Gemma, with time to think | 49 | 50 | Yes |
| One specialist: Qwen | 33 | 50 | No |
| Two votes, meaning and context: both Gemma | 49 | 48 | Yes |
| Two votes: meaning Gemma, context Qwen | 41 | 50 | Yes |
| Two votes: meaning Qwen, context Gemma | 36 | 50 | No |

- **Two votes made as many mistakes as one, or more.** We had agreed that they win only with at least 3 mistakes fewer. So we chose one specialist ([ADR-007](../adr/007-reading-model.md)).
- **Gemma is just at the limit for almost right reasons.** Time to think looks better, but a difference of 2 answers can be chance.
- **Qwen is too strict.** It often refuses a right reason because the word alone means something else than the phrase. For اعتماد به نفس (self-confidence) it said that نفس means breath.
- **We skipped 3 sentences** because Claude couldn't give them a sure reason. Real pages have such sentences too.
- **Claude wrote the reasons and decided which are right.** No linguist checked them. In real gaps the reasons are about 10 sentences together, which is harder.

## 5. Two Meanings of One Word
In part 4, Claude decided which answers were right. Here the labels come from other people: Persian pairs of [XL-WiC](../data/corpora-and-licensing.md). Both sentences of a pair have the same word. In half of the pairs it means the same, and in half it doesn't.

### First Test, 200 Pairs: Failed
The reader was Gemma 4 26B with the instructions that RFC-006, step 3, had at that time, and nothing was changed for this test. It read the first sentence, and the second one as its only example. We wrote the limits before any answer. They are the shares of parts 3 and 3b of the exam. We ran it once, on 2026-12-26.

| Pairs with | Result | Needed | Passed? |
| :--- | ---: | ---: | :--- |
| the same meaning: it says yes | **96 of 100** | 80 | Yes |
| a different meaning: it refuses | **69 of 100** | 90 | **No** |

So the reader says yes too easily. Claude read the 31 mistakes and saw two habits:
- **It takes the most common meaning,** in at least 8 of them. For قورباغه it said "frog", but the sentence was about breaststroke. For قانون it said "law", but someone was playing the instrument.
- **It describes a word too broadly.** If both meanings are "a part of something", they look the same.

**What makes this test harder or less fair:**
- The reader normally gets 8 real sentences as examples, and here only one. So this is not a fair guess of its score in the exam.
- The sentences are short, like the examples in a dictionary. Our web texts have more around them.
- About 10 of the 31 labels are very fine, such as the rupee of India and the rupee of Sri Lanka. We didn't change them. Even without those 10, it would be 69 of 90, which is still too low.
- The pairs are public, so the model may have seen them before. That could only make its score look better.

After this test we had seen the 200 pairs, so they were only for practice.

### Second Test, 200 New Pairs: Passed
The Owner chose to improve the reader before opening its exam. The new instructions ask it to list the possible meanings first, and to translate the sentences. It says yes only if both ways say yes. We chose these instructions on the 200 old pairs, after several tries. Then we froze them, and the reader passed a new practice of RFC-006.

Only then it answered 200 new pairs, once, on 2026-12-26. They were taken by chance from the 800 closed ones and share no sentence with the old ones. Nobody had read them. The limits stayed the same.

| Pairs with | Result | Needed | Passed? |
| :--- | ---: | ---: | :--- |
| the same meaning: it says yes | **92 of 100** | 80 | Yes |
| a different meaning: it refuses | **93 of 100** | 90 | **Yes** |

- **It is now stricter.** It refuses a few more right pairs than before, 8 and not 4. For us that is the better mistake, because a wrong sentence does more harm than a missing one.
- **It is close to the line.** With 100 pairs, the real share of different meanings that it refuses can be anywhere from about 86% to 97%.
- **It can still be fooled.** In a recipe for cooking a tongue, it accepted a sentence where زبان means language.
- **The limits of the first test still count:** one example and not 8, short sentences, and pairs that are public.

This doesn't replace the exam. These 200 pairs are now seen too, and 600 stay closed.

## 6. Picking a Meaning From a Dictionary
After the exam [failed](real-runs.md#exam-the-ai-reader-2026-12-26), we tried an easier question. The AI gets a sentence, one marked word, and the meanings that [Wiktionary](../adr/008-dictionary.md) gives for it, in a random order. It only picks a number, or 0 for "none of these".

The right answer comes from Wiktionary's editors: they put that example sentence under that meaning. We wrote the limits down before each test, and ran each model once.

### First Test: Failed
Close meanings were joined before the test, from the meanings alone. Needed: 90 of 100 in both languages. 2026-12-27.

| | English | Persian | Right meaning removed: noticed |
| :--- | ---: | ---: | ---: |
| Always the first meaning | 59 of 100 | 66 of 100 | |
| Gemma 4 26B | 89 of 100 | 89 of 100 | 41 of 60 |
| Qwen3.8 27B | 88 of 100 | 84 of 100 | 42 of 60 |

Claude read the mistakes afterwards. Of Gemma's 22, about 10 were real mistakes. About 11 were doubtful questions, such as "a rise of nearly two degrees" with the label "moving upwards", when "increase" was on the list too.

### Second and Last Test: Passed
The Owner chose one more test with only Gemma, more and cleaner questions, and all new words. The limit of 90% stayed. We added a limit for missing meanings, because that was the weak point.

| | English | Persian | Needed, in each language |
| :--- | ---: | ---: | ---: |
| Always the first meaning | 72 of 150 | 75 of 150 | |
| **Picks the right meaning** | **138 of 150** | **137 of 150** | 135 |
| **Notices that the right meaning is missing** | **25 of 30** | **24 of 30** | 24 |

- **It is a narrow pass.** Persian has exactly the 24 it needed.
- **It was the second try.** The first one failed by one sentence in each language, so luck may have helped.
- **Claude, an AI, checked the questions before the test.** It read 465 and left out 104: 31 for a word that was used before, 61 because more than half of the meanings fit, and 12 for another reason, such as a wrong label or rude words. When a second meaning fitted as well, both counted as right. That can make the test easier for another AI.
- **The model may have read Wiktionary before,** and dictionary sentences are cleaner than web pages.

So this only allows the next step, the design in [RFC-012](../rfcs/012-dictionary-reader.md). It doesn't show that Gemma reads web texts well.

## What This Does Not Show
- **Grammar says nothing about meaning.** It says that دوست داشتن is one verb. It doesn't say that it means love.
- **Nothing about other languages.** Each language needs its own test.
- **Nothing about writing a reason.** In part 4 the model only judged reasons. Finding one is the hidden-word test in part 1, and the exam.
- **The labels are not perfect.** Linguists don't always label the same expression in the same way.
- **Stanza learned the habits of the people who labeled PerDT.** That helps it in the PerDT test. Seraji was labeled by other people.

## Repeat It
| What | Version |
| :--- | :--- |
| Grammar programs | Stanza 1.15.1 with PyTorch 2.8.0, Persian packages `perdt` and `seraji`, Apache 2.0 |
| Labeled sentences | Universal Dependencies, `fa_perdt` and `fa_seraji`, CC BY-SA 4.0. For part 5: XL-WiC, Persian, the 200 `valid` pairs and 200 by chance from `test`, CC BY-NC 4.0. For part 6: examples from English Wiktionary, copy of 2026-12-01, CC BY-SA 4.0 |
| Chat models | `gemma-4-26B_q4_0-it`, Gemma 4 12B, `Qwen3.5-9B-Q4_K_M`, `Ministral-3-8B-Instruct-2512-Q4_K_M`, all Apache 2.0, with llama.cpp. For part 6 also `Qwen3.8-27B-UD-Q4_K_S` |

The scripts and answers are not in Git, because they hold the sentences.
