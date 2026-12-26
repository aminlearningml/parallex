# ADR-006: Who Judges the Grammar

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decision Owner:** You
- **Related ADRs:** ADR-003

*The Owner accepts this decision by merging its pull request.*

## Context
[RFC-006](../rfcs/006-ai-reader.md) gives the reading of sentences to a panel: grammar, meaning and context. It asks us to try free models first. We did ([the trial](../research/ai-reader-trial.md)).

On the grammar question, no chat model reached our limits: 95% of the "yes" answers right, and 80% found. The best one had 87% right.

What matters here:
- **There is no budget.** Only free tools on our own computer.
- **It must work for languages that the Owner can't read.**
- **The same sentence must always get the same answer,** so that others can repeat our results.

## Options Considered
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. A chat model** (Gemma 4, 26B) | One tool for grammar, meaning and context | 87% right, so it doesn't pass. 11 seconds per sentence. A 14 GB download | Easy |
| **B. Two chat models that must agree** (Gemma and Qwen) | 97% right | Finds only 56%, so it doesn't pass. In our test the second model caught no mistake | Easy |
| **C. A program made for grammar** (Stanza) | 97% to 99% right and 97% to 99% found, in clear cases. Under a minute for 1,455 sentences. Has models for many languages | A big package (PyTorch). Knows nothing about meaning. On web texts, two models had to agree to pass | Easy: its answers are saved apart from the counts |
| **D. The strict cards of [RFC-008](../rfcs/008-phrases.md)** | 96% right. Very fast. Anyone can read why | Only for verbs we wrote a card for. The panel must judge any two words | Easy |

## Decision
**Stanza (C) judges the grammar for the panel. Chat models no longer do.**

1. **It gives a fact, not a vote.** For example: "here, دوست and داشتن are one verb". Meaning and context get this fact with the sentence, and they vote.
2. **It runs in its own container, next to the Engine.** The Engine gets no new package. The two share only files, as in [ADR-003](../adr/003-tech-stack.md).
3. **The cards of RFC-008 stay** for counting millions of words, because they are fast and easy to check. Stanza reads only the few sentences behind a gap.
4. **We fix its version** and save it with every answer.
5. **Two models must agree.** One learned from the sentences of PerDT, the other from Seraji. *Added on 2026-12-26, because one model alone just failed the check on web texts (95 of 100, where 96 were needed).*
6. **Only a "yes" counts** (the Owner, 2026-12-26). It means "these two words belong together". Without a "yes" we know nothing, and the readers get no hint. So a missed verb can't become a wrong fact. We still report how much is found.
7. **The check on web texts:** at least 96 of 100 "yes" answers right. *Passed on 2026-12-26 with 97 ([results](../research/ai-reader-trial.md#two-programs-that-must-agree)).* If the setup changes, it needs a new check.
8. **Every new language needs its own test,** with the same limit, on web texts and on labeled sentences that the program has not learned from. If there is no model, or it fails, the language has no grammar specialist and we don't add it yet.

**Why:** grammar has answers that linguists have already written down. A tool that learned only this does it better, faster and in the same way every time.

## Consequences & Trade-offs
- **Good:** one of the three jobs of the panel now has a tool that passed, for free.
- **Good:** no part of the grammar depends on the Persian of the Owner.
- **Costs / risks accepted:**
  - One more container, with a download of about 500 MB for the Persian models, plus PyTorch.
  - It learned from edited text, and only an AI has read the web test. No linguist checked it.
- **What would make us revisit this:** people who know Persian find many wrong "yes" answers, or a language we want has no model.

## Not Decided Here
- **Which chat models judge meaning and context.** Gemma 4 26B did best so far, with 8 of 10 puzzles. But we tested only a few puzzles, so this needs more practice and its own decision. *Decided later in [ADR-007](007-reading-model.md).*
- Whether chat models are good enough for those jobs at all.
