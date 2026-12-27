# Trial: Combined Words

> Done on 2026-12-27 for [ADR-008](../adr/008-one-word-or-two.md). We scored no idea and changed nothing in the Engine.

**The question:** which free source can say that two parts, such as تخم + مرغ, are one word?

## How We Tested
- **The answers** come from two sets of sentences labeled by linguists, [PerDT](https://universaldependencies.org/treebanks/fa_perdt/index.html) and [Seraji](https://universaldependencies.org/treebanks/fa_seraji) (CC BY-SA 4.0). Two parts with a half-space in one word count as **combined**. Two nouns, names, adjectives or adverbs next to each other count as **separate**.
- **Dictionary:** the pair has an entry in the English or Persian [Wiktionary](https://dumps.wikimedia.org/enwiktionary/) (December 2026).
- **Spelling:** a sample of 46.5 million words from [Persian Wikipedia](https://dumps.wikimedia.org/fawiki/) (December 2026). The pair is combined if it appears at least 5 times, at least half of those are joined or have a half-space, and at least 3 have the half-space. The last rule is there because شیر از is not شیراز.

## Results
| Way | Combined words found, PerDT | Seraji | Separate pairs called combined, PerDT | Seraji |
| :--- | ---: | ---: | ---: | ---: |
| Dictionary | 42% | 37% | 3.2% | 3.8% |
| Spelling | 69% | 56% | 0.1% | 0.5% |
| One of the two | 77% | 61% | 3.3% | 4.2% |

With all three answers of ADR-008 (a pair is "two words" if it has no entry and more than half of 5 or more uses in Wikipedia have a space):

| What the linguists say | Set | One word | Two words | Unclear |
| :--- | :--- | ---: | ---: | ---: |
| Combined | PerDT | 77% | 7% | 16% |
| Combined | Seraji | 61% | 17% | 22% |
| Separate | PerDT | 3% | 31% | 66% |
| Separate | Seraji | 4% | 38% | 58% |

## What We Learned
- **"Unclear" is common for separate pairs.** Most possible pairs are rare, so our sample of Wikipedia has fewer than 5 uses. All of Wikipedia would help, but we didn't measure how much.
- **Linguists don't always agree.** We took the combined words of one set that also appear in the other. The other set mostly writes them as two words in 21 of 528 cases (PerDT's words in Seraji) and 48 of 497 (Seraji's words in PerDT). تخم مرغ and رئیس جمهور (president) are examples.
- **The grammar program can't settle nouns.** It learned from these two sets. They have a label for verbs of two words, but hardly any for combined nouns.
- **Many "mistakes" are not clear mistakes,** such as نقل قول (quotation) and قند خون (blood sugar). Claude read a sample of them, no linguist did.

## Some Words
| Pair | Dictionary | Spelling | Result |
| :--- | :--- | :--- | :--- |
| پنج شنبه (Thursday) | Yes | Combined | One word |
| وحشت زده (terrified) | No | Combined | One word |
| شیر آب (tap) | Yes | With a space | One word |
| شیر گرم (warm milk) | No | With a space | Two words |
| شیر برنج (rice pudding) | No | 10 joined, 8 with a space, none with a half-space | **Unclear** |

## Limits
- Claude chose the limits for the spelling, and this is one trial, not an exam.
- The labeled sentences and Wikipedia are edited texts. Our web texts are messier.
- We didn't test English or any other language.
