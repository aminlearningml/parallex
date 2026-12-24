# Method Trial: Can We Compare "Heart" in Persian and English?

> Done 2026-12-24 for [ADR-002](../adr/002-comparison-method.md). A small trial to help choose a method. It is not a Parallex result.

## Texts
20,000 web texts per language, about 11 million words each: FineWeb2 (`fas_Arab`) for Persian and FineWeb (`CC-MAIN-2024-10`) for English. They are 200 blocks of 100 texts from random places. **Translated text was not removed.**

## Test 1: Two Ways to Connect the Languages
We used 239 anchor pairs, such as *blood / خون* and *mountain / کوه*. We hid one fifth of them at a time, and asked each method to find the right Persian word for the hidden English word, out of 239.

| Method | Right word first | Right word in the top five |
| :--- | ---: | ---: |
| **Anchor profile:** how strongly a word is linked to each anchor pair | 52% | 83% |
| **Rotation:** turn one language's word map to fit the other | 31% | 85% |

This is one small run with a simple version of each. It shows that the anchor profile is good enough to use, not that it is always better.

## Test 2: Real Words
A score near 1 means the two words are used alike. **Self-match** compares a word with itself in two random halves of its own texts, so it shows how much noise there is.

| Pair | Uses (`en` / `fa`) | Score | Self-match (`en` / `fa`) | What it means |
| :--- | ---: | ---: | ---: | :--- |
| heart / قلب | 2,453 / 1,567 | 0.66 | 0.70 / 0.73 | Used alike |
| heart / دل | 2,453 / 1,266 | 0.09 | 0.70 / 0.46 | Used differently |
| honor / آبرو | 377 / 29 | -0.05 | 0.20 / 0.17 | **Not enough text.** It doesn't even match itself |

**Numbers and family against emotions:** numbers and family scored higher on average. After we corrected for noise, the gap was gone. So this trial does not pass or fail our known-answer eval. It shows that the eval must correct for rare words.

## Test 3: The Owner's Guess About دل and قلب
The Owner, a native Persian speaker, guessed: قلب is more an object in the body, and دل is more a feeling. We wrote a list of body words and a list of feeling words before counting, and looked 5 words to each side. Each website counts once.

| Word | Websites | Body word nearby | Feeling word nearby |
| :--- | ---: | ---: | ---: |
| قلب | 671 | 36% (32 to 39) | 9% (7 to 11) |
| دل | 733 | 3% (2 to 4) | 17% (15 to 20) |
| heart | 1,380 | 18% (16 to 20) | 6% (5 to 8) |

The range (95%) covers only the luck of which websites we got. Then Claude read 50 random sentences for each Persian word, each from a different website:

| Use | قلب | دل |
| :--- | ---: | ---: |
| Body (for دل: the stomach) | 26 | 2 |
| Feeling or inner self | 15 | 31 |
| The middle of a place or thing (*در دل جنگل*, *قلب اروپا*) | 7 | 13 |
| A name, or another word | 2 | 4 |

- **The guess fits these texts**, but قلب is used for feelings too.
- **A use nobody guessed:** about 1 in 4 uses of دل mean "deep inside" a place or thing.

## What We Learned
- **One idea can need several words.** With only قلب, the difference above disappears.
- **One website can bend a result.** When every use counts, body words are near قلب 45% of the time. When each website counts once, it is 36%. Heart clinics repeat the word a lot.
- **The same spelling can be another word.** دل is also *Dell*, and *del* in names like Guillermo del Toro. About 3% of the uses were near a computer word. The counts in Test 3 leave those out, but not the names.

## What This Can't Show
- Claude, an AI, chose the anchor pairs and both word lists, and sorted the 50 sentences. A native speaker has not checked them.
- Most uses have no word from either list nearby, so the percentages are for comparing words, not for saying how often a word means a feeling.
- It describes Persian texts in this corpus, not what Persian speakers believe.
- We tried one idea closely. Others may behave differently.
