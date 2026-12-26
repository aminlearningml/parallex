# ADR-005: Where We Get Everyday Language

- **Status:** Proposed
- **Date:** 2026-12-26
- **Decision Owner:** You
- **Related ADRs:** ADR-001, ADR-002

## Context
Most of our texts are news, articles and shops. People talk about fear, love or luck in another way with friends. The Owner wants films, series, blogs and forums too, because they are closer to daily life.

Three findings decide what each source can do. Numbers and limits: [everyday language check](../research/everyday-language.md).

- **The Engine needs about 20 million words** to see most words clearly. With 2 million it sees only about 1 in 5.
- **Films and series are too small, and we can't trace them.** The Persian set has 2.2 million words, and we can't tell which film a line comes from. Our rules P1 and P2 need that.
- **Personal blogs and forums are already in our web collections.** They are about 1 in 100 words. A simple rule finds them, and every text has its page address.

## Options Considered
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. Films and series as a full corpus** | Real spoken style | Too small. No film names. Unclear rights | Easy before we publish |
| **B. Personal blogs and forums only** | Large enough. Page addresses. Same collections in both languages | Writing, not talk. Many posts are years old | Easy |
| **C. Both, each with its own job (proposed)** | Blogs give the numbers, films let us look at real talk | Two things to build and explain | Easy |
| **D. X, Telegram, Bluesky** | How people write today | X costs money, Telegram forbids it, Bluesky has almost no Persian | Hard: a post we have shown can't be taken back |

## Decision
**Option C.** The Owner chose to do both together. The jobs below are Claude's proposal.

1. **Personal writing** becomes its own corpus in both languages: blogs and forums from FineWeb2 and FineWeb where people write about themselves.
   - We compare Persian personal writing with English personal writing, never with news.
   - The filter for translated texts ([RFC-002](../rfcs/002-translated-text.md)) runs on it too.
   - It has its own numbers. We never mix them with the main corpus.
2. **Film and TV talk** is only for looking. We can ask: "is this use also there when people talk?" The answer is **seen** or **not seen**.
   - "Not seen" never means "people don't say it". The set is small, and films are censored.
   - A film line is never a proof sentence, and it never makes a difference count.
3. **Neither one is the second source.** Personal writing comes from the same collections as our main corpus, so it is not an independent test. That stays Wikipedia's job.
4. **Everything stays on the Owner's computer.** No film text goes into Git or onto a public page.
5. **X, Telegram and Bluesky stay out.**

**Why C:** only personal writing is large enough and traceable, and only films have real talk. Each does the part it can do.

## Consequences & Trade-offs
- **Good:** we can see if a result from the web also holds when people write about their own lives.
- **Good:** no new kind of source for the numbers, and no new cost.
- **Costs / risks accepted:**
  - We must read many more blocks: at least about 3,500 for Persian and 5,500 for English, and more after the filter for translated texts. We keep only the personal texts.
  - The rule finds texts that say "I" a lot. It lets in some stories and technical questions, and misses quiet personal texts.
  - The two sides can have other topics. Many English texts we read were about hobbies and technology. That can look like a language difference.
  - The uploaders of the film sets marked them as free to use, but they probably don't own the films. Counting them on our own computer is a risk the Owner accepts or refuses here.
- **What would make us revisit this:** a film set with film names and clear rights, or a native speaker who finds that many "personal" texts are not personal.

## Not Decided Here
- How we build it. That is a new RFC, with an exam for the rule that picks personal texts.
- If a public page may show a sentence from a personal blog with its address. It can point to a private person, so we decide it before the first Release.
