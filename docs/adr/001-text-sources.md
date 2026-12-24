# ADR-001: Which Texts We Compare

- **Status:** Proposed
- **Date:** 2026-12-24
- **Decision Owner:** You
- **Related ADRs:** none

## Context
Parallex compares how Persian (`fa`) and English (`en`) texts use the same idea. If the Persian text was translated from English, we would compare English with English.

We need, for each language:
- **Native text** (P3), or a way to tag translated text and keep it apart.
- **Two corpora**, because a real difference should survive when we switch the text source.
- **Older text too**, because the meaning and use of a word can change over time.
- **Provenance** (P2): every proof sentence leads back to its page and license.

### What we found
We checked 100 random Persian texts from FineWeb2. Details and limits: [Persian sample](../research/persian-sample.md).

- **Translated text is a real part, not most of it.** 6 of 100 are clearly translated and 12 more look translated. For 15 we can't tell.
- **It is not spread evenly.** It gathers in health, beauty, technology and self-help pages. That matters, because we would also expect feeling words there.
- **FineWeb2 does not keep Persian sentences exactly.** Persian uses an invisible "half-space" inside words (`می‌کند`). It is missing in all 100 texts (`میکند`), but present in 69 of the 77 original pages we could open. So a sentence from FineWeb2 is not an exact copy, and a proof sentence must be one.

## Options Considered
The first corpus is the web in every option, because only the web is large enough. Options A to D differ in the **second** corpus. Option E adds a **third** one.

| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. Web + Wikipedia** | Clear licenses. Both languages. Every text has a page address. Wikipedia marks edits made with its translation tool | Wikipedia is an encyclopedia, so it probably says little about feelings. Many Persian articles may be translated by hand, without a mark | Easy |
| **B. Web + Persian blogs (hmBlogs)** | Personal, everyday language, rich in feelings. Keeps the half-space | **We found no license, and the texts have no page address**, so it breaks P2 today. We have no matching English blogs yet | Easy before we publish, hard after |
| **C. Web + a second web collection (HPLT)** | Very large. Both languages. CC0 for the packaging | Partly made from the same source (Common Crawl), so it is not a truly different test | Easy |
| **D. Web + Persian poems (Ganjoor)** | Almost all native | Mostly classical poetry. Compared with modern English, we would measure time and style, not language | Easy |
| **E. Option A + literature** (Ganjoor and Project Gutenberg) | Shows how a word changed over time. Rich in feelings. Kept apart, so it can't mix old and new use | More work. Persian here is mostly poetry and spans about 1,100 years, while English is mostly newer prose. Rights must be checked for each work | Easy |

## Decision
**Proposed: option E.** The Owner asked for literature, because the meaning and use of a word can change.

1. **Main corpus:** FineWeb2 (`fas_Arab`) for Persian and FineWeb for English. They come from the same source and the same makers, so the two sides are as alike as we can get.
2. **Second corpus:** Persian and English Wikipedia. We remove Wikipedia pages from the main corpus, so the two don't overlap.
3. **Third corpus, literature:** [Ganjoor](https://ganjoor.net/) for Persian and [Project Gutenberg](https://www.gutenberg.org/) for English, public domain works only.
   - Every text is tagged with its century and with poetry or prose.
   - Its main job is to compare a language **with itself**: old Persian with today's Persian, older English with today's English.
   - We compare Persian with English literature only for the same period and the same kind of text.
   - It never counts as the second source that confirms a difference in today's language.
   - We add it after the first 10 ideas work with the web and Wikipedia.
4. **Translated text is tagged and kept apart** before we learn from the text. How we detect it belongs to ADR-002, but it can't use only how a sentence sounds: a native speaker was not sure about a known translation.
5. **Proof sentences from the web come from the original page** in Common Crawl, not from FineWeb2's changed copy. Every FineWeb2 text records its page address and crawl file, so we can find it.
6. **Show little, and always link.** We show single sentences with their page address, never whole pages.

**Why E:** the web and Wikipedia have clear licenses, a page address for every text and both languages. Literature adds what they can't show: where today's meaning came from. Blogs would be the better test for feelings, so we could ask the hmBlogs authors for a license. If they agree, blogs can become a fourth corpus in a new ADR.

## Consequences & Trade-offs
- **Good:** we can say "this meaning is old" or "this meaning is new" with real sentences.
- **Good:** every proof sentence can be traced, and we know the size of the translation problem before we build.
- **Costs / risks accepted:**
  - The second corpus is a weak test for feelings. If a feeling word is rare in Wikipedia, we say "not tested", not "confirmed".
  - Poetry uses words in special ways, so an old meaning in a poem may not be how people spoke.
  - Ganjoor says its texts are [not always free of copyright](https://ganjoor.net/faq), and that we must check. A modern editor can hold rights to an edition of an old work.
  - Project Gutenberg also has books translated into English. We tag them and keep them apart.
  - Some translated text will stay in. Good human translations leave few signs.
  - The licenses cover the collections, not the copyright of each web page. Showing short quotes needs a legal check before the first Release.
  - `fa` text also includes Dari, the Persian of Afghanistan (at least 1 of 100 texts), so we say "Persian texts in this corpus", never "Iranians".
- **What would make us revisit this:** a native speaker's judgement that differs a lot from ours, a license for hmBlogs, or a filter that can't find translated text well enough.

## Not Decided Here
- The list of about 100 ideas. It needs its own step, after we know which words are common enough in both corpora.
- The method (ADR-002) and the tools (ADR-003).
