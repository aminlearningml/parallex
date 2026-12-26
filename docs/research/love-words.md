# Words for Love

> Chosen on 2026-12-26, before anyone saw a score for love. This page has no result about the languages.

## The Words
The rule is the same as for [fear](fear-words.md): 20 random uses, one per website, in our `native` texts. A word stays only if at least 15 of the 20 are about love. One Claude session picked the sentences, and another read them. The reader didn't know the rule of 15.

**Love** here means: to love or like someone or something. A partner, a child, a city, a film or pizza all count. Wanting to do something doesn't count ([RFC-008](../rfcs/008-phrases.md)).

| Word | Means love | What the others were | |
| :--- | ---: | :--- | :--- |
| **love** | 16 of 20 | Doing something ("I love helping people"), a polite wish | in |
| **loved** | 18 of 20 | Doing something ("he loved to order a sandwich") | in |
| **عشق** | 18 of 20 | The name of a bird, a title | in |
| **عاشق** (in love with, a fan of) | 20 of 20 | | in |
| **دوست داشتن**, only with someone or something | 20 of 20 | From the [phrase trial](phrase-trial.md) | in |
| **loves** | 11 of 20 | Doing something ("she loves to play") | out |
| **loving** | 18 of 20 | An advert | out, see below |
| **علاقه** (interest) | 12 of 20 | "If you want to" | out |
| **محبت** (affection) | 9 of 20 | Kindness, a polite request | out |

**We made one count stricter than the reader did.** The reader said yes to "she loves to play". But in Persian we leave out *دوست دارد بازی کند*, "she likes to play". So we count this as "no" in English too. Then *love* goes from 18 to 16, *loved* from 20 to 18, and *loves* from 18 to 11. We decided this after the reading, but before any score.

## Do We See Them Clearly Enough?
Yes, all of them. We compare each word only with itself, so this shows no gap. The limit is 0.4, with both filters ([validation plan](validation-and-claims.md), A).

| | love | loved | عشق | عاشق | دوست داشتن |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Strict filter | 0.96 | 0.91 | 0.90 | 0.82 | 0.75 |
| Simple filter | the same | the same | 0.97 | 0.93 | 0.89 |

## The Same Kinds of Words in Both Languages
[RFC-008](../rfcs/008-phrases.md) asks for this table, so that a gap doesn't come from our lists.

| Kind | English | Persian |
| :--- | :--- | :--- |
| The thing itself | love | عشق |
| To love someone or something | love, loved | دوست داشتن, and عاشق with "to be" |
| Being in love | *in love* counts as *love* | عاشق |
| What a person or a home is like | *loving* is out, or only English would have this kind ("a loving family") | محبت is out |
| To like | *like* is out, because it mostly means "similar to" | دوست داشتن also means "to like" |

## How We Will Read the Result
We fix this before we count:

1. We count love **once**, with both filters. A big gap counts only if both show it ([RFC-004](../rfcs/004-how-big-a-gap.md)).
2. A big gap is not a finding yet. First somebody must read its sentences and test a reason ([RFC-005](../rfcs/005-proof-sentences.md)). We look in Wikipedia last ([RFC-010](../rfcs/010-wikipedia.md)).
3. If the missing *like* explains a gap, we claim nothing.
4. "No big gap" doesn't mean that love is the same in both languages. The Engine doesn't notice every gap.

## What This Can't Show
- **Claude, an AI, chose the words and read the sentences.** No native speaker has checked it.
- **"I'd love to" is still inside *love*.** The Engine doesn't take it out, as it does for دوست داشتن. The same goes for "I love helping people". It can make a gap near words for plans and free time.
- **We skip most uses of دوست داشتن.** Only about 27% have someone or something that our simple test can see. The others are hidden.
- **"Loved ones".** 4 of the 20 uses of *loved* were this phrase, which often means family. A gap near *family* or *death* can come from there.
- **عشق and دوست داشتن are not the same.** The Owner uses عشق for one special person, and دوست داشتن for a mother or pizza. We put them together because *love* covers both. So we can't say which of them makes a gap.
