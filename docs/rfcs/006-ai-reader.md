# RFC-006: AI Readers That Must Pass an Exam

- **Status:** Approved
- **Related ADRs:** ADR-001, ADR-002, ADR-003, ADR-006, ADR-007

> The Owner agreed with this design by merging it. The free tools are chosen, and the questions and the marking are built (steps 1 and 2 below).
>
> **Changed on 2026-12-26,** after the [trial](../research/ai-reader-trial.md): a grammar program does the grammar, not a chat model ([ADR-006](../adr/006-grammar-tool.md)). **One specialist, Gemma, does meaning and context together** ([ADR-007](../adr/007-reading-model.md)), because a second vote did not help in practice. Below, "the panel" means these two.
>
> **The exam failed on 2026-12-26.** No AI reader judges a gap for now ([result](../research/real-runs.md#exam-the-ai-reader-2026-12-26)). **The next try is [RFC-012](012-dictionary-reader.md).** It replaces the reader and the exam on this page.

## Problem & Goal
Today one person, the Owner, reads the sentences behind every gap, writes the reason, names forgotten words and chooses the kind of reason ([RFC-005](005-proof-sentences.md)). That has three problems:

1. **It rests on one person's language.** The Owner is not a linguist, and doesn't want to influence the results.
2. **It stops at Persian and English.** The Owner may not even be able to read the next language.
3. **It doesn't scale.** 100 ideas would mean thousands of sentences.

One AI job already exists without an exam: Claude reads the 20 random uses that decide if a word stays on the list ([fear](../research/fear-words.md), [worry](../research/worry-words.md)). This design makes that visible and repeatable too.

This design gives the daily reading to a small **panel** of AI specialists. The panel has to pass an exam in each language, and it never has the last word.

**It is done when:**
1. The panel has passed an exam with answers that did not come from the Owner.
2. Every AI vote is saved with the sentence it is about, so anyone can check it.
3. Nothing is called a difference until two people, not the Owner, have checked it.
4. No step needs the Owner to read or judge a language.
5. It costs no money.

## Non-Goals (Out of Scope)
| Not now | Why |
| :--- | :--- |
| Choosing the AI models | It needs its own ADR, which compares several free models on the same practice |
| Paid AI services | There is no budget. This page works without them |
| AI that writes the text visitors read | A different job, with its own risks |
| A third language | It belongs to Stage 2 ([roadmap](../00-roadmap.md)). But nothing here may depend on Persian, so the page says what a new language needs |
| AI that chooses the 100 ideas, or changes a limit | The Owner owns the rules |
| Publishing | Still waits for the 60-text check of [RFC-002](002-translated-text.md) |

## Proposed Design

### Who Does What
| Job | Today | With this design |
| :--- | :--- | :--- |
| Find gaps and pick sentences | Engine | Engine, no change |
| Write the reason from the first 10 sentences | Owner | AI, the **reader** |
| Test the reason on 10 new sentences | Owner | The **panel**: specialists for grammar, meaning and context |
| Name forgotten words | Owner | AI suggests. The rule of 15 of 20 real uses decides |
| Choose the kind of reason | Owner | The panel suggests, two people confirm |
| Add history and society | Nobody | A **background** specialist, only from published scholars' work |
| Say "this is a difference" | Owner, after the steps above | **Two people** who know both languages, after eval E |
| Set the rules and limits | Owner | Owner, no change |

### How One Gap Is Read
```mermaid
flowchart TD
  G[A big gap] --> R[Reader sees 10 sentences and writes one reason, or says: no clear reason]
  R --> S[The Engine saves the reason]
  S --> C[The panel gets 10 new sentences and 5 trick sentences, mixed, one at a time]
  C -->|2 or more tricks got a yes| X[We don't trust this reading. We claim nothing]
  C -->|fewer than 8 of 10| N[No clear reason. We claim nothing]
  C -->|8 or more| W[Forgotten words: suggest, test on real uses, count again]
  W --> K[Candidate: a reason that the AI found]
  K --> B[Background: what have scholars published about this?]
  B --> P[Two people check a small sample]
  P -->|both agree| D[A difference]
  P -->|they don't| N
```

- **The panel is blind.** It doesn't know the size of the gap, which language has more of it, which sentences are tricks, or that another AI wrote the reason.
- **A trick sentence** has the idea in it, but comes from another gap, so the reason should not fit.
- **"Can't tell" is always allowed,** and counts as a "no". So do spam and translated text, as in RFC-005.
- **Candidate** is a new word. It means "the AI found a reason, and no person has checked it". Candidates stay in `data/`.

### The Panel
Each specialist gets the same sentence, with the ones before and after it, and its own question. Grammar goes first.

| Specialist | Its question |
| :--- | :--- |
| **Grammar,** a program and not a chat model | How do the two words belong together? One verb, or only close to each other? |
| **Meaning** | Which meaning does the word have here? Is it a name or a fixed expression? |
| **Context** | What is the text about? Is it an advert, spam, or does it sound translated? |

Grammar gives a fact and doesn't vote. It speaks only when it is sure that two words belong together. The meaning and context specialist sees that fact, and then answers: does this sentence show the reason? Yes, no, or can't tell.

**One specialist does both jobs** ([ADR-007](../adr/007-reading-model.md)). We first planned two votes, and we keep that plan here, in case the exam or a new language shows that one is not enough:

1. **They vote alone first.** We save these votes. They never change.
2. **They discuss only when they disagree,** for one round. Each one sees the vote and argument of the other, and votes again. We save that too.
3. **A "yes" needs both.** Otherwise it is "can't tell".

**Why not let them discuss everything?** AI models tend to agree with the majority, even when they were right before. In [one study](https://arxiv.org/pdf/2310.01798), discussing did worse than simply voting, for the same number of answers. In [another](https://arxiv.org/html/2605.00914), with small copies of one model, it used 2 to 3 times more tokens and was not better.

**Why different models?** A name such as "grammar expert" doesn't give a model new knowledge. A panel of models from different companies [did better than one big judge](https://arxiv.org/html/2404.18796v2) in one study. But models also make the same mistakes: [another study](https://arxiv.org/pdf/2605.29800) counted nine judges as worth about two. So two votes are not two independent people.

We read only summaries of these studies, and none of them is about Persian. **So our own practice decides:** we compare one specialist alone, two votes, and two votes with discussion. We keep the simplest one, unless a bigger one makes clearly fewer mistakes. *Result on 2026-12-26: one specialist made 3 mistakes in 100 questions, and two votes made 3 or more. We did not try discussion.*

### History, Society and Scholars' Work
This is the right place for scholars, but also the place where an AI most easily invents a nice story about a people. So the background specialist has strict rules:

1. **It comes last,** after the reason passed on real sentences. It can explain a candidate. It can never create or save one.
2. **It doesn't vote.**
3. **Every statement needs a published source,** with the exact quote and where it stands. The Engine checks that the source exists and that the quote is really in it. AI models are known to invent sources.
4. **No source found?** Then we write "we found nothing", and that is fine.
5. **If scholars disagree** with our candidate or with each other, we show that.
6. **It never says that language or history *causes* a way of thinking.** The origin of a word is never proof (P10).

Which collections of papers we may search, and with which license, is a data source, so it needs its own ADR. The panel can work before that.

### When We Add a Language That the Owner Can't Read
A language gets a **check-in** before we show any result for it. If one line is missing, we don't add the language yet.

| It needs | Where it comes from |
| :--- | :--- |
| Enough native text, with a license | An ADR, as for Persian |
| Word pairs that connect it to the others | Dictionaries, checked by two people who know the language |
| Sentences that linguists have labeled | For example [Universal Dependencies](https://universaldependencies.org/), which had 186 languages in version 2.17. The license and size differ per language |
| A passed exam **in that language** | Passing in Persian says nothing about, for example, Turkish |
| Two people who know the language | For what we publish. Not for the daily reading |

The Owner sees results in English. A translated sentence is only there to help the reader, and it is marked as a translation. The proof is always the original sentence.

### How the Owner Stays Out of the Results
- The Owner sets the rules and limits **before** a run, and they are in Git with a date.
- The Owner can stop a run, but can't change a vote, a reason or a sentence.
- The Owner is not one of the two people in eval E.

### The Exam
Practice comes first, on the 10 puzzles that the Owner already solved, and on labeled sentences that are not in the exam. There we may change the instructions as often as we like. Then we freeze the models, the instructions and the kind of panel, and the exam opens **once**.

| Part | Question | Where the answers come from | Passes when |
| :--- | :--- | :--- | :--- |
| **1. Hidden word** | Which word did we take away? | We took it away ourselves | 13 of 16 |
| **2. No reason** | 10 pages of sentences that don't belong together. Does the reader say "no clear reason"? | We mixed them ourselves | 9 of 10 |
| **3. Right or wrong reason** | 50 sentences with the reason of their own gap, and 50 with the reason of another gap. Can the panel tell? | We know which word we took away, and we swapped them ourselves | It says yes to 40 of the 50 right ones, and no to 48 of the 50 wrong ones |
| **3b. The other meaning.** *Added on 2026-12-26* | 50 sentences with the other meaning of the same word, such as *cabinet* as ministers in a sentence about a kitchen. Does the reader refuse it? | The two words of each idea are on our list. The Engine swaps them | It says no to 45 of the 50 |
| **4. Persian grammar** | 200 Persian sentences. Do these two words form one verb here, as in صبر کردن, or do they only stand near each other? | Linguists labeled them ([PerDT and Seraji](../data/corpora-and-licensing.md)) | Right in 95% of its "yes" answers, and finds 80% of the real ones. **The grammar program did this in the [trial](../research/ai-reader-trial.md),** on 2,055 sentences it had not learned from. On web texts, two grammar programs that must agree had 97 of 100 right. Only their "yes" counts |

All parts must pass. The limits of part 4 are the ones we already use for phrases (eval F). Part 1 asks for the same share as the Owner's reading test, 8 of 10.

**Why part 3b** (the Owner, 2026-12-26): the wrong reasons of part 3 are about a different word, so they are easy to refuse. An almost right reason is the mistake that matters most.
- **Why 45 and not 48:** on 43 sentences of practice words, Claude found 1 or 2 where the other meaning was the true one. So even a perfect reader would lose a few.
- **Six ideas are left out,** because their two meanings are too close, such as *training* and *education*. We chose them from the words alone, without reading sentences of the exam ([list](../../apps/engine/word-lists/close-meanings.csv)).
- **What it doesn't test:** a reason with the right meaning, but an almost right topic. Only the [practice](../research/ai-reader-trial.md#4-meaning-and-context) tested that.

**Words with a third meaning get no "right reason"** (the Owner, 2026-12-26, after two failed practices). Part 3 takes a sentence with حقوق and says "it means *rights* here". We know which word we took away, but not what each sentence says. In the last practice, the sentence was often about salary, law or customs duty. So our label was wrong, and a good reader would lose.
- **Six words are left out of the right reasons:** *bill*, *state*, *party*, حقوق, نسخه and روشن. A dictionary gives each of them a third common meaning. We looked up all 23 candidates and chose from the words alone, without reading sentences of the exam ([list](../../apps/engine/word-lists/third-meanings.csv)).
- **They stay in the other parts.** There, the answer is still right when a sentence has the third meaning.
- **The limits stay the same,** and we changed no label after a run. Some wrong labels will be left, and the limit of 40 of 50 leaves room for a few.

**The reader sees real uses** (added on 2026-12-26, after the first two practices). With each reason, it gets 8 real sentences with the word that the reason names, picked by chance from our native texts. In practice, the model believed that کابینه (ministers) is also a kitchen cabinet, and better instructions did not change that. So it must look at how native speakers use the word, and not trust its memory. The exam does the same. Its limits stay the same.

**The reader reads each sentence in two ways** (added on 2026-12-26). It took the most common meaning of a word too quickly, and then said yes too easily. Now it answers the same question twice, and only two yeses count as a yes:
1. **List first:** it writes down the very different things that the word can mean, copies the words around it that show which one it is, and only then decides.
2. **Translate:** it translates the sentence. A wrong meaning gives a strange translation.

*The price:* each sentence takes about twice as long, and the reader refuses a few more right reasons. We prefer that, because a wrong sentence does more harm than a missing one. We tried several other ways to ask, and none was better on every part. We took these instructions as they were, and changed nothing after they passed.

**We count, not the reader.** On a page it says for each sentence what the word means there, or that the word is not there. If more than 4 of the 10 don't have the word, our code makes it "no clear reason". So part 2 mostly tests if the reader sees that a sentence does not belong. If the meanings fit together is tested later, by the 10 new sentences of a real gap.

**Every practice gets new sentences.** We improve the instructions with the mistakes of the last practice, so only sentences that the reader has not seen can show that they work. The words are the same ten each time. The exam has other words.

**Why part 1 has 16:** on today's texts, 24 different words can be taken away with enough sentences left. The Owner's test used 10 of the same list, and 16 of the 24 were not in it. *When we built it on 2026-12-26, exactly 16 had the 20 sentences that the exam needs, so there is no spare.*

**Why part 4 matters most for Persian:** only about 1 in 4 of the hidden-word cases has Persian sentences to read. The rest are English. So part 1 alone would mostly test English. We report the score of each language apart.

**No part tests history or society.** There, only the check of quotes and sources protects us, and the two people.

**If it fails,** we don't use the panel for this job, and nothing else in the project changes. A second try needs new exam material.

### What People Still Do
[Eval E](../research/validation-and-claims.md) stays: two people, 20 sentences, both say yes to at least 12 of 15. **The Owner is not one of them.** They need to read Persian and English well. They don't need to be linguists, because they only answer "does this sentence show it?"

This happens only for what we want to publish, not for every gap. **Finding these people is the one thing AI can't do for us,** so it is better to start looking early.

### Agreed Rules That This Changes
Nothing here changes before the Owner says yes. Then we edit these places, each in the step that needs it.

| Where | It says now | It would say |
| :--- | :--- | :--- |
| [RFC-005](005-proof-sentences.md), part 4, and `CLAUDE.md` | The Owner writes the reason, names forgotten words and chooses the kind. "The Engine and AI never do" | A panel that passed the exam may write and suggest. Two people confirm before we say "difference" |
| [RFC-003](003-several-words-per-idea.md) | A person chooses the words, by meaning | An AI may suggest a forgotten word. Real uses decide |
| [Eval E](../research/validation-and-claims.md) | Two judges, and "the Owner is one" | Two judges, and the Owner is not one |
| [ADR-003](../adr/003-tech-stack.md) | No AI model in Phase 1. Everything runs in one container | Free AI models on our own computer. On a Mac, [a container can't use the graphics chip](https://www.docker.com/blog/docker-model-runner-vllm-metal-macos/), so the model may have to run next to it. This goes in the new ADR |
| [Glossary](../glossary.md) | No word for this | Adds *candidate*, *reader*, *panel* and *background* |

**These rules stay as they are:**
- **The Engine never goes online, and Phase 1 has no paid service** (ADR-003).
- **AI opinion is never proof** (P4, and the first rule in `CLAUDE.md`). The proof is the real sentence. The AI only sorts sentences, and a candidate is not a difference.
- **An AI can't be a judge** in eval E.
- The words of an idea are fixed before anyone sees a score.
- 8 of 10, 15 of 20, and "3 or more bad sentences means we claim nothing".

### It Must Be Free
**There is no budget for this app** (the Owner, 2026-12-25). So the panel uses only models that anyone may download and run on their own computer. We pay with time and disk space, not with money.

These are examples to try, not a choice. All of them allow free use, also in products (Apache 2.0).

| Model | From | Download | What its makers say about languages |
| :--- | :--- | ---: | :--- |
| [Gemma 4 12B](https://huggingface.co/google/gemma-4-12B-it) | Google | 7.0 GB | Trained on more than 140 |
| [Qwen3.5 9B](https://huggingface.co/Qwen/Qwen3.5-9B) | Alibaba | 5.7 GB | 201 languages and dialects |
| [Ministral 3 8B](https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512) | Mistral | 5.2 GB | "Dozens" of languages. We don't know if Persian is one |

They run one after the other, so the computer needs memory for only one at a time.

**What we gain besides money:** no sentence leaves the computer, there is no secret key, and a downloaded model never changes. So the same run can be repeated years later.

**What we lose:**
- **They are weaker.** Small models know less Persian than the big paid ones, and probably even less of a language with little text online. The exam tells us if they are good enough. We don't make the exam easier for them.
- **They are slower.** One gap means about 200 short questions. That may take from minutes to hours, depending on the computer. We measure it in the trial.

**If no free panel passes,** we claim nothing, and wait for better free models. They improve quickly, and the exam stays closed until practice looks good. Paying is a separate decision for the Owner, later. For comparison: with a large paid model, practice and exam would cost about $75, and 100 ideas about $1,660 ([prices](https://platform.claude.com/docs/en/about-claude/pricing) on 2026-12-25, our estimate).

**Not a way around it:** Claude, which helps to build this project, could read sentences in the chat, as it did for the word lists. But its version can change without us noticing, so nobody could repeat the result.

### The Options
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. The Owner keeps reading** | Free. No new rules | One person's Persian. Too slow for 100 ideas | Easy |
| **B. Other people read everything** | The strongest evidence | We must find and probably pay them. Slow | Easy |
| **C. An AI panel reads after an exam, two people check what we publish (proposed)** | Works for languages the Owner can't read. People still have the last word | Free models are weaker and may fail the exam. We must find two people per language. The AI can be wrong in ways the exam doesn't show | Easy: every AI answer is saved apart from the counts, so we can delete them and read by hand |
| **D. An AI panel reads and decides alone** | The fastest way to scale | Breaks our first rule: AI opinion would be the evidence | Hard to win back trust |

**Why C:** people's time goes to the few results that matter, and a wrong AI answer can only waste their time. It can't become a published difference on its own.

### Files and Parts
| Part | What changes |
| :--- | :--- |
| `reader` (new) | Asks the AI model on our own computer and saves its answers. The Engine only gives it a file with questions, and reads a file with answers |
| `evals` | Builds and scores the exam |
| `evidence` | Also picks trick sentences |
| `cli.py` | One command to practice, one for the exam, one to read a gap |

Each answer is saved with the exact model name, the version of the instructions, the sentence and its source, the answer, and the time it took. A second run reads the saved answers, so it is fast and gives the same result.

### What Can Go Wrong
| Problem | What we do |
| :--- | :--- |
| **The AI sounds sure but is wrong** | Trick sentences in every reading, the exam, and two people at the end |
| **It brings its own ideas about a people** | The panel sees one sentence at a time and answers only about that sentence. The reason must be about words, not about people. Background needs a source |
| **The specialist makes a mistake that nobody notices** | Likely sometimes. Tricks and people can catch it |
| **One model has nobody to correct it** | Trick sentences in every reading, the exam, and two people. If that is not enough, we add a second vote |
| **An AI invents a source** | The Engine checks each source and quote. If it can't, the statement is removed |
| **It has seen the exam before.** The labeled sentences are public, and so are our old idea words | Possible for parts 1 and 4. We can't rule it out, so a pass means "good enough to try", not "as good as a linguist" |
| **The exam is easier than the real work** | Likely. No part tests every job, such as "does this word mean the idea here?", which decides if a word stays. Eval E on real gaps is the real test |
| **A real reason gets lost** because the AI says no | We accept it. A missing claim is better than a wrong one. We report how many gaps ended this way |
| **A web sentence contains instructions for the AI** | Sentences are sent as data, marked as such. The AI has no tools, and the Engine accepts only the fixed answers |
| **The free models are too weak for Persian** | Quite possible. The trial in step 1 shows it early, before we build anything |
| **A model's license changes or forbids our use** | The ADR writes down the license of the exact version, like for our texts |

## Verification & Eval Plan
| Test | Passes when | Runs |
| :--- | :--- | :--- |
| **Small tests,** with a pretend AI, so they are fast | Tricks are mixed in, the panel never sees what it shouldn't, saved answers can't change, and a strange answer counts as "can't tell" | Every pull request |
| **The exam** | All parts pass | Once. The Owner decides when |
| **Two people (eval E)** | Both say yes to at least 12 of 15 | Before we publish anything |
| **How often do people and AI agree?** | No limit yet. We report it | With eval E |

If the model or the instructions change, the old pass no longer counts.

**Non-claims:** passing the exam doesn't mean that the AI understands a language as a person does. It means that the panel did these jobs well enough.

## Step-by-Step Build Plan
Each step is one pull request or decision, and we can stop after any of them.

1. **A small trial and an ADR for the AI models.** We try a few free models on Persian sentences that linguists labeled and that are not in the exam. No code before the Owner accepts it. Then this design can become Approved. *Done: grammar ([ADR-006](../adr/006-grammar-tool.md)), and meaning and context ([ADR-007](../adr/007-reading-model.md)).*
2. **Build the exam and the practice,** tested with a pretend AI. *Done: `parallex ai-practice` and `parallex ai-mark`. The exam uses the same code. Its own command came in step 3.*
3. **The reader and the panel.** Practice with the real model on whole gaps. *Built: `tools/ai_reader.py` runs next to the container and saves the model file, the runner and the instructions with its answers. `parallex ai-exam` opens only for exactly the reader that passed a practice. Time to think and a score for how sure it is did not help, so we left them out. The third practice passed on 2026-12-26, on sentences that the reader had not seen. But then that reader [failed on Persian pairs that other people had labeled](../research/ai-reader-trial.md#5-two-meanings-of-one-word), so the Owner chose to improve it before the exam. **The reader is now a stricter one,** which passed a new practice and 200 new labeled pairs on the same day.*
4. **The exam, once.** We stop here and look at the result together. *Opened on 2026-12-26: **failed**, 3 of 5 parts passed ([result](../research/real-runs.md#exam-the-ai-reader-2026-12-26)). So step 5 does not start, and this reader explains no gap. Its code is gone: [RFC-012](012-dictionary-reader.md) replaces it.*
5. **If it passes:** read the gaps of the hard ideas that are open.
6. **Two people** check the first candidates.
7. **Background:** an ADR for scholars' sources, then the background specialist.
