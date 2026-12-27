# RFC-012: An AI Reader That Picks From a Dictionary

- **Status:** Approved
- **Related ADRs:** ADR-006, ADR-007, ADR-009

*The Owner agrees with this design by merging its pull request.*

> **The exam failed on 2026-12-27:** 21 of 30 hidden words, and 24 were needed ([result](../research/real-runs.md#exam-the-second-ai-reader-2026-12-27)). No AI reader judges a gap for now, and step 6 does not start.

> **Changed on 2026-12-27:** the first practice failed, and part of its answer key was wrong. Parts 2 and 3 of the exam now use [two real words that count as one](#parts-2-and-3-two-real-words-that-count-as-one).
>
> **Changed again on 2026-12-27:** the second practice failed too. The reader now sees [the real words](#why-the-reader-sees-the-real-words), and a gap is rejected only when [the dictionary shows that the meaning is another one](#when-is-it-another-meaning). One practice is left. If it fails, we stop.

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
  B -->|fewer than 8 of 10 agree| N[No clear reason. We claim nothing]
  B -->|8 or more: another meaning, with another translation| O[Explained: not about this idea]
  B -->|8 or more: a meaning without a translation| U[Can't be sure. We claim nothing]
  B -->|8 or more: the normal meaning of both| C[Candidate]
  C --> W[Does it come back in Wikipedia?]
  W --> P[Two people check before we publish]
```

| What at least 8 of 10 new sentences show | What we say |
| :--- | :--- |
| Another meaning of one of the words, and the dictionary translates it with another word | "This gap comes from another meaning." It is not a difference about this idea |
| A meaning that the dictionary doesn't translate | "The dictionary doesn't say if this is another meaning." We claim nothing |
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
| **2. Hidden word** | 30 gaps that we made ourselves, 15 per language. Which word is behind it? | The text itself: we know which word stood there | 24 of 30, and at least 11 of 15 in each language |
| **3a. No reason** | 10 pages that mix the sentences of two words. Does the Engine say "no clear reason"? | We mixed them ourselves | 9 of 10 |
| **3b. The normal meaning** | 10 pages of a word that has only one meaning. Does the Engine say "candidate"? | The text itself | At least 7 of 10, and at most 1 may say "another meaning" |

#### Parts 2 and 3: Two Real Words That Count as One
**What was wrong before.** We took away one Persian word and expected sentences with that meaning. Sometimes the sentences had the other meaning. The reader said so, and that counted as a mistake. So even a perfect reader could fail. The dictionary also lists some meanings twice, for example once as a noun and once as a verb.

**How it works now.** We take two real words, such as *bread* and *door*, and the Engine acts as if they were one word.

1. The Engine counts what stands near this joined word. That is everything near *bread* and everything near *door*.
2. We compare it with the Persian word for *bread* only. Then a gap appears near words about doors.
3. The reader gets those real web sentences, just as they were written. Its list has the meanings of both words, mixed.
4. The right answer is a meaning of *door*. We know that for sure, because *door* stood in the text.

| Rule | Why |
| :--- | :--- |
| The word that we keep (*bread*) has only one meaning in the dictionary | Then "the normal meaning" is certain too |
| The word that we hide (*door*) has at least 3 meanings | Otherwise the list is too short and too easy. All its meanings are right answers |
| Chance chooses the words and the pairs. Half are put aside for the exam, before anyone looks | Same as before |
| The question to the reader doesn't change | Part 1 of the exam still counts |

##### Why the Reader Sees the Real Words
In the second practice, the reader saw a made-up word, *blint*, in place of both words. Several times it wrote down the right meaning, and then still answered "none of these", because it doesn't know a word *blint*. So we tested something that never happens with a real gap.

We asked the same questions again with the real words. That run could not count as a pass. "None of these" became much rarer, but the test would still have failed, though by less.

**The price: this test is easier.** The reader sees which of the two words stands there. So parts 2 and 3 now test the whole chain: the dictionary, the reader and the counting together. They don't test if the reader can tell close meanings apart.

**Part 3b is new.** The four gaps that wait could be explained away by mistake. The old exam never tested that. This makes the exam harder, not easier.

**Researchers know this method** as *pseudowords*, since 1992. We use only half of it: the Engine joins the words, but the reader sees the real ones. The weak side of the method is known too: [real words are harder](https://web.stanford.edu/~jurafsky/chambers-acl2010-pseudowords.pdf), because their meanings can be close, and *bread* and *door* are far apart. Part 1 tests close meanings, but only in short dictionary examples. So after a pass we may not say that the reader can tell close meanings apart in web texts.

##### When Is It Another Meaning?
The most dangerous mistake is to reject a real gap. It happened in both runs, and each time the dictionary had no translation for the meaning that the reader picked. A dictionary can split one meaning in two. A made-up example: *shop* can be "a place that sells things" and "a business that sells things". Only the first one has a Persian translation. The reader picks the second, and the Engine says "another meaning". But nothing shows that Persian has another word for it.

**So a meaning counts as "another meaning" only when the dictionary translates it, and not with our word.** Without a translation we claim nothing. The rule is the same for tests and for real gaps, and for every word.

- **Its price:** some gaps that really come from another meaning now end as "we claim nothing".
- **It helps mostly for English words.** In our lists, about 8 in 10 Persian meanings link to an English word, but only 4 in 10 English meanings have a Persian translation. So a Persian word that is split too finely can still cause this mistake. The limits for it stay: none in a practice, at most 1 in the exam.
- **We found this rule by looking at pages that went wrong.** So only new words can show if it works.

##### Counting
**One rule for counting changed too,** for tests and for real gaps. "Another meaning" now needs 8 of 10 new sentences that show *any* other meaning. Before, all 8 had to show the same one, so a list with double meanings gave "no clear reason". "None of these" and a strange answer never count as another meaning. The Engine still names the meaning that it saw most.

- **It would not have turned the failed practice into a pass.** We checked.
- **Its risk:** if the list has the normal meaning twice, the Engine can say "another meaning" by mistake. That loses a real difference, but it never invents one. The rule about translations makes this rarer.

### Practice
- **At most three practices.** The first two failed on 2026-12-27, so one is left. Each one has 10 hidden words with new pairs (8 needed), 4 mixed pages (4 needed) and 4 pages with the normal meaning (at least 3 "candidate", and none may say "another meaning").
- **What may change between practices:** how the Engine makes the lists, picks the sentences and counts. The question to the AI doesn't change.
- **If fewer than 60 pairs can be used, we stop and talk,** as before.
- **The words for the exam are put aside first,** by chance, before the first practice. Nobody looks at them.
- **No limit is lowered,** and we change the test no more. Two designs of it failed, and a test that changes until it passes proves nothing.
- **After three failed practices we stop.** The gaps then stay "seen, not explained", and we wait for a better free model.

### Files and Parts
| Part | What changes |
| :--- | :--- |
| `dictionary` (new) | Downloads the fixed copy, checks it, and makes a list of meanings for each word |
| `evidence` | Picks 10 and 10 sentences for a gap, as today, and counts the picks |
| `evals` | Makes hidden words and mixed pages, and marks them |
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
| **Two far words are too easy, and the reader sees which one it is** | Likely. So a pass only shows that the chain works, and that the reader reads real sentences. We say no more than that |
| **"The normal meaning" sounds like a finding** | It isn't. A candidate only says that the gap is not a mix-up of meanings |

## Verification & Eval Plan
| Test | Passes when | Runs |
| :--- | :--- | :--- |
| **Small tests,** with a pretend AI | The reader never sees the idea or the gap, a strange answer counts as wrong, saved picks can't change, and a missing word gives "can't tell" | Every pull request |
| **Practice** | 8 of 10, 4 of 4 and 3 of 4 | At most three times |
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
   - ***The first practice failed on 2026-12-27.** It counts as one of the three.*
   - ***The new test with made-up words is built.** `parallex ai-words` now finds the pairs, and the table in step 3 is about the old test. It found 147 pairs, and 60 were needed.*

   - ***The second practice failed on 2026-12-27.** The made-up words left the test, and the rule about translations is built.*

   | Pairs that can be used | English | Persian | Needed in each language |
   | :--- | :--- | :--- | :--- |
   | For practice | 26 | 39 | 15 |
   | Put aside for the exam | 39 | 43 | 15 |

   *These details were still open:*
   - *Each word that we keep is joined to at most 10 others, by chance, until there is a big gap. No word is used twice. The Engine stops at 45 pairs for each language and half.*
   - *The bridge words stand near only one of the two words. The reader sees sentences near the hidden word's bridge word where that word really stood.*
   - *When a meaning is listed twice and joined by our rule, one translation is enough for both.*
   - *A meaning without a translation and "none of these" count together, because both claim nothing. The Engine names the one that it saw most.*
   - *Every pair needs enough sentences for all three pages: 30 near each bridge word, from different websites.*
   - *In a practice, the pairs with a mixed page and the pairs with a normal page are different ones.*
   - *A hidden word is only right when the Engine explains the gap with the joined word, not with the bridge word.*
   - ***The third and last practice passed on 2026-12-27.** It was a narrow pass. No question, limit or word was changed after it.*
5. **The exam, once.** We look at the result together. *Built: `parallex ai-exam` makes the questions. It opens only after a passed practice, and only once. `parallex ai-mark` marks it, with the limits of the exam. Opened on 2026-12-27: **failed**, so step 6 does not start.*
6. **If it passes:** read the four gaps that wait.
