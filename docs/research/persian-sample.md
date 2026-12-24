# Persian Sample: How Much Is Translated?

> Checked 2026-12-24 for [ADR-001](../adr/001-text-sources.md). This is an estimate to help choose texts. It is not a Parallex result, and not proof of any difference.

## Answer
Out of 100 random Persian web texts:

| Group | Texts | Added up | Likely range for the whole corpus | Share of words, added up |
| :--- | ---: | ---: | :--- | ---: |
| Clearly translated | 6 | 6 | 3 to 13% | 11% |
| Looks translated, no proof | 12 | 18 | 12 to 27% | 27% |
| Can't tell | 15 | 33 | 25 to 43% | 51% |
| Looks native | 67 | 100 | | 100% |

**How to read it:** about 1 in 5 texts is probably translated. It is at least 6 in 100, and if every "can't tell" text were translated, it would be 33 in 100. The share of words is higher because the translated texts are longer than average.

The range (95%, Wilson) covers only the luck of picking 100 texts. It does not cover wrong judgements.

## How We Did It
1. **Picked** 100 random positions out of 58,843,652 texts in [FineWeb2](https://huggingface.co/datasets/HuggingFaceFW/fineweb-2), `fas_Arab`, `train`, version `af9c13333eb9`. In Python: `random.seed(20261224); random.sample(range(58843652), 100)`.
2. **Read** the start, middle and end of each text, and more of the unclear ones.
3. **Opened** the original page in Common Crawl for 77 of them, to look for translator names and other signs. The rest failed, mostly because the site started to refuse our requests.
4. **Sorted** them:
   - *Clearly translated:* it names a translator, says it is a translation, belongs to a site that is copied into many languages, is a two-language dictionary, or still has text from the English original.
   - *Looks translated:* sentences built like English, or a report that closely follows a foreign article.
   - *Can't tell:* foreign news, book pages, or mixed spam pages.

## A Native Speaker's Check
The Owner, a native Persian speaker, read one or two sentences from 6 of the texts, before seeing Claude's answers.

| Text | Claude | Native speaker |
| :--- | :--- | :--- |
| 1. Self-help, about trauma | Looks translated | Persian |
| 2. Self-help, about privacy | Can't tell | Translated |
| 3. Message for Journalists' Day | Native | Persian |
| 4. Health, about blood pressure | Looks translated | Translated |
| 5. Literary text | Can't tell | Persian |
| 6. Sociology book, **says it is a translation** | Clearly translated | Not sure |

- **Same answer:** texts 3 and 4.
- **Different answer:** text 1. Elsewhere on that page it talks about "the recent floods around England", which points to a translation. The native speaker did not see that part.
- **Text 6 is a known translation, and it was not clear from one sentence.** So how a sentence sounds is not enough to find translated text. The whole page and its source matter too.

Six short passages can't tell us how often Claude is right, so the numbers above stay the same.

## Other Things We Saw
- **The half-space is gone.** Persian joins parts of a word with an invisible character (U+200C). It is in 69 of the 77 original pages and in none of the 100 FineWeb2 texts.
- **Translated text gathers in some topics:** health, beauty, technology and self-help. Local news, official notices and shops look mostly native.
- **Spam:** at least 2 pages mix sentences from unrelated texts.
- **Dari:** at least 1 text is in Dari, the Persian of Afghanistan.
- **Persian Wikipedia:** its edit tags list 94,414 edits made with the translation tool, and it has 1,117,425 articles. If each edit is one article, that is about 8%. Articles translated without the tool are not counted.
- **hmBlogs:** in 40 random texts we saw mostly personal posts, poems and quotes, and few signs of translation. We only skimmed these.

## What This Can't Show
- **Claude, an AI, judged the texts.** A native speaker checked short parts of only 6 of them.
- Good human translation leaves few signs, so the real share can be higher.
- It does not say which language a text was translated from. Most signs point to English, but not all.
- 100 texts are too few to say anything about one topic or one website.
- We did not check English text.
