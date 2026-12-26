# RFC-008: Phrases

- **Status:** Approved
- **Related ADRs:** ADR-001, ADR-002, ADR-003

> The Owner agreed with this design by merging it on 2026-12-26. The numbers come from the [phrase trial](../research/phrase-trial.md).

## Problem & Goal
The Engine counts single words. But Persian often says an idea with two: دوست داشتن (to love, to like) is *friend* + *have*. Today the Engine sees a friend there, and no love.

Four hard ideas wait for this:

| Idea | The problem | What we need |
| :--- | :--- | :--- |
| **Love** | دوست داشتن is two words | **Count** the phrase |
| **Sadness** | دلم گرفته ("my heart is caught") is two words | **Count** the phrase |
| **Patience** | About half of صبر is صبر کردن, which mostly means "to wait" | **Take out** the phrase |
| **Luck** | شانس mostly means "chance", but خوش شانس means "lucky" | **Count** the phrase, not شانس alone |

**It is done when:**
1. The Engine can count a phrase as if it were one word.
2. It can take a phrase out, so that its words don't count as something else.
3. Every phrase we use has passed the three tests below.
4. The Owner doesn't have to judge any Persian.

## Non-Goals (Out of Scope)
| Not now | Why |
| :--- | :--- |
| Finding new phrases automatically | We have a short list. A person or a source names each phrase |
| A score for love, luck, patience or sadness | First the phrases must pass. Then each idea opens the usual way ([RFC-004](004-how-big-a-gap.md), [RFC-005](005-proof-sentences.md)) |
| Phrases in old poetry | Another kind of language, with its own experts |

## Proposed Design

### The Main Lesson: Two Questions, Not One
Finding a phrase and knowing what it means are different things.

1. **Is it really the phrase?** *دوست زیاد دارم* means "I have many friends". It has both words, but it is not the phrase.
2. **Does it mean our idea?** *دوست دارید بدانید* is the real phrase, but it means "would you like to know". That is not love.

We can find دوست داشتن very well (49 of 50 on web pages). But only **10 of 20** uses mean loving or liking someone or something. Until now we only planned to test the first question.

### A Card for Each Phrase
Each phrase gets one row in a list that anyone can read, `word-lists/phrases.csv`. The Engine follows the card. It never guesses.

| On the card | Example: love | Example: sadness |
| :--- | :--- | :--- |
| First word, with its endings | دوست، دوستت، دوستش ... | دلم، دلت، دلش ... (never دل alone) |
| Second word | every form of داشتن | "caught" forms of گرفتن |
| What may stand in between | می، خواهم، هم | also خیلی, and "از" with one word |
| What may not stand before it | nothing special | به, because *به دل گرفتن* is to hold a grudge |
| Needs someone or something? | **Yes:** *تو را دوست دارم*, *دوستش دارم* | No |
| May it be one word? | No: *بازی* + *کن* would be *بازیکن*, a player | No. Only for خوش شانس, because our web texts write خوششانس |
| Job | count | count |

**Why so strict about the words in between?** A strict rule was right 96% of the time and found 91%, on 49 Persian verbs that linguists labeled. A loose one found 95%, but was right only 87% of the time. We agreed before that a wrong sentence is worse than a missing one.

### How the Engine Counts It
- **The phrase is one word.** We look at the 5 words before its first word and the 5 words after its last word.
- **Its parts don't count any more.** In *تو را دوست دارم* there is no friend.
- **A phrase with the job "take out"** also hides its parts, and is not counted for any idea. So صبر کردن no longer counts as صبر.
- **دوست داشتن without someone or something** ("I'd like to know") is hidden too, but we report how many there are.

Everything after the counting stays the same: self-match, same size, gaps.

### The Plan per Idea
| Idea | Persian | English | Can it go? |
| :--- | :--- | :--- | :--- |
| **1. Luck** | خوش شانس and بدشانس, with forms such as خوش شانسی | luck, lucky, unlucky | **First.** 19 of 20 mean it, and there is probably enough text |
| **2. Patience** | صبر without صبر کردن. Still to read: تحمل، شکیبایی، بردباری | patience | **Second.** صبر passes with 17 of 20. بردباری may be too rare |
| **3. Love** | عشق, and دوست داشتن with someone or something | love | **Third.** It needs the most rules |
| **4. Sadness** | ناراحت، غمگین، دلم گرفته | sadness, sad | **Last.** دلم گرفته probably needs four to five times as much text. Until then the answer is "can't tell" |

The word lists are proposals. Each word must still pass 15 of 20 in our `native` texts, before anyone sees a score.

**One rule for love, to agree on:** love means to love or like **someone or something**. "I'd love to come" and *دوست دارم بیایم* mean "I want to", so they don't count as love, in both languages. Otherwise Persian love would mostly be about plans and wishes.

### The Same Kinds of Words in Both Languages
For fear we count the Persian verb (می‌ترسم), but not "I'm afraid", the usual English way to say it. That is not a fair comparison: a gap could come from our lists.

**The rule:** before we count an idea, we write down for both languages the noun, the verb, the word that describes a person, and the phrase. Each one is either in the list, or left out with a reason. If a form is out in one language only, we show that next to the result.

Phrases help here too. *Afraid* alone failed, because of advice such as "don't be afraid to try". But **"afraid of"** passed with 15 of 20, exactly on the line. So it gets a card, and fear is counted again with it.

### A Mistake We Found in Our Bridge Words
*Friend / دوست* is one of the 174 word pairs that connect the two languages. But **62% of the uses of دوست are the verb "to love, to like"**. So this bridge is weak, and it was used in every run so far, also for fear.

Phrases repair this: when دوست داشتن is hidden, only real friends are left. The same goes for گوش (ear), where 35% are verbs such as "to listen". Then:
1. We read 20 uses of both words again. If fewer than 15 fit, the pair goes out.
2. We do a new practice run, with the same limits.
3. We count fear (now with "afraid of") and worry again. Old results stay in our records, marked as made with the old bridge.

**What happened on 2026-12-26:** گوش stays, because 19 of 20 uses are an ear. **دوست goes out:** only 13 of 20 are a friend. The others are surnames, "a friendly country" and دوست‌داشتنی (lovable). The practice run passed all its tests, with the pair and without it.

We don't open the old exams again. If the practice run gets clearly worse, we stop and look at it together.

### The Options
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. The simple rule we had** | Already written | Right only 87% of the time | Easy |
| **B. A strict card per phrase (proposed)** | Right 96% of the time. Anyone can read why it took a sentence. About 25 seconds for 13 million words. Free, no new packages | Each phrase needs its own card. Misses about 1 in 10 | Easy: the texts stay the same |
| **C. A free grammar tool (Stanza)** | Finds more: 98% against 94% on the same sentences | Not more often right (93% against 94%). Slow: about 190 words per second. A big package. We can't easily see why it chose something | Easy |
| **D. AI models read every sentence** | Might understand meaning too | Too slow for thousands of uses, and they must pass their exam first ([RFC-006](006-ai-reader.md)) | Easy |

**B now.** If a phrase fails with B, we try C for that phrase only. D can help with the reading in the tests below.

### Files and Parts
| Part | What changes |
| :--- | :--- |
| `word-lists/phrases.csv` (new) | The cards |
| `word-lists/phrase-forms.csv` (new) | The forms of the words on a card, written out, such as دارم، ندارم، داشتم |
| `word-lists/ideas.csv` | A phrase can be a word of an idea |
| `corpus` | Finds the phrases in the original text, because `clean_text` has no full stops. Writes `phrases/fa.parquet`: the text, the place, the length and the phrase |
| `learning` | Uses these places as words, and skips the hidden parts |
| `evidence` | Shows the whole phrase in a proof sentence. A forgotten word may be a phrase |

English uses the same cards when it needs them. Another language needs its own cards, not new code.

## Verification & Eval Plan

### Three Tests for Each Phrase
| Test | Question | Passes when |
| :--- | :--- | :--- |
| **1. Labels** | Does the rule agree with linguists? | Precision 95% and recall 80%, on at least 50 labeled uses (eval F, no change) |
| **2. Web pages** | Is it still right on messy text? | At least 48 of 50 finds are the phrase. We also read 50 places where the first word stands and we did **not** take it, and from those we estimate that we find at least 80% |
| **3. Meaning** | Does it mean our idea? | At least 15 of 20 uses ([RFC-003](003-several-words-per-idea.md)) |

**Why test 2 is new:** an earlier rule was perfect on the labeled sentences, 149 of 149. On web pages, more than half of its finds with a word in between were wrong. The labels come from edited text.

**When there are fewer than 50 labels,** test 1 uses the verb's family. صبر کردن has only 22, so we test its rule on 26 verbs with کردن together. دلم گرفته has no family and only 1 label, and خوش شانس is not a verb. For those two, tests 2 and 3 decide alone, and we say so next to every result.

**A phrase that we take out** must pass tests 1 and 2. For meaning, we read what is **left**: 15 of 20 uses of صبر must mean patience.

### Who Reads
**Not the Owner.** For now Claude reads, as it did for fear, and every sentence with its verdict is saved in `data/`. When the AI panel has passed its exam, it reads the same sentences again. Nothing is published before two people have checked it (eval E).

**Claude alone is a weak spot:** it suggests the words, reads the sentences and judges them. Until the panel can help, we make it harder to fool ourselves:
1. The cards and the limits are in Git **before** the reading starts.
2. **The reader is blind.** Finds and places that we did not take come mixed, without saying which is which. They are read in a fresh session that did not write the cards.
3. **10 sentences with a known answer** from the linguists are mixed in. If the reader gets more than one wrong, we don't use that reading.
4. Every result says "read by one AI".

This changes one agreed line. [Eval F](../research/validation-and-claims.md) says that the Owner labels more sentences if there are fewer than 50. We would replace it with the rules above.

**Test 1 on 2026-12-26,** with the cards as we built them:

| Card | Labels | Precision | Recall | Result |
| :--- | ---: | ---: | ---: | :--- |
| دوست داشتن | 149 | 99.3% | 99.3% | Passes |
| صبر کردن alone | 22 | 100% | 86.4% | Too few labels |
| Its family: 27 words with کردن | 2,821 | 97.8% | 91.5% | Passes |

- **The first try failed.** The family had a precision of 93.6%, because the finder took *بازیکن* (player) and *عملکرد* (performance) for verbs. We fixed that and tried again. So this is practice, not a surprise exam. Test 2 is the fresh one.
- **7 of the 27 words don't pass on their own.** So the test says that the kind of card works, not that a new card may skip its own test.

**Tests 2 and 3 on 2026-12-26:** all five phrases of step 2 pass, read by one AI. دلم گرفته was not tested, because sadness needs more text first. In step 3 a new card, گوش دادن (to listen), passed all three tests too. The numbers, and what we saw next to them, are in the [phrase trial](../research/phrase-trial.md#6-the-blind-reading-of-2026-12-26-tests-2-and-3).

### Other Checks
| Test | Passes when | Runs |
| :--- | :--- | :--- |
| **Small tests** | *تو را دوست دارم* is the phrase. *دوست زیاد دارم* is a friend. *دلم بهانه می‌گیرد* and *به دل گرفت* are not sadness. A hidden word is not counted | Every pull request |
| **Nothing else changed** | Without cards, the counts are exactly the same as before | Every pull request |
| **Practice run** | The same limits as today, with the repaired bridge words | Once after step 3 |

### What Can Go Wrong
| Problem | What we do |
| :--- | :--- |
| **A forgotten word looks like a difference.** We leave out شانس alone, so a part of "luck" is missing | The question "how else can you say this?" in RFC-005. We always show the list of words |
| **English *like* is missing.** دوست داشتن also means "to like", but *like* mostly means "similar to" | We name this limit next to every result for love. If it explains a gap, we claim nothing |
| **"With someone or something" is a simple test.** It looks for را, a short word for a person, or یکدیگر. It misses *کسانی که دوست دارید* (the people you love) | Fewer uses, and that is fine. We report how many we skip |
| **The labels have mistakes** | We read web pages too |

**"No big gap" doesn't mean "the same".** Our rule for gaps also misses real differences: with made-up words it found less than half of the links that we had planted ([RFC-003](003-several-words-per-idea.md)). So for these ideas we write "we found no big gap", never "the languages agree".

**What a pass doesn't show:** that Persian and English see an idea differently. It only means that we count the right words.

## Step-by-Step Build Plan
Each step is one pull request, with its tests.

1. **The cards and the finder,** with test 1. Nothing is counted yet. *Built on 2026-12-26.*
2. **Tests 2 and 3** for the phrases of luck, patience, love and "afraid of", on native texts. **We stop here and look at the results together.** *Read on 2026-12-26.*
3. **Counting,** and the repaired bridge words, with a new practice run. We count Persian with both filters, because a big gap must show with both ([RFC-004](004-how-big-a-gap.md)). *Counting built on 2026-12-26.* Then fear and worry again, when the Owner says so.
4. **Luck,** the first idea with phrases. Then patience, then love.
5. **More text for sadness.** Its size and time come first, and the Owner decides.

With step 1 we also corrected the line about دل گرفتن in the [stack trial](../research/stack-trial.md) and the [evals pilot](../research/evals-pilot.md).
