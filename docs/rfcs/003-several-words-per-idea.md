# RFC-003: Several Words for One Idea

- **Status:** Implemented
- **Related ADRs:** ADR-002

## Problem & Goal
*Heart* does two jobs in English: the organ and the feelings. The Owner feels that Persian gives these jobs to two words: قلب for the organ and دل for the feelings. If the Engine compares *heart* with قلب alone, it may say "Persian doesn't link this idea to feelings". That is false. We only looked at the wrong word.

So the Engine must look at **all** the words of an idea before it says that something is missing.

**It is done when:**
1. An idea can have several words in each language.
2. The Engine calls something "missing" only after it looked at every word of the idea.
3. It passes [an exam](#verification--eval-plan) with new words.

## Non-Goals (Out of Scope)
| Not now | Why |
| :--- | :--- |
| How big a gap counts as a difference | It needs its own design. Until then the Engine **refuses** to show gaps for the hard ideas |
| Phrases, such as دوست داشتن and دلم گرفته | They need their own step and must pass eval F |
| Proof sentences | They explain a difference, so they come after the gap |
| Letting the Engine choose the words | The trial below shows that it is not good enough |

## Proposed Design

### The Rule
> **Something is missing in a language only if every word of the idea lacks it.**
> **A language has something only if we still see it when we count its words together.**

A **made-up** example, with how strongly each word is linked to three other words:

| | blood | love | table |
| :--- | ---: | ---: | ---: |
| **heart** | 1.8 | 1.6 | 0.0 |
| **قلب** | 1.9 | 0.2 | 0.0 |
| **دل** | 0.1 | 1.7 | 0.0 |

With قلب alone, *love* looks missing in Persian. With both words, nothing is missing.

"Together" means that we count as if قلب and دل were one word. We need this for the other direction. دل does only one of the two jobs, so its links look stronger than those of *heart*, which does both. Without this check, that would look like a difference too.

**This follows ADR-002, rule 1:** we show each word on its own, and never mix them into one score. Counting together is only a check inside the rule. We never show it as a score of the idea.

### Same Size First
*Added on 2026-12-25, after the first exam [failed](../research/real-runs.md).*

Some words "shout": درخت (tree) has strong links to many bridge words. Others "whisper": *plan* stands near everything, so all its links are weak. If we compare them as they are, the loud word wins, and a language with louder words seems to have more of everything.

So before the rule compares two words, **we make their lists of links equally long** (the name to look up is **normalization**). Then we compare what stands out for each word, not how loud it is. We do the same with the words counted together. The bridge words that belong to the idea are left out first.

The rule itself doesn't change. We can't see any more that a word whispers, so we show its strength next to the result.

### What You Would See
1. **Each pair of words, with its own score,** as today: heart / قلب and heart / دل. A low score here is not a finding. It can only mean that the word does one job of two.
2. **What is missing, for the whole idea,** when we have decided on the gap.

### Who Chooses the Words
**A person, by meaning, before anyone sees a score.**

- If we choose words after seeing scores, we can make any difference disappear by adding one more word.
- Each word gets the same test as a bridge word: at least 15 of 20 random uses have the meaning of the idea ([word check](../research/word-check.md)). We first take out the known traps, such as *Dell* for دل.
- A word that does two jobs, such as *heart*, must show each job at least 3 times in the 20 uses. Otherwise we would test a job that the texts hardly show. *Added on 2026-12-25.*
- If the list changes later, we write down why.

### When a Word Can't Be Counted
If one word is a phrase we can't find yet, or its self-match is under 0.4, we can't say that every word lacks something. Then the answer for that direction is **"can't tell"**, with the name of the word.

This decides which hard ideas can go first:

| Idea | Ready for this rule? |
| :--- | :--- |
| Fear, luck | Yes, if every word has enough text. بخت and اقبال are rare |
| Patience | Not yet. صبر کردن must be taken out first, and the simple rule for it failed eval F |
| Love, sadness | Not yet. دوست داشتن and دلم گرفته are phrases |

### What We Tried First
Trial on 2026-12-25, with the `native` texts of the first real run and **practice words only**. No hard idea was scored.

We needed ideas where we already know the answer. So we made them: we glued two English words into one, such as *dog + road*. We know that its Persian words are سگ and جاده, so most gaps we find there are false. The name to look up is **pseudoword**. We made 300 of these.

**1. How many gaps are left?** On average for one made-up word, out of about 170 bridge words, when a gap is 1.0 or more. That size is only for this trial.

| | English has it, Persian doesn't | Persian has it, English doesn't |
| :--- | ---: | ---: |
| One Persian word | 5.4 | 12.8 |
| Counted together | 3.8 | **8.0** |
| Missing in every word | **2.5** | |

The bold numbers are the rule we propose. With gaps of 0.5 and 1.5 the order is the same.

**2. Do we still see real differences?** We glued on a third English word and left out its Persian word, so something really was missing. The rule found 42% of those links, and one Persian word alone found 46%. So here the rule costs little, but **we miss many real links either way**, because a word with three jobs shows each job weakly. In the other direction, where Persian has the extra job, the check finds 57%, and a word alone finds nearly all of them. That is the price for fewer false gaps. We accept it, because a wrong difference is worse than a missing one.

**3. Do extra words hurt?** Yes. With three wrong Persian words added, we found 29% instead of 50% (another draw of made-up words). So we don't add words "to be safe".

**4. Can the Engine choose the words itself?** No. We kept one right word and swapped the other for each word on our list. The right one came in the first 5 of about 245 only 66% of the time, and in the first 12 about 80%.

**5. Does "same size" help?** Yes. We tried it after the failed exam, on made-up words from practice words, with three random picks. How often does the right word earn its place?

| How we mark a swap | One English word | One Persian word |
| :--- | ---: | ---: |
| What is missing (the first exam) | 78 to 79% | 69 to 71% |
| Missing, same size | 84 to 90% | 78 to 86% |
| Missing and too much, without same size | 43 to 52% | 66 to 80% |
| **Missing and too much, same size** | **87 to 90%** | **88 to 92%** |
| How alike they are as a whole | 88 to 92% | 88 to 92% |

- We take the bold row. The last one is just as good, but it doesn't use our rule, so a pass would say little about the rule.
- With 2 false gaps per word, the rule now finds 35 to 40% of the planted Persian differences. Before, it found 30 to 33%. For English nothing changes (46 to 49%).
- The two directions are now closer. For 2 false gaps per word, the limit for a gap must be about a fifth higher on the Persian side. Before, it was more than half higher.
- On the 20 words of the first exam it gets 17 right instead of 11. That is **no proof**, because we had seen those answers.

### The Options
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. Best single word** | We have it now | Finds the most false gaps | Easy |
| **B. One mixed score for the idea** | One simple number | Breaks ADR-002. Hides which word does what, and that is the interesting part | Easy |
| **C. The rule above (proposed)** | Fewest false gaps. Each word stays visible | A forgotten word still makes a false gap, and a wrong word hides a real one | Easy: the counted texts stay the same |

### Files and Parts
| Part | What changes |
| :--- | :--- |
| `word-lists/ideas.csv` (new) | One row per word: `idea`, `language`, `word`, `use` (`exam`, `finding`, or `used` after an exam) |
| `learning` | Nothing. It only gets more words to count |
| `comparison` | Counts words together from the links we already save. Writes `gaps.parquet`: for each idea and bridge word, how strong each word is, and what is left missing |
| `evals` | The new exam. It refuses ideas marked `finding` until a gap is agreed |

No new packages, no AI model, no cost.

### What Can Go Wrong
| Problem | What we do |
| :--- | :--- |
| We forget a word of an idea | The Owner checks the list. Later, proof sentences help us notice it |
| A word has another meaning too | The 15 of 20 test, and the list of traps |
| Real ideas behave differently from made-up ones | Likely: *dog* and *road* are further apart than two uses of *heart*. That is why the exam uses real words |

## Verification & Eval Plan

| Test | Passes when | Runs |
| :--- | :--- | :--- |
| **Small tests** | The heart example gives no gap. With قلب alone it gives one. A word that can't be counted gives "can't tell" | Every pull request |
| **Made-up words** | With gaps of 0.5, 1.0 and 1.5, the rule leaves fewer gaps than one word, in both directions. When English has something extra, it finds at least 80% as many of those links as one word does. We also report the other direction, without a limit | Practice run |
| **Exam with new words** | At least 14 of 20 words earn their place | Once, when the Owner decides |

**The exam:** 10 new words that do two jobs, where the other language has a word for each ([list](../research/exam-words.md)). That makes 20 words to test. We swap each one for every word of its language on our lists: 246 in Persian, 190 in English. It earns its place if it comes in the best 5 of 100, so the first 12 in Persian and the first 9 in English.

*Changed on 2026-12-25, before any score:* the exam now tests **both directions**. The Owner saw that one Persian word can do several jobs too, such as شیر (milk, lion, tap). So 6 of the 10 are English words, such as *cabinet* (کابینت and کابینه), and 4 are Persian, such as هوا (*air* and *weather*).

- None of these words was in a test before. The everyday and easy words can't be used, because we have seen their answers.
- The Owner chooses and checks them before any score exists.
- **Why 14:** if a word is right 80% of the time, as in the trial, we pass about 91% of the time. A tool that is right half the time passes about 6% of the time. This counts every word as a separate try.
- **How we swap:** for *orange* we keep پرتقال, and try نارنجی and every other Persian word next to it. The first exam only asked what was still missing. *Changed on 2026-12-25, for the second exam:* we make all words the same size, and add up **what is missing and what is too much**: the average gap in one direction plus the average gap in the other. The right word must have a smaller total than nearly all the others.
- **When one word of an idea is unclear, the whole idea doesn't count.** We can't tell what an unclear word lacks. *Added on 2026-12-25, before any score.*
- **We count exam words only in the spelling we read.** So *state*, but not *stated*, which means "said". Other English words also count their other forms. *Added on 2026-12-25, before any score.*
- We take the first 20 clear words, in the order of the list. With fewer than 20 the result is "not finished". So the last idea on the list is a spare.

**What a pass doesn't show:** that the list of a hard idea is complete, or that a difference is true. It says nothing about how people think.

## Step-by-Step Build Plan
Each step is one pull request, with its tests.

1. **The exam words:** Claude suggests, the Owner chooses and checks.
2. **The rule** in `comparison`, with the made-up words in the practice run. **We stop here and look at it together.**
3. **The exam.** Only now the Engine counts the words in `ideas.csv` and writes `gaps.parquet`. The command is `parallex exam`. Like the first real run, it opens once, after a passed practice run.

**Result on 2026-12-25: the exam [failed](../research/real-runs.md), 11 of 20.** So we go on:

4. **Same size** in `comparison`, and "missing and too much" in the exam. The practice run must pass again, with the same limits.
5. **New exam words:** 10 new ideas and two spares, chosen with the same rules, before any score ([list](../research/exam-words.md)).
6. **The second exam.** Again 14 of 20, and again it opens once, when the Owner decides.

**We could fail again.** In the first exam, 55% of the words were right, while the made-up words said about 75%. Real ideas are harder. If the new way loses as much, about 70% will be right, and then a pass is only about 6 in 10.

**Result on 2026-12-25: the second exam [passed](../research/real-runs.md), 14 of 20,** exactly on the line.

Next, two more designs before the first hard idea: how big a gap counts, and proof sentences. Fear and luck can go first. Phrases open the door for the other three.
