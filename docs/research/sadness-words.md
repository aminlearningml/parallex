# Words for Sadness

> Chosen on 2026-12-26, before anyone saw a score for sadness. This page has no result about the languages.

## The Words
The rule is the same as for [fear](fear-words.md): 20 random uses, one per website, in our `native` texts. A word stays only if at least 15 of the 20 are about sadness. One Claude session picked the sentences, and another read them. The reader didn't know the rule of 15.

**Sadness** here means: the feeling of being unhappy or sorrowful, small or big. Grief counts, and so does "a sad story".

| Word | Means sadness | What the others were | |
| :--- | ---: | :--- | :--- |
| **sad** | 18 of 20 | Unclear | in |
| **sadness** | 20 of 20 | | in |
| **grief** | 19 of 20 | Trouble | in |
| **sorrow** | 20 of 20 | | in |
| **غمگین** (sad) | 20 of 20 | | in |
| **غم** (sadness, grief) | 20 of 20 | | in |
| **اندوه** (sorrow) | 19 of 20 | Unclear | in |
| **ناراحت** (upset) | 8 of 20 | Annoyed or offended. 4 can be sad or angry | out |
| **ناراحتی** | 1 of 20 | Anger, or an illness such as ناراحتی قلبی (heart trouble) | out |
| **unhappy** | 9 of 20 | Not satisfied | out |
| **upset** | 3 of 20 | Annoyed, a surprise win in sport | out |

- **ناراحت was one of the Owner's words** ([first ten ideas](first-ten-ideas.md)). It can mean sad, but on the web it is more often annoyed. With it, Persian sadness would partly be about anger.
- **دلم گرفته is not here yet.** We have it on 439 websites, with the strict filter. Most feeling words need about 2,000 before we see them clearly. That is about 5 times the Persian text. The Owner decided to start without it.
- **We added *grief* and *sorrow* after the first reading.** About half of the uses of غم and اندوه were about mourning. English often says *grief* or *sorrow* there. Without them, our list itself could make a gap. The reader knew that we hoped to add these two, so that reading was less blind.

## Do We See Them Clearly Enough?
Yes, all seven. We compare each word only with itself, so this shows no gap. The limit is 0.4, with both filters ([validation plan](validation-and-claims.md), A).

| | sad | sadness | grief | sorrow | غمگین | غم | اندوه |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Strict filter | 0.82 | 0.89 | 0.89 | 0.82 | 0.60 | 0.86 | 0.79 |
| Simple filter | the same | the same | the same | the same | 0.86 | 0.96 | 0.94 |

## The Same Kinds of Words in Both Languages
[RFC-008](../rfcs/008-phrases.md) asks for this table, so that a gap doesn't come from our lists.

| Kind | English | Persian |
| :--- | :--- | :--- |
| The feeling itself | sadness, grief, sorrow | غم، اندوه |
| A sad person or thing | sad | غمگین |
| Sad or annoyed | *upset* and *unhappy* are out | ناراحت and ناراحتی are out |
| A saying for a sad moment | None on the list | دلم گرفته waits for more text |

## How We Will Read the Result
We fix this before we count:

1. We count sadness **once** with these words, and with both filters. A big gap counts only if both show it ([RFC-004](../rfcs/004-how-big-a-gap.md)).
2. A big gap is not a finding yet. First somebody must read its sentences and test a reason ([RFC-005](../rfcs/005-proof-sentences.md)). We look in Wikipedia last ([RFC-010](../rfcs/010-wikipedia.md)).
3. If the missing دلم گرفته or ناراحت may explain a gap, we claim nothing. If the Owner then gets more text for دلم گرفته, that is a new count, and we say so.
4. "No big gap" doesn't mean that sadness is the same in both languages. The Engine doesn't notice every gap.

## What This Can't Show
- **Claude, an AI, chose the words and read the sentences.** No native speaker has checked it.
- **Mourning.** Many Persian uses come from condolences and from texts about Muharram, the month of mourning for Imam Hussein. A gap near *death*, *family*, *God* or *prophet* can come from there. It would show what people write about on these websites, not how they feel.
- **Everyday sadness is thin in Persian.** غم and اندوه are more formal than ناراحت and دلم گرفته, which are both missing.
- **"The sad part is" stays inside *sad*.** There it means "a pity".
