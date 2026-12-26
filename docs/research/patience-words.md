# Words for Patience

> Chosen on 2026-12-26, before anyone saw a score for patience. This page has no result about the languages.

## The Words
The rule is the same as for [fear](fear-words.md): 20 random uses, one per website, in our `native` texts. A word stays only if at least 15 of the 20 are about patience. One Claude session picked the sentences, and another read them. The reader didn't know the rule of 15.

**Patience** here means: staying calm and not giving up, when something is slow, hard or annoying.

| Word | Means patience | What the others were | |
| :--- | ---: | :--- | :--- |
| **patience** | 18 of 20 | A first name | in |
| **صبر**, without صبر کردن ("to wait") | 17 of 20 | "Wait", from the [phrase trial](phrase-trial.md) | in |
| **شکیبایی** | 18 of 20 | A family name | in |
| **بردباری** | 17 of 20 | Tolerance for other beliefs | in |
| **حوصله** | 15 of 20, just enough | Not being in the mood | in |
| **patient** | 8 of 20 | A sick person | out |
| **تحمل** | 2 of 20 | To bear a weight, heat or pain | out |
| **صبور** (a patient person) | 18 of 20 | A family name | out, see below |
| **صبوری** | 16 of 20 | A family name | out, seen too unclearly |
| **patiently** | 20 of 20 | | out, seen too unclearly |
| **impatient** | 18 of 20 | Eager | out, seen too unclearly |
| **impatience** | 18 of 20 | Eager | out, seen too unclearly |

## Do We See Them Clearly Enough?
For luck, we learned only after the count that we saw some words too unclearly. So now we look first. We compare each word only with itself, so this shows no gap. The limit is 0.4, with both filters ([validation plan](validation-and-claims.md), A).

| | patience | صبر | شکیبایی | بردباری | حوصله |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Strict filter | 0.88 | 0.77 | 0.41 | 0.52 | 0.47 |
| Simple filter | the same | 0.89 | 0.60 | 0.73 | 0.61 |

Four words were under it with the strict filter: صبوری (0.35), *patiently* (0.33), *impatient* (0.31) and *impatience* (0.39). With one of them on the list, the answer could only be "can't tell".

## The Same Kinds of Words in Both Languages
[RFC-008](../rfcs/008-phrases.md) asks for this table, so that a gap doesn't come from our lists.

| Kind | English | Persian |
| :--- | :--- | :--- |
| The thing itself | patience | صبر، شکیبایی، بردباری، حوصله |
| What a person is | *patient* is out, because it is mostly a sick person | صبور is out too, or only Persian would have this kind |
| Too little of it | *impatient* and *impatience* are out | بی‌صبر and بی‌حوصله are not on the list. When they are written as two words, they count as صبر and حوصله |
| To wait | Not counted | صبر کردن is taken out |

## How We Will Read the Result
We fix this before we count:

1. We count patience **once**, with both filters. A big gap counts only if both show it ([RFC-004](../rfcs/004-how-big-a-gap.md)).
2. A big gap is not a finding yet. First somebody must read its sentences and test a reason ([RFC-005](../rfcs/005-proof-sentences.md)). We look in Wikipedia last ([RFC-010](../rfcs/010-wikipedia.md)).
3. "No big gap" doesn't mean that patience is the same in both languages. The Engine doesn't notice every gap.

## What This Can't Show
- **Claude, an AI, chose the words and read the sentences.** No native speaker has checked it.
- **Condolences.** In Persian, صبر and شکیبایی are common in messages to a grieving family. The reader counted them as patience. A gap near *death*, *God* or *family* can come from there.
- **حوصله also means "being in the mood".** It passed with exactly 15, so some of its links are not about patience.
- **English has one word here and Persian has four.** The words that we left out may still hold a difference.
