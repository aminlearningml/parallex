# Words for Luck

> Chosen on 2026-12-26, before anyone saw a score for luck. This page has no result about the languages.

## The Words
The rule is the same as for [fear](fear-words.md): 20 random uses, one per website, in our `native` texts. A word stays only if at least 15 of the 20 have the meaning. Claude, an AI, read them.

| Word | Means luck | What the others were | |
| :--- | ---: | :--- | :--- |
| **خوش شانس** (lucky) | 16 of 20 | From the [blind reading](phrase-trial.md) | in |
| **بد شانس** (unlucky) | 20 of 20 | From the same reading | in |
| **luck** | 19 of 20 | A song title | in |
| **lucky** | 18 of 20 | Names of casinos | in |
| **unlucky** | 19 of 20 | | in |
| **شانس** alone | 6 of 20 | 13 mean "chance", as in شانس موفقیت (chance of success) | out |
| **بخت** | about 8 of 20 | خانه بخت (getting married), and names | out |
| **اقبال** | 1 of 20 | Mostly "public interest", and names | out |
| **fortune** | about 7 of 20 | Money, and Fortune 500 | out |

خوش شانس and بد شانس are phrases. Their cards count the other forms too, such as خوش شانسی ("being lucky") and بد شانسی ("bad luck"), and the spelling as one word ([RFC-008](../rfcs/008-phrases.md)). In English, *luckier* and *luckiest* count as *lucky*, and *unluckier* and *unluckiest* as *unlucky*. We read *luckier* (20 of 20) and *luckiest* (18 of 20). *Unluckier* and *unluckiest* are too rare to read.

## The Same Kinds of Words in Both Languages
RFC-008 asks for this table, so that a gap doesn't come from our lists.

| Kind | English | Persian |
| :--- | :--- | :--- |
| What a person is | lucky, unlucky | خوش شانس، بد شانس |
| The thing itself | luck | خوش شانسی، بد شانسی, as forms of the phrases |
| **Only in English** | "Good luck!", a wish. It counts as *luck* | The usual Persian wish is موفق باشید ("be successful"), and it doesn't count |
| Left out | luckily, fortunate, fortune | شانس alone، بخت، اقبال، خوشبختانه |

**So a gap can come from our list,** above all from "Good luck!" and from شانس alone. If a gap is near one of these, we say so.

## Translated Texts Can Hide a Gap
We checked if luck in Persian is often translated, before counting it. The numbers are rough: that reading was not good enough to pass its own test ([filter check](filter-check.md)).

- In the texts of the strict filter, خوش شانس looked translated about as often as everyday words.
- In the texts that only the simple rule keeps, it looked translated about twice as often as everyday words: 27 of 40, against 12 of 40.

A translated text makes Persian look more like English. So it can hide a gap that is real, but it is unlikely to make a gap that isn't.

## How We Will Read the Result
We fix this before we count:

1. We count luck **once**, with both filters. A big gap counts only if both show it ([RFC-004](../rfcs/004-how-big-a-gap.md)).
2. **If there is no big gap, we say "can't tell".** We don't say that luck is the same in both languages.
3. If a word is under the self-match limit of 0.4, that direction is "can't tell" too. We don't touch the limit. This is likely: there are only about 1,600 uses of the Persian phrases with the strict filter, and about 400 of *unlucky* in English.

## Enough Text?
**Not at first.** We counted luck once on 2026-12-26, with 1,200 Persian and 400 English blocks. The answer was **"can't tell"**, in both directions. We saw too little of three words: with the strict filter their self-match was under our limit of 0.4.

| | luck | lucky | unlucky | خوش شانس | بد شانس |
| :--- | ---: | ---: | ---: | ---: | ---: |
| First texts, strict filter | 0.64 | 0.56 | **0.21** | **0.35** | **just under 0.40** |

Our rule is to add text, and not to lower the limit. نگران, a word for [worry](worry-words.md), was also just under it, with 0.38. By a rough estimate, خوش شانس needs about 1.25 times the Persian text, and *unlucky* about 2.5 times the English. So we now read 2,400 Persian and 1,000 English blocks. We chose these numbers before we counted again, and we counted worry and luck once more.

**Luck is still "can't tell".** With the strict filter, خوش شانس is at 0.16 and *unlucky* at 0.07. **Our estimate was wrong.** For rare words this number jumps a lot: when we take half of the websites by chance, خوش شانس gets anything from 0.07 to 0.27. So the first 0.35 was partly chance. All four words for worry are now over the limit.

We stop with luck for now. For the next idea we first look at how clearly we see each word, before anyone sees a gap ([patience](patience-words.md)).

## What This Can't Show
- Nobody has checked Claude's reading. Some uses were unclear.
- Persian has other ways to speak about luck, such as شانس آوردن ("to be lucky"). We don't count them yet.
- Some of these texts are about betting. We measured it for خوش شانس: about 1 in 18 with the strict filter.
