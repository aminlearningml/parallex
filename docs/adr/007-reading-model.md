# ADR-007: Which AI Model Reads for Meaning and Context

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decision Owner:** You
- **Related ADRs:** ADR-003, ADR-006

*The Owner accepts this decision by merging its pull request.*

## Context
[RFC-006](../rfcs/006-ai-reader.md) wants AI specialists that check if a sentence shows a reason: one for meaning, one for context. It also says that practice decides if we need several of them. A [grammar program](006-grammar-tool.md) already does the grammar.

So we ran two practice tests with free models on the Owner's computer ([the trial](../research/ai-reader-trial.md#4-meaning-and-context)). We wrote the limits down before each one.

## Options Considered
From the harder test, 100 questions. The limits were 40 of 50 right reasons accepted, and 48 of 50 almost right ones refused.

| Option | Right accepted | Almost right refused | Pros | Cons / Risks | Reversibility |
| :--- | ---: | ---: | :--- | :--- | :--- |
| **A. One specialist, Gemma,** asked about the whole reason | 49 | 48 | The simplest. Under 1 second per sentence | Just at the limit. One model's mistakes are not caught by another | Easy |
| **B. Two votes, both Gemma** | 49 | 48 | Two separate jobs, as first planned | Twice the work, and no fewer mistakes | Easy |
| **C. Two votes, Gemma for meaning and Qwen for context** | 41 | 50 | Two different models. No wrong "yes" in this test | Loses 8 more right reasons. Two downloads | Easy |
| **D. One specialist, Qwen** | 33 | 50 | Never accepted a wrong reason | Too strict, so it doesn't pass | Easy |

Gemma with time to think accepted 49 and refused all 50, but it needs about 6 seconds per sentence. The difference with A is 2 answers, which can be chance.

## Decision
**One specialist reads for meaning and context together: Gemma 4 26B (A).**

1. **It gets one question about the whole reason,** and explains in one or two sentences before it answers. We save the explanation, but it is never proof.
2. **A second vote and a discussion are not built now.** Before the test we agreed that two votes win only if they make at least 3 mistakes fewer. They made just as many (B), or more (C).
3. **It runs on our own computer, next to the Engine's container,** because a container on a Mac can't use the graphics chip. The Engine and the model share only files or a local connection, and nothing goes online.
4. **We fix the exact file and the version of the program that runs it,** and save both with every answer.
5. **In the practice for RFC-006, step 3, we compare two small things again,** on new sentences: time to think, and a score that shows how sure the model is. With a score, an "unsure" answer would never count as proof.
6. **The exam of RFC-006 stays as it is.** This choice only says which model may take it.

**Why:** the simplest option that reached the limits. Anything bigger has to show that it helps.

## Consequences & Trade-offs
- **Good:** free, one download, and easy to explain.
- **Costs / risks accepted:**
  - A 14 GB download, and a computer with about 24 GB of memory.
  - No second model catches Gemma's mistakes. The trick sentences, the exam and two people still can.
  - Claude, an AI, wrote and checked the practice reasons. No linguist did.
- **What would make us revisit this:** it fails the exam, a better free model appears, or a new language needs another model. Then we can also try two votes with discussion again.

## Not Decided Here
- Whether Gemma may read real gaps. Only the exam decides that.
- History and society, which need published sources and their own decision.
