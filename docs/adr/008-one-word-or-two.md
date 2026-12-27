# ADR-008: Who Settles "One Word or Two"

- **Status:** Accepted
- **Date:** 2026-12-27
- **Decision Owner:** You
- **Related ADRs:** ADR-001, ADR-002, ADR-006

*The Owner accepts this decision by merging its pull request.*

## Context
شیربرنج is a food, not a kind of شیر (milk). But when a text writes it with a space, شیر برنج, the Engine counts شیر there. We call this a **combined word**: two parts that together are one word.

Somebody or something must say when two parts are one word. What matters here:
- **Not the Owner.** Speaking Persian is not the same as knowing its grammar rules, and the Owner should never judge the language.
- **It must be free,** and work for languages that the Owner can't read.
- **Our main Persian texts lost the half-space** ([sample](../research/persian-sample.md)), so they can't show how the writer joined a word.

It looks small for now. In a sample of our web texts, at most 1.3% of the uses of a word from our six hard ideas belong to a combined word with another meaning. The exception is هراس, with 5%. For some everyday words it is much more: about 18% for پنج, because of پنج شنبه (Thursday), in a rough count on blogs.

## Options Considered
Numbers from [our trial](../research/combined-words-trial.md), on two sets of sentences labeled by linguists (PerDT / Seraji).

| Option | Combined words found | Separate pairs called combined | Pros | Cons / Risks | Reversibility |
| :--- | ---: | ---: | :--- | :--- | :--- |
| **A. The grammar program** ([ADR-006](006-grammar-tool.md)) | Not tested | Not tested | We already have it | The sentences it learned from hardly label combined nouns. They only help with verbs | Easy |
| **B. A dictionary** (Wiktionary) | 42% / 37% | 3.2% / 3.8% | People wrote it, and anyone can look it up | Misses more than half | Easy |
| **C. Spelling in Persian Wikipedia** | 69% / 56% | 0.1% / 0.5% | Rarely wrong. Shows how people write | Knows nothing about rare words | Easy |
| **D. B or C, and "unclear" as a third answer** | 77% / 61% | 3.3% / 4.2% | Finds the most. An unclear word can't become a false result | Two sources to keep. Sometimes we count twice | Easy |

## Decision
**Published sources settle it (D). No person and no AI model does.**

1. **One word:** Wiktionary (English or Persian edition) has an entry for the two parts together, **or** Persian Wikipedia mostly writes them joined or with a half-space. Then the parts don't count on their own.
2. **Two words:** Wiktionary has no entry, **and** Wikipedia clearly writes them with a space.
3. **Unclear:** everything else, such as a pair that Wikipedia hardly uses. The Engine counts both ways. If the result changes, our answer is "can't tell".
4. **Verbs stay as they are.** Phrases such as دوست داشتن have their cards ([RFC-008](../rfcs/008-phrases.md)), and the grammar program judges verbs in the sentences behind a gap.
5. **We take only spelling and entries from these sources.** They are never proof of a difference.
6. **We fix the version** of both sources, and save which one decided for each word.
7. **It needs a real test before we use it,** with limits written down first. The limits in the trial were a first try.
8. **Every new language needs its own test** against sentences labeled by linguists.

**Why:** even linguists don't always agree. One labeled set mostly writes تخم مرغ (egg) as one word, the other as two. So no source can always be right, and we need an honest answer for the unclear cases.

## Consequences & Trade-offs
- **Good:** nobody judges grammar by feeling, and everyone can check why we decided something.
- **Costs / risks accepted:**
  - **"Unclear" will be common.** In the trial it was the answer for 58% to 66% of the pairs that are really two words, mostly because Wikipedia hardly uses them. The design must show that we can still answer enough.
  - Of the combined words, 16% to 22% came out as unclear, and 7% to 17% wrongly as two words.
  - A dictionary also lists pairs such as شیر گاو (cow's milk), where شیر is still milk. We lose those uses.
  - شیر برنج itself came out as unclear in the trial.
  - Volunteers write both sources, and they make mistakes.
- **What would make us revisit this:** it fails its test, "unclear" comes up so often that we can't answer much, or a better free source appears.

## Not Decided Here
- How the Engine does this, for which words, and the exact limits. That needs a design (RFC) first. **Nothing in the counting changes with this decision.**
- Old results. We don't count them again because of this.
