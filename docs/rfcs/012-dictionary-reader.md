# RFC-012: An AI Reader That Picks From a Dictionary

- **Status:** Approved
- **Related ADRs:** ADR-006, ADR-007, ADR-009

*The Owner agrees with this design by merging its pull request.*

> It replaces the reader of [RFC-006](006-ai-reader.md), which failed its exam. The rules of RFC-006 about people, history, money and new languages stay.

## Problem & Goal
A big gap says that two words stand near each other more often in one language. It doesn't say why. Sometimes the reason is boring: one of the words has a second meaning. Then the gap is not about our idea at all.

Someone has to read the sentences to see that. The Owner doesn't want to, and can't in every language. The first AI reader failed: it found 7 of 16 hidden words, and it practised on the same ten words too often.

**The new idea in one line: a dictionary lists the meanings, the AI only picks a number, and the Engine counts.**

**It is done when:**
1. The reader has passed a new exam, once, with words that nobody practised on.
2. Every pick is saved with its sentence, so anyone can check it.
3. The AI never writes a reason, and nothing it says is shown as proof.
4. It costs no money, and no step needs the Owner to judge a language.

## Non-Goals (Out of Scope)
| Not now | Why |
| :--- | :--- |
| Saying *why* two words stand together | That was the hard part. We show the sentences and leave the "why" open |
| Names and fixed expressions as their own answer | We have not tested it. They end as "none of these" |
| Suggesting forgotten words from the dictionary | Useful, but a separate step after this works |
| History and society | As in RFC-006: needs its own ADR first |
| Publishing | Still needs two people (eval E) and the 60-text check of [RFC-002](002-translated-text.md) |

## Proposed Design

### How One Gap Is Read
```mermaid
flowchart TD
  G[A big gap: an idea word and a word near it] --> D[The Engine lists the meanings of both words, with numbers]
  D -->|a word is not in the dictionary| T[Can't tell]
  D --> A[First 10 sentences: the reader picks a number for each word]
  A --> S[The Engine saves what most of them show]
  S --> B[10 new sentences: the reader picks again]
  B -->|fewer than 8 of 10 show the same| N[No clear reason. We claim nothing]
  B -->|8 or more: another meaning| O[Explained: not about this idea]
  B -->|8 or more: the normal meaning of both| C[Candidate]
  C --> W[Does it come back in Wikipedia?]
  W --> P[Two people check before we publish]
```

| What at least 8 of 10 new sentences show | What we say |
| :--- | :--- |
| Another meaning of one of the words | "This gap comes from another meaning." It is not a difference about this idea |
| The normal meaning of both words | **Candidate:** these texts really bring the two together. We don't say why |
| "None of these" | "Not in the dictionary." It can be a name, an expression or a missing meaning. We claim nothing |
| No agreement | "No clear reason." We claim nothing |

**The first 10 sentences may only suggest.** The Engine saves what they show, and the 10 new ones test it. That is the rule we already have ([RFC-005](005-proof-sentences.md), P1).

### Who Does What
| Job | Who |
| :--- | :--- |
| List the meanings | The dictionary ([ADR-009](../adr/009-dictionary.md)) |
| Join meanings that are the same for us | The Engine, with one fixed rule |
| Know which meaning is the normal one | The Engine, from our word pairs |
| Pick a number for one word in one sentence | The AI |
| Count, and decide what we may say | The Engine |

- **Join meanings:** dictionaries split too finely. In English, two meanings are one when they share a Persian translation. In Persian, two meanings are one when their explanations link to the same English word. The Engine does this, for every word in the same way. Nobody joins meanings by hand.
- **The normal meaning** is the one that leads to our word in the other language. For *seat* as a chair, that is the meaning translated as صندلی. If no meaning leads there, the answer is "can't tell".
- **The reader is blind.** It sees one sentence, one marked word and the list in a random order. It doesn't know the idea, the gap, the other word or the other language's result.

### The Question Stays Exactly the Same
The reader is Gemma 4 26B, with the instructions of the [small test](../research/ai-reader-trial.md#6-picking-a-meaning-from-a-dictionary), word for word. It copies the words that show the meaning, and then answers with a number. 0 means "none of these".

That test counts as **part 1 of the exam**, but only while the model file, the program that runs it and the instructions stay the same. If one of them changes, part 1 must be passed again with new questions. For Persian that is hard: the small tests used most of the labeled sentences, and only about 20 good ones are left.

### The Exam
| Part | Question | Where the answers come from | Passes when |
| :--- | :--- | :--- | :--- |
| **1. Pick a meaning** | 150 sentences per language, and 30 per language without the right meaning | The editors of Wiktionary | 135 of 150 and 24 of 30, in each language. **Passed on 2026-12-27** |
| **2. Hidden meaning** | 30 gaps that we made ourselves, 15 per language. Which meaning is behind it? | We took that translation away | 24 of 30, and at least 11 of 15 in each language |
| **3. No reason** | 10 pages that mix sentences of two different meanings. Does the Engine say "no clear reason"? | We mixed them ourselves | 9 of 10 |

**How part 2 works.** *Seat* is a chair and also a place in parliament. Persian has two words for that: صندلی and کرسی. We compare *seat* with صندلی only. Then a gap appears near words about parliament. The reader gets those real web sentences. The right answer is the meaning whose Persian word we took away.

- **Why this part matters most:** it uses real web texts and the whole chain, not clean dictionary sentences.
- **Why 30 and not 16:** with more words, luck matters less.
- **Why a limit per language:** otherwise good English could hide bad Persian.
- **Are there enough words?** A first count found about 250 English words with two meanings that have different, common Persian words, and more in Persian. Not all of them will make a clear gap. Step 3 counts that before anyone practises.

### Practice
- **At most three practices.** Each one gets 10 hidden meanings with new words, and 4 mixed pages of those same words with other sentences. The exam makes its mixed pages in the same way. A practice passes with 8 of 10 and 4 of 4.
- **What may change between practices:** how the Engine makes the lists, picks the sentences and counts. The question to the AI doesn't change.
- **The words for the exam are put aside first,** by chance, before the first practice. Nobody looks at them.
- **After three failed practices we stop.** The gaps then stay "seen, not explained", and we wait for a better free model.

### Files and Parts
| Part | What changes |
| :--- | :--- |
| `dictionary` (new) | Downloads the fixed copy, checks it, and makes a list of meanings for each word |
| `evidence` | Picks 10 and 10 sentences for a gap, as today, and counts the picks |
| `evals` | Makes hidden meanings and mixed pages, and marks them |
| `tools/ai_reader.py` | Asks the new question. It still runs next to the container and shares only files |
| `cli.py` | `parallex dictionary` is new. `ai-practice`, `ai-mark` and `ai-exam` use the new parts |

The old questions of RFC-006 leave the code. Their results stay in the docs.

## What Can Go Wrong
| Problem | What we do |
| :--- | :--- |
| **The small test was a narrow pass** | Persian had exactly the 24 it needed for missing meanings. So part 2 decides, not part 1 |
| **Claude, an AI, checked the questions of the small test** | They may be easy for another AI. Part 2 has answers that no AI gave |
| **The AI has read Wiktionary** | The sentences of part 2 come from our web texts |
| **The Engine joins too few or too many meanings** | Likely at first. In part 1, Claude also accepted a second meaning when it fitted as well, and here only the Engine's rule joins them. Practice shows it. We change the rule for all words, never for one |
| **The right meaning is missing from the list** | The reader noticed it in 49 of 60. The rest is a wrong pick, but one wrong pick can't reach 8 of 10 |
| **Mistakes add up, because both words must be right** | Likely. Some real reasons get lost and end as "no clear reason". A missing claim is better than a wrong one |
| **"The normal meaning" sounds like a finding** | It isn't. A candidate only says that the gap is not a mix-up of meanings |

## Verification & Eval Plan
| Test | Passes when | Runs |
| :--- | :--- | :--- |
| **Small tests,** with a pretend AI | The reader never sees the idea or the gap, a strange answer counts as wrong, saved picks can't change, and a missing word gives "can't tell" | Every pull request |
| **Practice** | 8 of 10 and 4 of 4 | At most three times |
| **The exam** | All three parts | Once. The Owner decides when |
| **Two people (eval E)** | Both say yes to at least 12 of 15 | Before we publish anything |

**Non-claims:** a pass doesn't mean that the AI understands a language. A candidate doesn't mean that speakers of a language think in a certain way. It says something about these texts.

## Step-by-Step Build Plan
Each step is one pull request, and we can stop after any of them.

1. **The dictionary.** `parallex dictionary` makes the lists. We report how many of our words it has. *Done: [the numbers](../data/corpora-and-licensing.md#dictionary-lists-of-meanings-only).*
2. **Read one gap** with the pretend AI: the lists, the question, the counting. *Built. These details were still open:*
   - *The reader gets all 20 sentences at once, mixed. The Engine still takes the suggestion only from the first 10.*
   - *"Most of them" means more than 5 of the first 10.*
   - *If both words are normal, they must be normal in the same sentences.*
   - *An idea can have several words. If the dictionary misses one, its sentences agree with nothing. With more than 2 of them in either ten, the answer is "can't tell".*
   - *Of a sentence with more than 60 words, the reader sees the part around the word.*
3. **Hidden meanings.** Count how many words can be used, and put the exam words aside. If there are fewer than 60 good words, we stop and talk, because 30 are for practice and 30 for the exam. *Done: `parallex ai-words` found 155 usable words.*

   | | English | Persian | Needed in each language |
   | :--- | :--- | :--- | :--- |
   | For practice | 30 | 52 | 15 |
   | Put aside for the exam | 29 | 44 | 15 |
   | Of those for the exam, also good for a mixed page | 10 | 16 | 5 |

   *These details were still open:*
   - *Chance puts half of all words aside before the Engine knows which ones it can use. Only its file has them, and the command shows only numbers. The rules were chosen on the other half.*
   - *The dictionary must connect a word and its translation from both sides. With one side, many pairs were wrong.*
   - *The two words in the other language must not be used alike (at most 0.2). If they are, a sentence can fit both meanings.*
   - *Words of our ideas are left out, because we know them too well.*
   - *A gap needs 20 sentences from 20 websites. A mixed page takes 10 new ones, and 10 near a bridge word of the other meaning. That second gap doesn't have to be big.*
   - *The words are not checked by hand, so some pairs are odd. That can make the test harder. We don't take them out by hand.*
4. **Practice,** at most three times, with the real model on the Owner's computer. *Built: `parallex ai-practice` makes the questions and `parallex ai-mark` marks them. These details were still open:*
   - *Each practice has 5 words and 2 mixed pages in each language.*
   - *A hidden meaning is only right when the Engine names exactly the meaning that we hid. "Another meaning" alone is not enough.*
   - *A mixed page is only right with "no clear reason". "Can't tell" counts as wrong.*
   - *The sentences of a mixed page stand in a random order, so its first 10 can have more of one meaning.*
   - *A practice is marked once, and only for the reader that passed part 1. The next one can't start before that.*
5. **The exam, once.** We look at the result together.
6. **If it passes:** read the four gaps that wait.
