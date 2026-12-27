# RFC-011: Look Up a Word in Film Talk

- **Status:** Approved
- **Related ADRs:** ADR-001, ADR-003, ADR-005

> The Owner approved this design on 2026-12-27, and chose option A for the [rights](#1-the-rights): the film texts stay on their own computer.

## Problem & Goal
Our texts are mostly written, so a list of words can lean formal. For [sadness](../research/sadness-words.md) we left out ناراحت and دلم گرفته. We would like to know: **do people also say it this way when they talk?**

[ADR-005](../adr/005-everyday-language.md) allows film and TV talk for exactly this question, and for nothing else.

**It is done when:**
1. One command looks up a Persian word or phrase in film talk.
2. The Owner reads a few lines and says if they have the meaning we asked about.
3. The answer is **seen**, **not seen** or **too few lines to say**, and it changes no result.

## Non-Goals (Out of Scope)
| Not now | Why |
| :--- | :--- |
| Using films to find or prove a difference | ADR-005 forbids it |
| Comparing Persian films with English films | Both sets are too small, and the kinds of films differ |
| English films | The question today is about Persian. Less text also means less risk with rights |
| Looking up two words that stand close together | We tried it, and it doesn't work (see [below](#what-we-tried)) |

## Proposed Design
```mermaid
flowchart LR
  Q[A word or phrase,<br/>and one meaning] --> F[Find it in film talk,<br/>spoken spelling too]
  F --> P[Pick up to 20 lines,<br/>each from another video]
  P --> R{The Owner reads:<br/>does it mean this?}
  R -->|3 lines or more| S[Seen]
  R -->|fewer, after 20 lines| N[Not seen]
  R -->|fewer, and there were<br/>not 20 lines| T[Too few lines to say]
```

### 1. The Rights
**What we know** (checked again on 2026-12-27):
- The texts are subtitles from Filimo, an Iranian streaming service. Somebody put them on [Hugging Face](https://huggingface.co/datasets/PerSets/filimo-persian-asr) and marked them CC0, which means "free for everyone".
- The page doesn't say that Filimo or the film makers agreed. The uploader probably doesn't own the films, so the CC0 mark may mean nothing.
- We found no Persian film set with clear rights. The closest set of real talk, [recorded conversations](https://catalog.ldc.upenn.edu/LDC2019T11), needs a paid license.

This is what we could find, not legal advice.

| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. Use them only on the Owner's computer (chosen)** | Answers the question. No line goes anywhere else | We still make a copy of texts with unclear rights | Easy: delete one folder |
| **B. The same, but show only numbers, no lines** | A little less use of the texts | It needs the same copy. And we can't see what a word means: ناراحت can be sad or annoyed | Easy |
| **C. Don't use them** | No risk with rights | No look at real talk. We keep saying "our words lean formal" | Easy |

The Owner chose **A** on 2026-12-27. So these rules hold:
- The texts, the lines and the answers stay in `data/films/`. Nothing from there goes into Git, a public page, a release or an AI model.
- In public we may write only the word, the answer and how many videos it was in. Never a line, also not a short one.
- `parallex films --delete` removes everything.
- If Filimo, a film maker or Hugging Face takes the texts down, we stop and delete our copy.
- Before the first release, we ask this question again.

### 2. Finding the Word
- **Copies count once.** Some videos are in the set twice. After we take them out, 419 videos with 2.2 million words are left.
- **Spoken spelling counts too.** Films write خونه, not خانه. Without it we would miss most uses (see below). So each look-up starts with a short list of forms. Claude proposes it, and the Owner checks it before the search.
- **Phrases use the cards** from [RFC-008](008-phrases.md), so دلم خیلی گرفته is found as well.

### 3. Reading the Lines
The Owner first writes the meaning in one sentence, such as "sad, not annoyed". Only then does the page open. It shows up to 20 random lines, each from another video, with the line before and after. For each one the Owner chooses yes, no or unclear. Then the page shows the command that saves the answers.

**Combined words are a no.** In شیر برنج (rice pudding), شیر is only a part of another word. It doesn't show that people say شیر by itself. Written together or with a half-space, it is its own word, and the look-up doesn't find it. The Owner noticed this in the first test, and chose this rule on 2026-12-27.

| Answer | When | What we may write |
| :--- | :--- | :--- |
| **Seen** | At least 3 lines have the meaning | "People in Iranian films also say it this way" |
| **Not seen** | 20 lines read, fewer than 3 have it | "We didn't see it in 20 lines from films". Never "people don't say it" |
| **Too few lines to say** | Fewer than 20 lines, and fewer than 3 have it | "We couldn't tell" |

**Why 3 of 20?** One line can be a mistake or a joke. If 1 in 3 uses has the meaning, we miss it about 2 times in 100. If only 1 in 10 has it, we miss it about 2 times in 3. So "not seen" can only mean "not a common meaning here".

**Why the Owner, and not Claude?** Then no film line has to leave the Owner's computer. It costs about 20 short lines per word.

Each word is looked up **once**. Another try, also with another meaning, needs a reason, and we write it down.

### 4. What an Answer May Change
**Nothing by itself.** It adds one sentence next to a result, such as "ناراحت is also said this way in films". It never adds a word to a list, never makes or removes a gap, and is never a proof sentence. If the Owner wants to count an idea again with another word, that is a new decision with its own reading test.

### Files and Parts
| Part | What changes |
| :--- | :--- |
| `films` | New and on its own. Gets the texts, finds the lines, makes the page |
| `learning`, `comparison`, `evidence` | Nothing. A test makes sure that they can't use `films` |
| `cli.py` | `parallex films`, and `parallex films "word"` |
| `settings.toml` | The exact version of the texts, 20 lines, 3 lines |

No new packages, no AI model, no cost. The download is about 30 MB.

### What Can Go Wrong
| Problem | What we do |
| :--- | :--- |
| **Films are censored, and written by writers** | We say "in films", never "in daily life" |
| **Not only daily life:** the biggest titles are a drama at a royal court, comedies and crime series | The lines around a use often show this. We name this limit with every answer |
| **We can't name the film,** and one series can have up to 51 videos | "Seen" can come from one series. We say so |
| **The Owner hopes for an answer** | The meaning is written before the lines are shown, and each look-up happens once |

## What We Tried
On 2026-12-27 we counted 126 everyday practice words, and no hard idea. More in the [everyday language check](../research/everyday-language.md#looking-up-words-in-films).

- **Single words work.** 125 of 126 words are in at least 5 videos, and 104 are in at least 20.
- **Spelling matters a lot.** خانه is in 103 videos, and خونه in 361.
- **Two words close together don't work.** We took pairs that stand together clearly often on the web. Only 29 of 100 were in two or more videos. "Not seen" would almost always be wrong, so we leave this out.

## Verification & Eval Plan
| Test | Passes when | Runs |
| :--- | :--- | :--- |
| **Small tests** | A copy counts once. A spoken form is found. Never two lines from one video. Each answer has an example, also exactly 3 of 20 | Every pull request |
| **Kept apart** | The build fails if a part that counts or proves uses `films` | Every pull request |
| **Known words** | Three everyday words with two meanings: the Owner sees the common meaning of each | Once, after step 2 |

The tests use lines that we wrote ourselves, never film lines.

**Non-claims:** an answer says nothing about all speakers, nothing about how often people say something, and nothing about a difference between the languages.

## Step-by-Step Build Plan
Each step is one pull request, with its tests.

1. **Get the texts,** take out the copies, and add the delete command. *Built on 2026-12-27.*
2. **Find the lines and make the page.** Then the three known words: ماه (month, not moon), شیر (milk, not lion or tap) and تیر (a shot, not the month). **We stop here and look at it together.** *Built on 2026-12-27. The three words wait for the Owner.*
3. **The first real look-ups:** ناراحت and دلم گرفته, both with the meaning "sad", if the Owner still wants them.
