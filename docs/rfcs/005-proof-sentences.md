# RFC-005: Proof Sentences

- **Status:** Implemented
- **Related ADRs:** ADR-001, ADR-002, ADR-003

> Merging this page means that the Owner approves this design.

## Problem & Goal
The Engine can say *where* the two languages differ: "this bridge word is much closer to the idea in one language" ([RFC-004](004-how-big-a-gap.md)). It can't say *why*. Only real sentences can.

This design says how the Engine picks those sentences, and how we read them without fooling ourselves.

**It is done when:**
1. For each big gap, the Engine gives real sentences, picked by chance, each with its source.
2. A fixed rule says when the sentences show a clear reason, and when that reason is a difference.
3. The method finds reasons that we already know ([tests](#verification--eval-plan)).

## Non-Goals (Out of Scope)
| Not now | Why |
| :--- | :--- |
| Results for the hard ideas | They open after step 3 below |
| AI that sorts sentences or writes the explanation | First we need to know that a person can do it. AI needs its own design |
| Search by meaning (vectors) | We know which two words we look for, so an exact search is enough |
| Publishing sentences | They come from other people's pages, and the 60-text check of [RFC-002](002-translated-text.md) is still open |
| Wikipedia | The second source needs its own design |

## Proposed Design

### In Short
```mermaid
flowchart TD
  G[A big gap] --> A[1. Read 10 random sentences]
  A --> R[2. Write the reason in one line]
  R --> B[3. Read 10 new ones. Do at least 8 show it?]
  B -->|no| N[No clear reason. We claim nothing]
  B -->|yes| W[4. Can the other language say it with another word?]
  W -->|yes| C[Add the word and count again]
  C -->|the gap is gone| M[We had missed a word. No difference]
  C -->|still big| K
  W -->|no| K[5. What kind of reason is it?]
  K --> D[A difference, an expression, or another meaning]
```

### 1. How the Engine Picks Sentences
A sentence can be picked when:
- it is in a text marked `native`
- a word of the idea and the bridge word are both in it, at most 5 words apart. That is the same rule as for counting

Then the Engine picks:
1. **One sentence per website,** by chance. So a busy website can't fill the page.
2. **No copies.** The same words on another website count once.
3. **A random order that never changes.** The first 10 are for finding a reason, the next 10 for testing it, and 3 more stay unread for the judges of [eval E](../research/validation-and-claims.md).

Nobody can ask for "better" sentences. Bad ones stay in, because they show how good our texts are.

**Fewer than 23 websites?** Then the answer is "not enough sentences", and we claim nothing.

**What we see:** the sentence exactly as it is in our corpus, the ones before and after it, and the website. If it has more than 60 words, we see the part around the two words, with "…" where we cut.

**Both languages:** next to the sentences, we see on how many websites the pair stands in each language. We also get up to 5 sentences from the language that has *less* of it. Sentences can show that something is there. They can never show that something is missing.

### 2. Why We Read Twice
If you read 10 sentences and then look for a reason, you will find one. People are good at that. So we **write the reason down first**, and then test it on 10 sentences that we have not seen. The name to look up is **holdout**.

The Engine helps: it shows the second 10 only after the reason is saved.

**Why 8 of 10?** It is the same share that eval E asks from the judges (12 of 15).

| If the reason is really true for | It passes |
| ---: | ---: |
| 9 of 10 sentences | 93% of the time |
| 8 of 10 | 68% |
| 5 of 10 | 5% |

So we miss some true reasons, but a weak one rarely gets through. We made the same choice for phrases: a wrong claim is worse than a missing one.

### 3. Is There a Word We Forgot?
This is the most important step, because **perfect sentences can still mislead us**.

In our trial, *friend* had a big gap with *family*: 4.8. The English sentences were very clear: "friends and family", again and again. It looked like a real difference.

But we only counted دوست, not the plural دوستان. With دوستان added, the gap fell to 1.3, which is not big. There was nothing to find.

So before we say "difference", a native speaker answers: **how else would you say this?** Those words join the idea, and the Engine counts again.

| Gap | Word we had forgotten | Gap before | Gap after |
| :--- | :--- | ---: | ---: |
| *friend* near *family* | دوستان (friends) | 4.8 | 1.3 |
| *closed* near *road* | مسدود (blocked) | 2.1 | below 0 |
| *closed* near *factory* | تعطیل (shut) | 2.3 | 0.8 |

We tried these three because we already suspected a forgotten word. So the table shows that it happens, not how often.

**Rules, so that we can't bend the result:**
- We write the words down before we see the new number.
- A new word must have the meaning of the idea in at least 15 of 20 random uses, as for the [exam words](../research/exam-words.md).
- A word that passes stays on the list, whether we like the result or not. All gaps of that idea are then counted again.

### 4. What Kind of Reason Is It?
| Kind | Example from the trial | What we say |
| :--- | :--- | :--- |
| **A way to use the idea** | *Bright* near *smile*: a bright smile | **A difference**, in these texts |
| **A name or fixed expression** | کابینه near امید (hope): the government called itself «تدبیر و امید» | We show it as an expression. It says nothing about hope |
| **Another meaning of the word** | *Medicine* near *school*: a school of medicine, so a field of study and not a drug | Not a difference about this idea |
| **No clear reason** | *Open* near *road*: half "the open road", half "on the road again" | We claim nothing |

The Owner chooses the kind. The Engine and AI never do. A difference becomes a *finding* only when it also comes back in the second source ([validation plan](../research/validation-and-claims.md), B).

### What We Tried First
Trial on 2026-12-25, on the same texts as the second exam. We took all 263 big gaps of practice pairs and past exam ideas. **No hard idea was used.**

| Question | Answer |
| :--- | :--- |
| Can we find the place in the original text again? | Yes, in all 38,029 Persian texts and all but 21 of 29,173 English ones. Step 1 fixed those 21, so now the Engine stops if it can't find a place |
| Are the two words in the same sentence? | In 95% of Persian and 93% of English cases. We skip the others |
| Are there many copies? | No, fewer than 1 in 100 |
| Do we have enough websites? | 74 of the 263 gaps have fewer than 23. Some big gaps stand on only 3 websites |
| Is it often one fixed phrase? | In more than 1 of 4 gaps, the same words come back on at least half of the websites |

**Does reading twice help?** Claude read 12 gaps this way. For 8, the reason also held in the second 10. For the other 4 it did not, although the first 10 had looked good for some of them. For example, مهمانی near خدا (God) first looked like only «ماه مهمانی خدا», a name for Ramadan. In the second 10, three sentences were about «حزب خدا» instead.

Claude is an AI, so this only tests the method. It is not a result about the languages.

### The Options
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. Read 10 once** | Half the reading | We can find a reason in anything | Easy |
| **B. Read 10, write the reason, test it on 10 new ones (proposed)** | An honest test. Simple to explain | 20 sentences per gap. More gaps end as "not enough sentences" | Easy |
| **C. AI reads hundreds of sentences** | Much less work for us | We can't check it yet, and it may bring its own ideas about the languages | Easy |

**Why B:** a big gap already picked itself out of 174 bridge words, so we need one step that can say no. Later, the sentences that the Owner has sorted can be the exam for option C.

### Files and Parts
| Part | What changes |
| :--- | :--- |
| `evidence` (new) | Finds and picks the sentences, and checks each one against the corpus |
| `cli.py` | A new command, `parallex proof`. It writes a page to read for each gap |
| `settings.toml` | The numbers: 10, 10, 3, 8 and 60 |

One row in `proofs.parquet` is one sentence: the idea, the word, the bridge word, its place in the random order, the sentence with the ones before and after it, and its source (text id, start and end, address, license, corpus version).

The pages, the reasons and the sentences stay in `data/`, never in Git. No new packages, no AI model, no cost.

**The texts must be on the Owner's computer.** Today it only has the counts. Getting the texts and marking the native ones took about 15 minutes in our trial, and they need about 2.5 GB.

### What Can Go Wrong
| Problem | What we do |
| :--- | :--- |
| **A sentence is not really in the corpus** | The Engine compares each one, letter by letter, with the text it came from. If one is wrong, it writes no page |
| **We expect a reason, so we see it** | The reason is written before the test. Later, two judges read other sentences, mixed with tricks (eval E) |
| **Nobody thinks of the forgotten word** | This can still happen. The 5 sentences from the other language may help. We publish the list of words, so others can tell us |
| **Spam or a translated text slipped through** | It counts as a "no". If 3 or more of the 20 are like that, we claim nothing for this gap |
| **A web page contains code or links** | The page shows them as plain text |
| **"Exact" is not fully exact** | FineWeb2 removes the half-space. So we copy our corpus exactly, not the web page. We keep the address |

## Verification & Eval Plan
| Test | Passes when | Runs |
| :--- | :--- | :--- |
| **Small tests** | One sentence per website, no copies, the same order each time, both words in the sentence, and a changed letter is caught | Every pull request |
| **Every sentence is real** (eval D, first half) | 100% are found in the corpus, letter by letter | Each time we make a page |
| **Reasons we already know** | The Owner names the right reason for at least 8 of 10 gaps, from the first 10 sentences | Once, after step 2 |

**How do we know a reason already?** We make the gap ourselves. We take one word away from an old exam idea, as in RFC-004. Without کابینه (the ministers), *cabinet* gets a big gap with *minister*. The page doesn't say which word is gone, and leaves out the sentences from the other language, because they sometimes contain it. If the sentences are good, a reader can tell. We have 24 such cases with enough websites, and the Engine picks 10 by chance.

**Result on 2026-12-25: [passed](../research/real-runs.md#test-reasons-we-already-know-2026-12-25), 10 of 10.**

**What this can't show:** the Owner knows the old exam words, so this test is a bit easy. The harder test is eval E.

**Non-claims:** a proof sentence shows how some websites use a word. It doesn't show how people think.

## Step-by-Step Build Plan
Each step is one pull request, with its tests.

1. **Find and pick:** the new part `evidence`, with the check against the corpus. *Built on 2026-12-25.*
2. **The pages:** `parallex proof`, first for the 10 known reasons. **We stop here and read them together.** *Built on 2026-12-25.*
3. **The rest of the path,** in two pull requests:
   - Save the reason, show the second 10, and apply the rule of 8 of 10. *Built on 2026-12-25.*
   - Count again with a forgotten word, and save what kind of reason it is. *Built on 2026-12-25.* For now a forgotten word must be one single word, not a phrase.

Then the first hard idea: fear.

**How a hard idea opens** *(added on 2026-12-25)***:** `parallex proof` opens it only after the same Engine passed a practice run on the same texts. The page shows how many big gaps an everyday pair has, as RFC-004 asks. The words of an exam stay closed.
