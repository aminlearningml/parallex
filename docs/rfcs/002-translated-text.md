# RFC-002: Keep Translated Texts Out

- **Status:** Approved
- **Related ADRs:** ADR-001, ADR-002, ADR-003

## Problem & Goal
About 1 in 5 Persian web texts is probably translated ([sample](../research/persian-sample.md)). A translated text is partly English in Persian words. If we leave it in, we compare English with English, and two languages look more alike than they are.

So the Engine refuses a real run until every text it uses is marked `native` ([RFC-001](001-first-run.md#translated-text)). This design decides how a text gets that mark.

**It is done when:**
1. Every text has a mark, and we can see why it got it.
2. A native speaker has read some of the texts we keep, and few of them are translated.
3. The practice run still passes on the kept texts alone.

## Non-Goals (Out of Scope)
| Not now | Why |
| :--- | :--- |
| Finding every translated text | A good translation leaves few signs. Even a native speaker was not sure about a known one |
| Which language a text was translated from | We only need to keep it out |
| Wikipedia and literature | They need other signs, such as Wikipedia's translation tool |
| An AI model that reads every text | See [the options](#the-options) |

## Proposed Design

### The Main Idea: Keep Only What Looks Native
We don't try to find all translated texts. We turn the question around: **which texts are we fairly sure about?** Only those are used. The rest is kept apart, also when it may be fine.

We can afford this. We have used 200 blocks of about 59,000, so for every text we drop, we can read another one. It also follows a choice we already made for phrases: a wrong text in the map is worse than a missing one.

| Mark | When | Used? |
| :--- | :--- | :--- |
| `translated` | It has a clear sign, such as «مترجم:» with a name | No |
| `unchecked` | No clear sign, but it looks like the translated ones | No |
| `native` | No sign, and it doesn't look like them | **Yes** |

`native` means "looks native to our filter". It is not a proof.

### What We Tried First
A pilot on our 196,346 Persian texts, 2026-12-25:

- **Clear signs alone are not enough.** We looked for a named translator or a foreign source, such as «منبع: healthline». Only about 1 in 100 texts has one. The sample says that about 18 in 100 are translated.
- **A small program can learn from those signs.** It saw 1,660 texts with a sign and about 17,000 others, with the signs themselves hidden. Then it judged websites it had never seen:

| | It says "looks translated" |
| :--- | ---: |
| Texts with a clear sign | 62% |
| Other texts, some of them translated too | 14% |

- **It partly learns topics, not translation.** Claude read 14 of the other texts that it was most sure about. Many are about foreign news, phones and foreign books, and some look like they were written in Persian. Texts it called native are mostly local news, notices and shops.

So it is too weak to say "this is translated", but useful to say "this one is probably safe".

### How It Works
```mermaid
flowchart LR
  T[A Persian text] --> S{A clear sign?}
  S -->|yes| A[translated]
  S -->|no| P{Looks like the translated ones?}
  P -->|yes or maybe| B[unchecked]
  P -->|no| C[native]
  C --> L[learning]
```

1. **Signs.** A list of patterns in a file, each with an example, so a native speaker can check it. We look only at the first and last 300 letters. That is where a page names its translator. In the middle, it is often the translator of a book that the page talks about.
2. **The learned score.** The program learns which words and word pairs are common in texts with a sign. The name to look up is **logistic regression**. A score near 0 means "not like the translated ones". It learns only from texts that name a translator or a foreign website. News that quotes Reuters is kept out too, but it doesn't teach: the Owner pointed out that it follows the style of Persian journalism.
3. **The limit.** Only texts under a limit become `native`. We choose it so that at most 3 in 100 of the texts with a clear sign would slip through. It started at 10 in 100, went to 5 after the first check failed, and to 3 when we read more text (step 4). A text of fewer than 60 words has too little to see, so it stays `unchecked`. The labeled texts are only for the exam.
4. **Foreign publishers.** Euronews, BBC, Radio Farda and others write in many languages. Their Persian can be such a good translation that nobody can hear it. So their texts are never `native`, whatever their score. They stay `unchecked`, because many of them may be written in Persian after all. The websites are in [a list](../../apps/engine/word-lists/foreign-publishers.csv). The Owner decided this after the first check.
5. **Health texts and porn pages, in both languages.** The first check found three translated texts among the kept ones, all about health or beauty. The Owner knows why: such texts are often translated and copied from site to site. So a text where at least 1 in 50 words is a health word is left out. We do the same in English. Otherwise English would have a topic that Persian doesn't have, and a word such as *blood* would look different only because of our filter. The name to look up is **confounding**. Porn pages are left out in the same way, because they are often machine-translated spam.
6. **The reason stays with the text.** A small file, `origins/fa.parquet`, holds for each text its mark, the sign that was found, its score, and the topic if we left it out. The texts themselves don't change.

The filter is part of `corpus`, because that is where a text gets its source. It is a separate step, `parallex origin`, so we can change it without downloading again.

**English texts** get the signs only. The danger here is English inside Persian. A text translated *into* English from, for example, Spanish doesn't make English look like Persian. We mark an English text `native` when it has no sign, and say so in the run record.

### A Second Way, for Big Gaps
*Added on 2026-12-26.*

**The problem:** the filter does not drop texts by chance. Of the Persian texts, it mostly keeps official and local news. It drops many stories, thoughts and feelings, also when they are written in Persian. In English we drop almost nothing. So a gap between the languages can come from our filter, and not from the languages.

**The Owner decided:** we keep this filter, and also choose the Persian texts in a second, simple way. A big gap counts only when both show it ([RFC-004](004-how-big-a-gap.md#both-filters-must-show-it)).

| | Strict filter | Simple rule |
| :--- | :--- | :--- |
| **Leaves out** | A sign of a translation, health, porn, foreign publishers, short texts, and all that looks translated | Only a sign of a translation, health and porn |
| **Its mistake** | Drops many good texts, so it can make a gap that isn't real | Lets more translated texts in, so it can hide a gap that is real |

English has only one way, because English always had the simple rule. The personal texts have it too ([RFC-009](009-personal-writing.md)).

`parallex origin` makes both. The marks of the simple rule are in `origins/simple/fa.parquet`. There, `native` only means: no sign, and not about health or porn. So it is weaker than the `native` of the strict filter, and we never use it alone.

### The Options
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. Clear signs only** | Simple. Easy to explain | Finds very few. Most translated texts stay in | Easy |
| **B. Signs, a learned score, and keep only the safe part (proposed)** | Runs on our own computer in about a minute. Costs nothing. Every mark has a reason | Drops many good texts. Some topics get rare | Easy: the texts stay, only the mark changes |
| **C. An AI model reads every text** | May understand more than word counts | Costs money for each text. Hard to explain and to repeat. We can't check it without the same labeled texts | Easy |
| **D. A person picks trusted websites** | Very clear | Much work, and a website can hold both kinds | Easy |

**Recommendation: B.** If it fails its exam, C is next, and it takes the same exam.

### New Package
`scikit-learn`, for the learned score. It is the most used Python package for this kind of small model.

### What Can Go Wrong
| Problem | What we do |
| :--- | :--- |
| Topics such as health and technology almost disappear | This is real. In the first full run we kept about half of the words, but only about a quarter of the uses of words such as خون (blood) and حقیقت (truth). `anchor_uses.parquet` shows it for each anchor word. More blocks bring the amount back, but not the mix of topics |
| Other topics are often translated too, such as academic texts, technology and self-help | We only know this from the sample and the Owner. The stricter limit helps, and the next check shows if it is enough |
| Words lose their medical side: *heart*, *pain*, *blood* | We lose it in both languages, so the comparison stays fair. But a result about such a word must say that health texts are left out |
| The filter keeps many translated texts | The first check or the full exam fails, and we fix the filter first |
| We fit the filter to the texts we labeled | Those texts leave the exam, and new ones take their place |
| A finding only appears because of the filter | A big gap must also show with the [simple rule](#a-second-way-for-big-gaps) |

## Verification & Eval Plan
ADR-002 says that a person's labels are the exam, not the program's own opinion.

**The exam for the Owner grows over time.** It starts with 10 texts, and every new group of 10 is added to the same file.

| | Texts | What it allows |
| :--- | :--- | :--- |
| **First check, now** | 10: 8 that the filter calls `native`, and 2 that it doesn't | Building on, and the first real run. Its result says "filter checked on 10 texts" |
| **Full exam, later** | 60: 40 that it calls `native`, and 20 that it doesn't | Publishing a finding about an idea |

- The texts are mixed, and the mark is hidden.
- You see the start, the middle and the end of the page, and its address. One sentence was not enough last time.
- Answers: written in Persian, translated, or can't tell.
- A text that helped us to choose or change the filter can't be in the full exam. So if the filter changes, the exam needs new texts.

| Test | Passes when |
| :--- | :--- |
| **First check** | At most 1 of the 8 kept texts is "translated" |
| **Full exam: kept texts are clean** | At most 2 of the 40 kept texts are "translated". In the sample without a filter it was about 18 in 100, so 7 of 40 |
| **Full exam: the filter does something** | The other 20 have a larger share of "translated" than the kept 40 |
| **Practice run** | It passes its limits of RFC-001 on the `native` texts alone |
| **Small tests** | Each sign is found in a real Persian example, and not in a similar sentence about a translator's job |

**How sure can we be?** The first check only catches a very bad filter. A filter that does nothing at all would still pass it more than half of the time (56%). That is why it doesn't allow us to publish a finding. The full exam is stronger, but with 2 of 40 the real share can still be up to about 17%.

**"Can't tell" is not a pass.** We report how many there are. With more than 2 of the 8, or 10 of the 40, that check is not finished, and we show the whole page.

**Non-claims:** the mark says how a text looks to our filter. It says nothing about the writer or the quality of the text.

## Step-by-Step Build Plan
Each step is one pull request, with its tests.

1. **The signs:** the list, the `parallex origin` step, and the `translated` mark.
2. **The learned score** and the `native` mark, with a first limit.
3. **The first check:** the Owner labels 10 texts. **We stop here and look at it together.** The first try [failed, 3 of 8](../research/filter-check.md). So we changed the filter. The second try passed, 1 of 8.
4. **More blocks,** until the kept texts are as many as we have now. Then the practice run again. Done: 600 Persian blocks give 113 million `native` words, and 200 English blocks give 107 million.

After that, the Engine is ready for the first real run. The full exam comes before we publish any finding.
