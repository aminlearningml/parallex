# Corpora, Provenance & Licensing

> Status: **Chosen in [ADR-001](../adr/001-text-sources.md):** FineWeb2 and FineWeb, Wikipedia, and literature (Ganjoor and Project Gutenberg). Rows that neither ADR names are not in use. Checked 2026-12-24.
>
> **Also chosen, in [ADR-005](../adr/005-everyday-language.md):** personal blogs and forums from FineWeb2 and FineWeb, and film and TV talk that we only look at. Checked 2026-12-26.
>
> A license here covers the **collection**. The copyright of each web page stays with its author.

## Requirements Checklist
- [ ] **Native-first provenance:** Confirm text was originally written in the target language, not translated/dubbed/MT-generated.
- [ ] **Two independent sources per language:** Needed for the cross-corpus stability eval (different genres/platforms).
- [ ] **License clarity:** Document allowed uses (research, commercial, redistribution of excerpted proof sentences). Flag non-profit-only licenses explicitly.
- [ ] **No raw corpus commits:** Raw dumps stay in `data/raw/` (gitignored); commit only checksums, download scripts, and manifest metadata.

## Candidate Sources — Persian (`fa`)
| Source | Genre / Register | Native? | Size Est. | License | Commercial OK? | Notes / Risks |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| [FineWeb2](https://huggingface.co/datasets/HuggingFaceFW/fineweb-2) `fas_Arab` | Mixed web, 2013 to 2024 | Partly. See the [sample](../research/persian-sample.md) | 39.7 billion words | ODC-By 1.0, plus Common Crawl's terms | Collection: yes. Pages: check | Removes the half-space, so it is not an exact copy |
| [Persian Wikipedia](https://dumps.wikimedia.org/fawiki/) | Encyclopedia | Partly. Some edits are marked as translated | 1.1 million articles | CC BY-SA 4.0 | Yes, with credit and the same license | Few texts about feelings |
| [hmBlogs](https://huggingface.co/datasets/sbunlp/hmblogs-v3) | Personal blogs | Mostly, after a quick look | 6.8 billion tokens | **None found** | **Unknown** | No page addresses, so no provenance |
| [HPLT 3.0](https://huggingface.co/datasets/HPLT/HPLT3.0) `pes_Arab` | Mixed web, 2012 to 2024 | Not checked | 133 million texts | CC0 for the packaging | Collection: yes. Pages: check | Partly the same source as FineWeb2 |
| [Ganjoor](https://ganjoor.net/) | Literature, mostly poetry, about the 9th to 20th century | Mostly | Not checked | No single license. [Its FAQ](https://ganjoor.net/faq) says to check each work | Check each work | Data can be downloaded. Modern editions may have copyright |
| [Persian Wikisource](https://dumps.wikimedia.org/fawikisource/) | Old books and documents | Not checked | 35,040 pages | Check each work | Check each work | Small. Could add prose to Ganjoor's poetry |
| [Filimo subtitles](https://huggingface.co/datasets/PerSets/filimo-persian-asr) | Films and series, spoken style | Looks native. See the [check](../research/everyday-language.md) | 2.2 million words | Page says CC0. **The uploader probably doesn't own the films** | **Unknown** | No film name for a line, so no provenance |

## Candidate Sources — English (`en`)
| Source | Genre / Register | Native? | Size Est. | License | Commercial OK? | Notes / Risks |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| [FineWeb](https://huggingface.co/datasets/HuggingFaceFW/fineweb) | Mixed web | Not checked | Not checked | ODC-By 1.0, plus Common Crawl's terms | Collection: yes. Pages: check | Same makers and source as FineWeb2 |
| [English Wikipedia](https://dumps.wikimedia.org/enwiki/) | Encyclopedia | Not checked | 26 GB, compressed | CC BY-SA 4.0 | Yes, with credit and the same license | Few texts about feelings |
| [Project Gutenberg](https://huggingface.co/datasets/common-pile/project_gutenberg) | Literature, mostly old books | Partly. Includes translated books | 71,810 books | Public domain in the US | Check in other countries | Translated books must be tagged |
| [TV and film scripts](https://huggingface.co/datasets/sedthh/tv_dialogue) | Films and series, spoken style | Not checked | 36 million words, with stage directions | Page says MIT. **The uploader probably doesn't own the scripts** | **Unknown** | Every script has its title |

## Labeled Sentences (Tests Only)
These are **not** a corpus. We never learn from them or show them as proof sentences. They only test our Persian tools ([stack trial](../research/stack-trial.md)). Chosen in [ADR-003](../adr/003-tech-stack.md).

| Source | What it is | Size | License |
| :--- | :--- | :--- | :--- |
| [UD Persian PerDT](https://universaldependencies.org/treebanks/fa_perdt/index.html) | Sentences with grammar marked by linguists | 29,107 sentences | CC BY-SA 4.0 |
| [UD Persian Seraji](https://universaldependencies.org/treebanks/fa_seraji) | The same | 5,997 sentences | CC BY-SA 4.0 |
| [XL-WiC, Persian](https://huggingface.co/datasets/BramVanroy/xlwic_wn) | Two sentences with the same word. A label says if it means the same in both | 1,000 pairs: 400 used, 600 still closed | CC BY-NC 4.0, so **not for commercial use** |

The Owner agreed to XL-WiC on 2026-12-26, to test the AI reader ([result](../research/ai-reader-trial.md#5-two-meanings-of-one-word)). We don't put its sentences in Git.

## Dictionary (Lists of Meanings Only)
This is **not** a corpus either. It tells the AI reader which meanings a word can have. We never count its sentences or show them as proof. Chosen in [ADR-009](../adr/009-dictionary.md).

| Source | What it is | Size | License |
| :--- | :--- | :--- | :--- |
| [English Wiktionary](https://dumps.wikimedia.org/enwiktionary/), copy of 2026-12-01 | Meanings of English and Persian words, explained in English | 2.0 GB. We use 16,360 English words that have a Persian translation, and 17,520 Persian words | CC BY-SA 4.0 |

`parallex dictionary` makes the lists. On 2026-12-27 it found this:

| Our words | In the dictionary | With a normal meaning |
| :--- | :--- | :--- |
| 173 everyday words, English | 170 | 166 |
| 173 everyday words, Persian | 173 | 163 |
| 48 words and phrases of our ideas, English | 42 | 37 |
| 53 words and phrases of our ideas, Persian | 50 | 43 |

- **A normal meaning** leads to our word in the other language ([RFC-012](../rfcs/012-dictionary-reader.md)). Without one, the AI reader's answer is "can't tell".
- **Most missing words are forms,** such as *loved* and *children*, or phrases, such as خوش شانس. We don't add them by hand.
- **A missing link is not a missing word.** *Luck* is there, but not one of its translations is a word that we chose for luck.

## Sources for "One Word or Two" (Spelling Only)
These are **not** a corpus. They only say if two parts are one word, and are never proof. Chosen in [ADR-008](../adr/008-one-word-or-two.md). Not in use yet, because the design comes first.

| Source | What we take | License |
| :--- | :--- | :--- |
| [English Wiktionary](https://dumps.wikimedia.org/enwiktionary/) and [Persian Wiktionary](https://dumps.wikimedia.org/fawiktionary/) | If a pair has an entry | CC BY-SA 4.0 |
| [Persian Wikipedia](https://dumps.wikimedia.org/fawiki/) | How often a pair is joined, or has a half-space or a space | CC BY-SA 4.0 |

## Persian-Specific Normalization Notes (Verify in Spike)
- Arabic vs. Persian character variants (e.g., `ي`/`ی`, `ك`/`ک`)
- **Arabic passages in Persian texts**, such as verses, prayers and advertisements. About 3 in 100 texts have one, and they hold about 0.2% of all words (40,000 texts, 2026-12-25). We don't count them, but the original text keeps them. Persian words that came from Arabic, such as «کتاب», stay. How: [arabic.py](../../apps/engine/src/parallex/corpus/arabic.py)
  - A passage is a row of Arabic words with no Persian between them. At least three of them must be clearly Arabic.
  - Known limit: a short verse is easy to miss. In a test with Arabic sentences put into Persian texts, we removed 89% of the words of long ones (13 words or more), 78% of 7 to 12 words, and 54% of 4 to 6 words
  - Known limit: Arabic names and book titles inside Persian sentences are sometimes removed too
- Zero-width non-joiner / half-space (`ZWNJ`, U+200C) consistency
- Formal written vs. colloquial spoken register mismatch
- Diacritics, digits (`۰-۹` vs `0-9`), punctuation, and compound verbs / morphology

## Anchor Pair Sources
| Source | Pair Count | Quality / Bias Notes | License |
| :--- | :--- | :--- | :--- |
| [Our own list](../../apps/engine/word-lists/README.md) | 173 | Written by Claude. Words with a strong second meaning were removed ([word check](../research/word-check.md)) | Our own work. This repo has no license yet |

## ~100 Ideas Plan
- **Known-tight controls:** numbers, kinship/family words, basic physical terms
- **Expected-divergent targets:** emotions, social norms, time/hospitality/duty concepts
- *Idea list file TBD.*
