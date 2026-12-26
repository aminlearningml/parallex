# RFC-004: When Is a Gap a Difference?

- **Status:** Implemented
- **Related ADRs:** ADR-001, ADR-002

> Merging this page means that the Owner approves this design.

## Problem & Goal
For each idea and each bridge word, the Engine gives a **gap**: how much stronger the link is in one language than in the other ([RFC-003](003-several-words-per-idea.md)). But two languages are never exactly the same, so there is always *some* gap. If we call every gap a difference, every idea looks different.

So we need a rule for which gaps are worth looking at, and for when we may say "difference".

**It is done when:**
1. The Engine marks the big gaps of an idea, with one rule that is fixed before we see any hard idea.
2. Next to every result we see what everyday words give, so nobody is impressed by an ordinary number.
3. It passes the [tests](#verification--eval-plan) below.

## Non-Goals (Out of Scope)
| Not now | Why |
| :--- | :--- |
| Finding and showing proof sentences | The next design. This page only says that they are needed |
| Reading Wikipedia | The second source needs its own design |
| Results for the hard ideas | They stay closed until proof sentences work |

## Proposed Design

### The Rule
**Step 1: is the gap big?** A gap is a **big gap** when both are true, [with both filters](#both-filters-must-show-it):
- **Size:** it is 2.0 or more, in either direction. Everyday words have about one gap of that size in each direction.
- **Not luck:** we draw the websites again at random, 100 times, and there is still a gap at least 95 times. The name to look up is **bootstrap**.

**Step 2: is it a difference?** The Engine never says "difference" on its own. A big gap is only a place to look. We call it a difference when its proof sentences show it, as the [glossary](../glossary.md) already asks (P1). To count as a finding, it must also come back in the second source ([validation plan](../research/validation-and-claims.md), B).

**We always show the ordinary number next to it.** For example (made up): "This idea has 3 big gaps. An everyday word has about 2." With that, we would *not* say that the idea is special.

**What does 2.0 mean?** The Engine measures links on a scale where each step multiplies. In the trial, a gap of 2.0 or more usually meant that the bridge word was about 7 times as common near the word in one language as in the other, compared with chance.

### Both Filters Must Show It
*Added on 2026-12-26, before any new count of a hard idea.*

We choose the Persian texts in two ways: with the strict filter, and with the simple rule ([RFC-002](002-translated-text.md#a-second-way-for-big-gaps)). The first can make a gap that isn't real, and the second can hide a real one. We tried both on practice words, and many big gaps showed in only one of them. Most of that is luck, but not all.

**The Owner decided:** a big gap counts only when it is big, and not luck, both times.

```mermaid
flowchart LR
  T[Persian texts] --> A[Strict filter] --> C1[Count] --> G1{Big gap?}
  T --> B[Simple rule] --> C2[Count] --> G2{Big gap?}
  E[English texts] --> C3[Count] --> G1 & G2
  G1 & G2 -->|both yes| Y[A big gap]
  G1 & G2 -->|one says no| N[Not a big gap]
```

- **The number we show** is the smaller of the two gaps.
- **The proof sentences** come from the texts of the strict filter, because fewer of them are translated.
- **What doesn't change:** the limit of 2.0, the exams and the everyday words. They still use only the strict filter.

**When a word is clear with one filter, but has too little text with the other, we say "can't tell".** Claude chose this, not the Owner. The Owner can change it when reading this page.

| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. "Can't tell" (built)** | Fits the decision: both must show it, and one of them can't | A few rare words give no answer | Easy |
| **B. Use the filter that is clear** | More answers | Then one filter decides alone, and that is what we wanted to avoid | Easy |

### What "No Big Gap" Means
*Added on 2026-12-26, after a test on practice words. The Owner decided to keep the method and the limit, and to say clearly what they can't see.*

We gave an English word the Persian word of another idea, such as *joy* with خشم (anger). So we knew that the two were different. Then we made the difference smaller, by mixing the websites of the right word and the wrong one.

| How different the Persian word is | Does the Engine show a big gap? |
| :--- | :--- |
| Completely | Nearly always, also for close ideas. It misses some very close pairs, such as *dog* with گربه (cat) |
| About half | Only about half the time |
| About a quarter | Mostly not |

**So we write:** "We found no big gap. The idea is probably not completely different in these texts, but a smaller difference can be hidden." We never write "the same" or "no difference".

**The other way around is weak too:** more than half of the everyday words with their right Persian word have a big gap. So one big gap doesn't show that two ideas are different.

**Limits of this test:** mixed websites are not a real difference between two languages, and Claude chose which words are close.

### Why Not Just "Big Means Different"?
Because everyday words have big gaps too. We looked at 111 practice pairs that the Engine gets right, such as *weapon* and سلاح. Some of their big gaps come from a fixed expression. For example, سلاح سرد ("cold weapon") means a knife or a sword, so *cold* is near سلاح but not near *weapon*. The gap is real, but it says little about how people use the idea of a weapon.

No size can tell an expression from a deeper difference. Only sentences can.

### What We Tried First
Trial on 2026-12-25, on the `native` texts of the second exam. We used only practice words and words from past exams. **No hard idea was scored.**

**1. How strict should we be?** We set the limit on the practice words and then looked at two other groups:
- **Ordinary:** 64 other everyday and easy pairs. How many big gaps does one pair have, in both directions together?
- **Something is really missing:** 22 ideas from the two exams, such as *cabinet*. We took one of its two words away, such as کابینه (the ministers), and asked if the Engine sees that this job is missing. We could test this for 34 jobs. For the others, no bridge word shows the job clearly, whatever the limit.

| A big gap is at least | Big gaps in an ordinary pair | Ordinary pairs with at least one | Missing jobs we notice |
| ---: | ---: | ---: | ---: |
| 1.5 | 4.2 | 95% | 33 of 34 |
| **2.0** | **1.7** | **73%** | **27 of 34** |
| 2.5 | 0.9 | 55% | 21 of 34 |
| 3.0 | 0.5 | 34% | 16 of 34 |

All rows also use the "not luck" test. "Notice" means that at least one bridge word of the missing job has a big gap.

**2. Does "not luck" help?** Yes, for rare words. When we kept only 200 websites for a Persian word, its false extra links fell from 2.2 to 0.3 per word. When we compared a word with itself, in two halves of its own websites, big gaps fell from about 0.5 to 0.1 per word. On missing jobs it cost nothing.

**3. Do we need one limit per direction?** No. "One gap per everyday word" gives 2.04 for English and 2.09 for Persian. So we use one simple number.

**4. Is a smarter limit better?** We also tried a limit for each bridge word, because some bridge words, such as *hell*, have big gaps more often. It noticed a few more missing jobs, but also gave more ordinary gaps. So we take the simple one.

### The Options
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. 1.5, not strict** | Misses almost nothing | About 4 ordinary gaps for every idea. A lot of reading for nothing | Easy |
| **B. 2.0 (proposed)** | Notices about 4 of 5 missing jobs, with about 2 ordinary gaps | Still needs sentences to remove those 2 | Easy |
| **C. 3.0, very strict** | Few ordinary gaps | Misses more than half of the missing jobs. A third of everyday pairs still have a big gap | Easy |

**Why B:** the sentences come after this step and can remove a wrong gap. Nothing can bring back a gap that we never looked at. But with A, a person must read too much.

**Changing the limit later:** only before we open a hard idea, or with new words and a written reason. Otherwise we could move the limit until we like the answer.

### Files and Parts
| Part | What changes |
| :--- | :--- |
| `learning` | Counts the Persian texts twice. The counts of the simple rule go to `links/simple/fa/` |
| `comparison` | Adds the "not luck" test, and asks both filters. `gaps.parquet` says for each gap if it is big |
| `evals` | The practice run also runs the tests below, and saves how many big gaps everyday words have |
| `settings.toml` | The limit, 2.0, and the 100 draws |

The numbers of the everyday words belong to one set of texts. With other texts, we count them again.

No new packages, no AI model, no cost.

### What Can Go Wrong
| Problem | What we do |
| :--- | :--- |
| **We forgot a word of an idea.** Then a job looks missing in a whole language | This rule can't see that. The second exam gave the same warning. The Owner checks the list, and the sentences help us notice it |
| **An idea with several words has more ordinary gaps** | It does: 2.7 for the exam ideas, against 1.7. Some may come from a third job. We show both numbers |
| **A rare word lacks links only because we saw too little of it** | "Not luck" doesn't help in this direction: with 200 websites, a word lacks 1.8 links instead of 0.7. The self-match limit stops the worst cases. We also show the number of websites |
| **We miss a real gap**, because translated texts hide it with the simple rule | We accept this. "No big gap" was never proof that two words are the same, and now it is a little weaker |
| **An idea was opened before the second filter** | It may be opened again, but its sentences can be the same ones. If somebody has read them, they can't test a new reason |
| **A translated text slipped through** | It makes the languages look more alike, so it hides gaps. The 60-text check of [RFC-002](002-translated-text.md) comes before we publish |

## Verification & Eval Plan
| Test | Passes when | Runs |
| :--- | :--- | :--- |
| **Small tests** | A big gap on many websites is marked. The same gap from a few lucky websites is not, and also not a gap that only one filter shows. A word that can't be counted still gives "can't tell" | Every pull request |
| **A word against itself** | On average at most 0.3 big gaps per word, with each filter | Practice run |
| **Everyday words** | On average at most 1.5 big gaps in each direction | Practice run |
| **A job we took away** | We notice at least 24 of the 34 | Practice run |

**No third exam now.** These limits leave some room around numbers we have already seen, so a pass only shows that the code does what the trial did. It is not proof with new words. The real test comes later, when two people judge the proof sentences of the hard ideas without seeing the scores (eval E). If they say no too often, this limit is not good enough either.

**What a big gap doesn't show:** why it is there, or anything about how people think.

## Step-by-Step Build Plan
Each step is one pull request, with its tests.

1. **The rule** in `comparison`: the size and the "not luck" test.
2. **The three tests** in the practice run, and the ordinary number next to each result. **We stop here and look at it together.**

**Done on 2026-12-25.** The practice run passes all three tests. "Everyday words" are there the practice pairs that the Engine gets right.

**Both filters, on 2026-12-26.** The practice run still passes all three tests. An everyday pair has fewer big gaps now, and we still notice as many missing jobs as before.

After that, the design for proof sentences. Then the first hard idea: fear or luck.
