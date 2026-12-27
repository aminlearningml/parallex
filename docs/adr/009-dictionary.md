# ADR-009: Which Dictionary Lists the Meanings

- **Status:** Accepted
- **Date:** 2026-12-27
- **Decision Owner:** You
- **Related ADRs:** ADR-001, ADR-003, ADR-007, ADR-008

*The Owner accepts this decision by merging its pull request.*

## Context
The first AI reader [failed its exam](../research/real-runs.md#exam-the-ai-reader-2026-12-26). It had to invent a reason in its own words. The second try ([RFC-012](../rfcs/012-dictionary-reader.md)) asks for less: a dictionary lists the meanings of a word, and the AI only picks one.

So we need a dictionary that has Persian and English words, connects the two languages, is free, and works for other languages later.

In a [small test](../research/ai-reader-trial.md#6-picking-a-meaning-from-a-dictionary), a free model picked the right meaning from Wiktionary in 138 of 150 English and 137 of 150 Persian sentences.

## Options Considered
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. English Wiktionary** | Free, also for products. Explains Persian words in English, so the Owner can follow it in any language. Many languages in one file. Has example sentences | Written by volunteers. Splits some meanings very finely and misses others | Easy: one file, read by one part of the Engine |
| **B. FarsNet,** a Persian word network | Made by linguists for Persian | The only terms we found are [from 2013](https://listserv.linguistlist.org/pipermail/corpora/2013-March/021883.html) and allow research only. We read only a search summary of them. Helps for one language | Medium |
| **C. The AI lists the meanings itself** | Nothing to download | The AI's opinion would become our source. Nobody can check it | Hard to win back trust |
| **D. A person writes the lists** | Clear and short lists | Rests on one person's language, and doesn't grow to 100 ideas | Easy |

## Decision
**English Wiktionary (A), one fixed copy.**

1. **The copy** is the official one of 2026-12-01: `enwiktionary-20261201-pages-articles-multistream.xml.bz2`, 2.0 GB, SHA-1 `ec882a459bacad8369a244245976e0121aa68385`, from [dumps.wikimedia.org](https://dumps.wikimedia.org/enwiktionary/). Old copies disappear there after some months, so we keep ours.
2. **It only lists meanings.** It is not a corpus. Its example sentences may test the reader, but they are never proof sentences and are never counted.
3. **A missing word or meaning means "can't tell",** never a guess. We don't fill the hole by hand for one gap.
4. **The license** is [CC BY-SA 4.0](https://dumps.wikimedia.org/legal.html). If we publish a meaning, we name Wiktionary, link to the word's page, and share that part under the same license.
5. **The file and everything made from it stay in `data/`,** not in Git.
6. **[ADR-008](008-one-word-or-two.md) also uses Wiktionary,** for spelling only. Both should read the same copy of the English edition.
7. **A newer copy is a new version.** The reader then practises again before we use it.

**Why:** it is the only option that is free, can be checked by anyone, and doesn't depend on the Owner's Persian.

## Consequences & Trade-offs
- **Good:** the meanings come from many editors, not from us or from an AI.
- **Good:** it has 91 of the 97 single words on our list of ideas today, and all words of the four gaps that wait for a reader.
- **Costs / risks accepted:**
  - One more download of 2.0 GB, once.
  - Persian is thinner: about 17,800 entries, and about 5,600 of them have more than one meaning.
  - Some links between the languages are missing. For example, *seat* has no کرسی.
  - The AI has probably read Wiktionary before, so tests with its examples can look too good.
- **What would make us revisit this:** too many "can't tell" answers because a meaning is missing, or a better free dictionary for Persian.

## Not Decided Here
- How the reader works and which exam it must pass. That is [RFC-012](../rfcs/012-dictionary-reader.md).
