# Stack Trial: Which Tools Can Do the Job?

> Done 2026-12-25 for [ADR-003](../adr/003-tech-stack.md). A small trial to help choose tools. It is not a Parallex result.

## Test 1: Compound Verbs
A Persian verb is often two words, and other words can stand between them. We need to find دوست داشتن, صبر کردن and دل گرفتن as one unit.

**The exam:** 35,104 Persian sentences where linguists marked the grammar, from [PerDT](https://universaldependencies.org/treebanks/fa_perdt/index.html) and [Seraji](https://universaldependencies.org/treebanks/fa_seraji) (CC BY-SA 4.0). In the part of PerDT we counted, about 17% of the compound verbs have another word in between.

**The rule:** Hazm cleans the text and finds the verb's base form. Then we look for the first word, with the right verb within the next 3 words.

| Compound verb | Found | Wrong matches |
| :--- | ---: | ---: |
| دوست داشتن | 142 of 143 | 2 |
| صبر کردن | 19 of 22 | 4 |
| به دل گرفتن (*to hold a grudge*) | 9 of 9 | 9 |

- **دوست داشتن:** the simple rule is enough here.
- **صبر کردن:** all 3 misses are the short forms کن and کند. Hazm did not recognize کن as a form of کردن. This looks easy to fix.
- *Corrected on 2026-12-26:* we first wrote دل گرفتن here, as if it were دلم گرفته (*I feel sad*). All 9 are another phrase ([phrase trial](phrase-trial.md)).
- **گرفتن with دل:** the rule can't see that in *دلم بهانه می‌گیرد* the verb belongs to بهانه, not to دل. This needs grammar.

## Test 2: Hazm on Its Own
Hazm 0.12.1 turned *میخوانم* into *می‌خوانم*, and *کتاب ها* into *کتاب‌ها*. It left *کتابها* uncut, and it does not join compound verbs.

**Speed:** about 180,000 words per second on one core, on real web texts from FineWeb2. The tokenizer must be created once and reused. The library's shortcut function was about 100 times slower.

## Test 3: The Same Count in Two Databases
We counted which words stand within 5 words of each other, for 60 words and 240 anchor words, in 24 million made-up words. Both gave the same answer.

| Database | Time |
| :--- | ---: |
| DuckDB 2.0.1 | 0.12 seconds |
| Postgres 16, with an index | 1.9 seconds |

## What This Can't Show
- The labeled sentences are mostly edited text. Blogs and forums are probably harder.
- There are few examples of صبر کردن, and only one of دلم گرفته, so those numbers are rough.
- We did not test a grammar tool or spaCy.
- The database test used made-up words on one small machine. Someone who knows Postgres well could make it faster.
