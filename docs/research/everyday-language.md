# Everyday Language Check

> A small check by Claude on 2026-12-26 for [ADR-005](../adr/005-everyday-language.md). Claude, an AI, judged the texts. A native speaker has not checked them yet.

## How Much Text Does the Engine Need?
We gave the Engine more and more random web texts, not filtered for translations. Then we counted how many of 126 practice words it saw clearly (self-match of at least 0.4).

| Words in the texts | Persian: clear | English: clear |
| ---: | ---: | ---: |
| 2 million | 26 of 126 | 22 of 126 |
| 7 million | 61 of 126 | 61 of 126 |
| 19 million | 101 of 126 | 97 of 126 |
| **Films and series: 2.2 million (`fa`), 7.2 million (`en`)** | **20 of 126** | **28 of 126** |

In the last row, each part of an episode counts as one website. Parts of one episode are alike, so this row may even look too good.

## Films and Series
**Persian:** [Filimo](https://huggingface.co/datasets/PerSets/filimo-persian-asr), subtitles from an Iranian streaming service.

- **It looks made in Persian.** The list has 555 videos under 141 names, such as یاغی, شهرزاد and درباره الی. We recognized no foreign title. We also read a few lines of about 55 videos, and all looked Iranian.
- **It is spoken language.** The everyday form رو comes 31,786 times, and the written form را 2,513 times. In a sample of blogs and forums it is the other way round: 3,977 and 24,896. This is a rough sign, because رو has other meanings too.
- **It is small.** 58 of 477 videos were mostly copies. Without them it has 2.2 million words. ترس comes 157 times.
- **We can't name the film.** The numbers in the list of titles don't match the numbers of the lines.
- **It is not daily life.** The biggest titles are a drama at a royal court, comedies and crime series.

**English:** [TV and film scripts](https://huggingface.co/datasets/sedthh/tv_dialogue). *Friends*, *The Office*, *Doctor Who* and *Star Trek* have about 7.2 million spoken words. The film scripts have more, but mixed with stage directions.

**Rights:** the pages say CC0 and MIT. The uploaders probably don't own the films, so these labels may not cover the text.

## Looking Up Words in Films
Added on 2026-12-27 for [RFC-011](../rfcs/011-film-look-up.md). We only counted, with the 126 practice words and no hard idea. Copies are out, so there are 419 Persian videos.

**Single words are easy to find.** 125 of 126 are in at least 5 videos, and 104 in at least 20. This says nothing about their meaning.

**Films use spoken spelling.** Number of videos with each form:

| | Written | Spoken | One of the two |
| :--- | ---: | ---: | ---: |
| house | خانه: 103 | خونه: 361 | 379 |
| street | خیابان: 20 | خیابون: 131 | 145 |
| bread | نان: 27 | نون: 124 | 141 |
| sky | آسمان: 19 | آسمون: 61 | 76 |

**Two words close together are hard to find.** For each practice word we took the 3 anchor words that are most special to it in our web texts. Then we looked for them at most 5 words apart in the films.

| In two or more videos | Persian | English |
| :--- | ---: | ---: |
| 378 pairs that are strong on the web | 29% | 56% |
| About 735 random pairs | 6% | 16% |

So if a pair is missing in films, that tells us almost nothing.

## Blogs and Forums
We read 96,000 random texts per language from FineWeb2 and FineWeb, and looked at the known blog and forum websites.

| | Persian | English |
| :--- | ---: | ---: |
| Texts from blogs and forums | 3,909 | 1,624 |
| Of those, personal by our rule | 867 | 687 |
| Personal words, of all words | 0.93% | 0.62% |

- **The problem:** without a rule, only about 7 of 25 Persian texts were personal. The others were news, advertisements and articles.
- **The rule we tried:** count words such as من, دلم and رفتم, or *I* and *my*. Keep a text when they are at least 2 in 100 words in Persian, or 3 in 100 in English.
- **What we saw:** we read a part of 20 kept texts per language. About 14 of 20 looked personal in Persian. The mistakes were forum buttons, invented stories and technical posts. In English most were in the first person, but many were about hobbies or technology.
- **What we don't know:** we chose the limits on these same texts, so the rule needs a real exam. We also miss blogs with their own address.

## What We Left Out
| Source | Why |
| :--- | :--- |
| [Subkade subtitles](https://huggingface.co/datasets/FarhanFarsi/subkade-persian-subtitles-lm), 463 million words | The titles we saw are foreign, so the Persian is translated |
| [Persian YouTube](https://huggingface.co/datasets/PerSets/youtube-persian-asr), 3.4 million words | Mostly people who explain something, and some retell foreign stories. In the texts we read, titles and lines didn't fit together |
| X | Reading costs about [$5,000 for a million posts](https://api.sorsa.io/blog/twitter-api-pricing-2026). We could not open X's own page to check |
| Bluesky | About 1,300 Persian posts in 7.9 million |
| Telegram | Its terms forbid use for AI and machine learning ([ADR-001](../adr/001-text-sources.md#social-media)) |
| [Recorded phone calls](https://catalog.ldc.upenn.edu/LDC2019T11) | The best kind of talk, but it needs a paid license |
