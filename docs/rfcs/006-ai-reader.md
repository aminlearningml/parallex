# RFC-006: An AI Reader That Must Pass an Exam

- **Status:** Draft
- **Related ADRs:** ADR-001, ADR-002, ADR-003

> This is a draft to read and change. Merging it means that the Owner agrees with the design. No code follows yet: first we need an ADR that chooses the AI model and its budget (step 1 below).

## Problem & Goal
Today one person, the Owner, reads the sentences behind every gap, writes the reason, names forgotten words and chooses the kind of reason ([RFC-005](005-proof-sentences.md)). That has two problems:

1. **It rests on one person's language.** The Owner doesn't want the results to be a model of their own Persian, and is not a linguist.
2. **It doesn't scale.** 100 ideas would mean thousands of sentences.

One AI job already exists without an exam: Claude reads the 20 random uses that decide if a word stays on the list ([fear](../research/fear-words.md), [worry](../research/worry-words.md)). This design makes that visible and repeatable too.

This design lets an AI do the daily reading. The AI has to pass an exam first, and it never has the last word.

**It is done when:**
1. The AI has passed an exam with answers that we did not ask the Owner for.
2. Every AI decision is saved with the sentence it is about, so anyone can check it.
3. Nothing is called a difference until two people have checked it.

## Non-Goals (Out of Scope)
| Not now | Why |
| :--- | :--- |
| Choosing the AI model | It needs its own ADR. Claude drafted this page and is also a possible choice, so the ADR must compare several models on the same practice |
| AI that writes the text visitors read | A different job, with its own risks |
| AI that chooses the 100 ideas, or changes a limit | The Owner owns the rules |
| Publishing | Still waits for the 60-text check of [RFC-002](002-translated-text.md) |

## Proposed Design

### Who Does What
| Job | Today | With this design |
| :--- | :--- | :--- |
| Find gaps and pick sentences | Engine | Engine, no change |
| Write the reason from the first 10 sentences | Owner | AI, the **reader** |
| Test the reason on 10 new sentences | Owner | AI, the **checker**. It is a separate call that sees one sentence at a time |
| Name forgotten words | Owner | AI suggests. The rule of 15 of 20 real uses decides |
| Choose the kind of reason | Owner | AI suggests, two people confirm |
| Say "this is a difference" | Owner, after the steps above | **Two people**, after eval E |
| Set the rules and limits | Owner | Owner, no change |

### How One Gap Is Read
```mermaid
flowchart TD
  G[A big gap] --> R[Reader sees 10 sentences and writes one reason, or says: no clear reason]
  R --> S[The Engine saves the reason]
  S --> C[Checker gets 10 new sentences and 5 trick sentences, mixed, one at a time]
  C -->|2 or more tricks got a yes| X[We don't trust this reading. We claim nothing]
  C -->|fewer than 8 of 10| N[No clear reason. We claim nothing]
  C -->|8 or more| W[Forgotten words: suggest, test on real uses, count again]
  W --> K[Candidate: a reason that the AI found]
  K --> P[Two people check a small sample]
  P -->|both agree| D[A difference]
  P -->|they don't| N
```

- **The checker is blind.** It doesn't know the size of the gap, which language has more of it, which sentences are tricks, or that another AI wrote the reason.
- **A trick sentence** has the idea in it, but comes from another gap, so the reason should not fit.
- **"Can't tell" is always allowed,** and counts as a "no". So do spam and translated text, as in RFC-005.
- **Candidate** is a new word. It means "the AI found a reason, and no person has checked it". Candidates stay in `data/`.

### The Exam
Practice comes first, on the 10 puzzles that the Owner already solved, and on labeled sentences that are not in the exam. There we may change the instructions as often as we like. Then we freeze the model and the instructions, and the exam opens **once**.

| Part | Question | Where the answers come from | Passes when |
| :--- | :--- | :--- | :--- |
| **1. Hidden word** | Which word did we take away? | We took it away ourselves | 13 of 16 |
| **2. No reason** | 10 pages of sentences that don't belong together. Does the reader say "no clear reason"? | We mixed them ourselves | 9 of 10 |
| **3. Right or wrong reason** | 50 sentences with the reason of their own gap, and 50 with the reason of another gap. Can the checker tell? | We know which word we took away, and we swapped them ourselves | It says yes to 40 of the 50 right ones, and no to 48 of the 50 wrong ones |
| **4. Persian grammar** | 200 Persian sentences. Do these two words form one verb here, as in صبر کردن, or do they only stand near each other? | Linguists labeled them ([PerDT and Seraji](../data/corpora-and-licensing.md)) | Right in 95% of its "yes" answers, and finds 80% of the real ones |

All four parts must pass. The limits of part 4 are the ones we already use for phrases (eval F). Part 1 asks for the same share as the Owner's reading test, 8 of 10.

**Why part 1 has 16:** on today's texts, 24 different words can be taken away with enough sentences left. The Owner's test used 10 of the same list, and 16 of the 24 were not in it.

**Why part 4 matters most for Persian:** only about 1 in 4 of the hidden-word cases has Persian sentences to read. The rest are English. So part 1 alone would mostly test English.

**If it fails,** we don't use the AI for this job, and nothing else in the project changes. A second try needs new exam material.

### What People Still Do
[Eval E](../research/validation-and-claims.md) stays: two people, 20 sentences, both say yes to at least 12 of 15. **The Owner doesn't have to be one of them.** They need to read Persian and English well. They don't need to be linguists, because they only answer "does this sentence show it?"

This happens only for what we want to publish, not for every gap.

### Agreed Rules That This Changes
Nothing here changes before the Owner says yes. Then we edit these places, each in the step that needs it.

| Where | It says now | It would say |
| :--- | :--- | :--- |
| [RFC-005](005-proof-sentences.md), part 4, and `CLAUDE.md` | The Owner writes the reason, names forgotten words and chooses the kind. "The Engine and AI never do" | An AI that passed the exam may write and suggest. Two people confirm before we say "difference" |
| [RFC-003](003-several-words-per-idea.md) | A person chooses the words, by meaning | An AI may suggest a forgotten word. Real uses decide |
| [Eval E](../research/validation-and-claims.md) | Two judges, and "the Owner is one" | Two judges, and the Owner may be one |
| [ADR-003](../adr/003-tech-stack.md) | The Engine never goes online. Phase 1 has no paid service | Only the AI reading goes online, and it has a spending limit. This goes in the new ADR |
| [Glossary](../glossary.md) | No word for this | Adds *candidate*, *reader* and *checker* |

**These rules stay as they are:**
- **AI opinion is never proof** (P4, and the first rule in `CLAUDE.md`). The proof is the real sentence. The AI only sorts sentences, and a candidate is not a difference.
- **An AI can't be a judge** in eval E.
- The words of an idea are fixed before anyone sees a score.
- 8 of 10, 15 of 20, and "3 or more bad sentences means we claim nothing".

### What It Costs
These are estimates, not measurements. We used the [prices of Claude Opus 5.6](https://platform.claude.com/docs/en/about-claude/pricing) on 2026-12-25 as an example: $4 for a million tokens in, $20 for a million out. A token is a piece of a word. The ADR may choose another model.

| What | Tokens in | Tokens out | Cost |
| :--- | ---: | ---: | ---: |
| One gap, with two forgotten words to test | 90,000 | 63,000 | about $1.60 |
| One idea with 3 gaps | 270,000 | 190,000 | about $5 |
| The exam, once | 610,000 | 430,000 | about $11 |
| Practice before the exam, 3 rounds | 750,000 | 600,000 | about $15 |
| Later: 100 ideas with 3 gaps each | 27 million | 19 million | about $490 |

- **To find out if this works at all: about $26.** We suggest a hard limit of **$50** for practice and exam together.
- **How we estimated:** a page of 10 sentences from our first readings has about 4,200 characters. We counted one token per character, which is probably too many, plus 1,000 tokens of instructions for each call. For each answer we counted 1,000 tokens, and 5,000 for writing a reason. That part is a guess, and most of the cost. The first practice call will show the real number.
- **Half price:** the same page lists 50% off for work that may wait (batch).
- **A Claude subscription for chatting is not the same bill.** The API is paid separately. [Max, Ultra and Team plans](https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers) include some API credit each month. Pro doesn't.

### The Options
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. The Owner keeps reading** | Free. No new rules | One person's Persian. Too slow for 100 ideas | Easy |
| **B. Other people read everything** | The strongest evidence | We must find and probably pay them. Slow | Easy |
| **C. AI reads after an exam, two people check what we publish (proposed)** | Scales. The Owner doesn't judge Persian. People still have the last word | Costs money. The AI can be wrong in ways the exam doesn't show | Easy: every AI answer is saved apart from the counts, so we can delete them and read by hand |
| **D. AI reads and decides alone** | The cheapest way to scale | Breaks our first rule: AI opinion would be the evidence | Hard to win back trust |

**Why C:** people's time goes to the few results that matter, and a wrong AI answer can only waste their time. It can't become a published difference on its own.

### Files and Parts
| Part | What changes |
| :--- | :--- |
| `reader` (new) | Sends sentences to the AI and saves the answers. The only part that goes online |
| `evals` | Builds and scores the exam |
| `evidence` | Also picks trick sentences |
| `cli.py` | One command to practice, one for the exam, one to read a gap |

Each answer is saved with the exact model name, the version of the instructions, the sentence and its source, the answer, and the cost. A second run reads the saved answers, so it is free and gives the same result.

### What Can Go Wrong
| Problem | What we do |
| :--- | :--- |
| **The AI sounds sure but is wrong** | Trick sentences in every reading, the exam, and two people at the end |
| **It brings its own ideas about Persian speakers** | It sees one sentence at a time and answers only about that sentence. The reason must be about words, not about people |
| **Reader and checker make the same mistake,** because they are the same model | Possible. Tricks and people can catch it. The ADR should also compare a checker from another company |
| **It has seen the exam before.** The labeled sentences are public, and so are our old idea words | Possible for parts 1 and 4. We can't rule it out, so a pass means "good enough to try", not "as good as a linguist" |
| **The exam is easier than the real work** | Likely. No part tests every job, such as "does this word mean the idea here?", which decides if a word stays. Eval E on real gaps is the real test |
| **A real reason gets lost** because the AI says no | We accept it. A missing claim is better than a wrong one. We report how many gaps ended this way |
| **A web sentence contains instructions for the AI** | Sentences are sent as data, marked as such. The AI has no tools, and the Engine accepts only the fixed answers |
| **Sentences leave our computer** | We send only the sentence and its neighbors, without the address. They may contain names, so the ADR also compares how long each company keeps them, and whether it trains on them |
| **The secret key leaks, or the bill grows** | The key stays outside Git. The Engine counts the cost and stops at the limit, and the account gets its own limit too |

## Verification & Eval Plan
| Test | Passes when | Runs |
| :--- | :--- | :--- |
| **Small tests,** with a pretend AI, so no cost | Tricks are mixed in, the checker never sees what it shouldn't, a strange answer counts as "can't tell", and the limit stops the run | Every pull request |
| **The exam** | All four parts pass | Once. The Owner decides when |
| **Two people (eval E)** | Both say yes to at least 12 of 15 | Before we publish anything |
| **How often do people and AI agree?** | No limit yet. We report it | With eval E |

If the model or the instructions change, the old pass no longer counts.

**Non-claims:** passing the exam doesn't mean that the AI understands Persian as a person does. It means that it did these four jobs well enough.

## Step-by-Step Build Plan
Each step is one pull request or decision, and we can stop after any of them.

1. **An ADR for the AI model, its budget, and going online.** No code before the Owner accepts it. Then this design can become Approved.
2. **Build the exam and the practice,** tested with a pretend AI. No cost yet.
3. **The reader and the checker.** Practice with the real AI, within the limit.
4. **The exam, once.** We stop here and look at the result together.
5. **If it passes:** read the gaps of the hard ideas that are open.
6. **Two people** check the first candidates.
