# Words for Fear

> Chosen on 2026-12-25, before anyone saw a score for fear. This page has no result about the languages.

## Who Chose Them
The Owner said that ترس, وحشت and هراس are almost the same to them, but asked us **not to model one person's Persian**. So the sentences decide. Claude suggested the words, and read 20 random uses of each, one per website, in our `native` texts. A word stays only if at least 15 of the 20 mean fear ([RFC-003](../rfcs/003-several-words-per-idea.md)).

| Word | Means fear | What the others were | |
| :--- | ---: | :--- | :--- |
| **ترس** | 19 of 20 | A broken word | in |
| **وحشت** | 17 of 20 | Horror films, and a prayer with this name | in |
| **هراس** | 19 of 20 | هراس افگن, "terrorist" in Afghan news | in |
| **fear** | 19 of 20 | A film title | in |
| **scared** | 18 of 20 | "Scared away" | in |
| **afraid** | about 11 of 20 | Mostly advice: "Don't be afraid to mix patterns" | **out** |

**Changed on 2026-12-26: "afraid of" is in.** *Afraid* alone stays out. But "afraid of" passed twice: 15 of 20 in the [phrase trial](phrase-trial.md), and 16 of 20 in the blind reading of native texts. Fear was counted before without it, so we count it again. We changed the list before the new count.

## The Same Kinds of Words in Both Languages
[RFC-008](../rfcs/008-phrases.md) asks for this table, so that a gap doesn't come from our lists.

| Kind | English | Persian |
| :--- | :--- | :--- |
| The feeling | fear | ترس، وحشت، هراس |
| The verb | fear, feared | می‌ترسم and its other forms |
| What a person is | scared | ترسیده, as a form of ترس |
| The phrase | afraid of | *از ... می‌ترسم*, already counted as the verb |
| Left out | afraid without "of": mostly advice. *Terrified*, *frightened*: not read yet | ترسو (a coward), وحشت‌زده (terrified): not read yet |

## Verbs Count Too
*Fear* is a verb and a noun, so *fears*, *feared* and *fearing* count as *fear*. In Persian the verb looks different (می‌ترسم), so its forms count as ترس. Otherwise we would compare a verb and a noun with a noun alone. The forms are in [idea-forms.csv](../../apps/engine/word-lists/idea-forms.csv). We read 20 uses again with the forms, and both words still pass.

**A trap:** ترسیم looks like "we fear", but on the web it nearly always means "drawing". It was 6 of the first 20 uses, so it is not a form of ترس. "We fear" as می‌ترسیم still counts.

## Left Out
- **نگرانی and worry:** worry is close to fear, but it is another idea.
- **ترساندن, to frighten:** it is about causing fear.
- **ترسناک and scary:** they describe a thing, not the feeling.

## Enough Text?
We first asked the Engine on 2026-12-25, with 600 Persian and 200 English blocks. The answer was **"can't tell"**, in both directions. It showed no gaps. We saw too little of three words: their self-match was under our limit of 0.4 ([validation plan](validation-and-claims.md), A).

| | fear | scared | ترس | وحشت | هراس |
| :--- | ---: | ---: | ---: | ---: | ---: |
| First texts | 0.86 | **0.38** | 0.72 | **0.36** | **0.28** |
| Twice as many | 0.91 | 0.55 | 0.76 | 0.52 | 0.49 |

Our rule is to add text, and not to lower the limit. By a rough estimate, هراس needs about 1.6 times as much. So we doubled the texts in both languages, once. Now we see every word clearly enough, and the practice run passes all its tests.

## What This Can't Show
- **Claude, an AI, read the sentences.** Nobody has checked its counts, and some uses were unclear.
- The list may still miss a word. The question "how else can you say this?" comes back with the [proof sentences](../rfcs/005-proof-sentences.md).
- Leaving *afraid* out without "of" also loses real uses, such as "I am afraid".
