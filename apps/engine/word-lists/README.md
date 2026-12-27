# The Word Lists

The Engine reads these files. GitHub shows each one as a table.

| File | Rows | What it is for |
| :--- | ---: | :--- |
| [anchors.csv](anchors.csv) | 173 | Anchor pairs: the bridge between the two languages. *Friend / دوست* went out on 2026-12-26, because دوست meant a friend in only 13 of 20 uses ([phrase trial](../../../docs/research/phrase-trial.md)) |
| [choices.csv](choices.csv) | 246 | The Persian words the Engine may choose from. A fixed list, so every run is equally hard |
| [practice.csv](practice.csv) | 126 | Pairs for building and fixing. We may look at these as often as we like |
| [everyday.csv](everyday.csv) | 59 | The main test. **For the real run only** |
| [easy.csv](easy.csv) | 5 | The easy ideas, for the quick look. **For the real run only** |
| [ideas.csv](ideas.csv) | 101 | Ideas with several words in a language (RFC-003). A word can be a phrase from `phrases.csv`, such as *afraid of* (RFC-008). `finding` is a hard idea. Now [fear](../../../docs/research/fear-words.md), [worry](../../../docs/research/worry-words.md), [luck](../../../docs/research/luck-words.md), [patience](../../../docs/research/patience-words.md), [love](../../../docs/research/love-words.md) and [sadness](../../../docs/research/sadness-words.md). `used` means: it was in an exam, so we have seen the answers. Now the words of the first exam, which **failed**, and of the second, which **passed**. A new exam needs new words. Why these: [exam words](../../../docs/research/exam-words.md) |
| [close-meanings.csv](close-meanings.csv) | 6 | Ideas with two meanings that are too close, such as *training* and *education*: one sentence can fit both. The AI exam doesn't use them for "the other meaning of the word". Claude chose them from the words alone, without looking at sentences of exam words |
| [third-meanings.csv](third-meanings.csv) | 6 | Words of past exams with a third common meaning that our two translations don't cover, such as حقوق as law. The AI exam and its practice don't use them for "a right reason". Claude chose them from the words alone, by looking up all 23 candidates in the English Wiktionary (version of 2026-12-01). The meanings are in our own words |
| [solved-puzzles.csv](solved-puzzles.csv) | 10 | Words that we took away for the reading test, and that the Owner has solved. The AI reader practices on these (RFC-006). Its exam uses the others |
| [forms.csv](forms.csv) | 186 | Other forms that count as an English word on the lists: *years* counts as *year*, and *colour* as *color*. The exam words in `ideas.csv` have none: we count them only in the spelling we read |
| [idea-forms.csv](idea-forms.csv) | 97 | Other forms that count as a word of a hard idea, in both languages: می‌ترسم counts as ترس, and *fears* as *fear* |
| [phrases.csv](phrases.csv) | 7 | The cards of the phrases, such as دوست داشتن (RFC-008): the first and second word, what may stand between them (`از *` is از with any one word), and what may not stand before. `about`: words that show that it is about someone or something. `job`: count it, take it out, or `not yet`, when it has not passed its tests. Then nothing uses it |
| [phrase-forms.csv](phrase-forms.csv) | 767 | The forms of the words on the cards: دارم for داشتن. A word on a card without forms here stands only for itself |
| [film-forms.csv](film-forms.csv) | 14 | How a word is written in Persian films, where people write as they speak (RFC-011). A word can be looked up there only when it is on this list, or has a card in `phrases.csv`. Now three everyday words with two meanings, to try it out. Forms that are also another word are left out, such as تیره (dark) |
| [translation-signs.csv](translation-signs.csv) | 9 | Signs that a text is translated, such as «مترجم:». Each has a real example, and a sentence that looks like it but isn't one. `teaches` says if the learned score may learn from it |
| [foreign-publishers.csv](foreign-publishers.csv) | 24 | Foreign publishers that write in many languages, such as Euronews. Their texts are never `native`. `home` is where they work from |
| [wikipedia-signs.csv](wikipedia-signs.csv) | 2 | Signs at the end of a Persian Wikipedia article that name another Wikipedia as its source (RFC-010). Such an article is left out |
| [wikipedia-translated.csv](wikipedia-translated.csv) | 48,834 | The numbers of Persian Wikipedia articles that were made with Wikipedia's translation tool. They are left out too. An article opens with its number: `https://fa.wikipedia.org/?curid=` and the number |
| [left-out-topics.csv](left-out-topics.csv) | 186 | Words that show that a text is about health, or is a porn page, in both languages. Such texts are left out. No word that we study or use as a bridge is on this list |
| [personal-sites.csv](personal-sites.csv) | 27 | Websites where people write about themselves (RFC-009). `blogs` are blog websites, `people` are forums about people's lives |
| [personal-words.csv](personal-words.csv) | 49 | Words that say "I", such as من, رفتم and *my*. A text with many of them is probably personal. No word that we study or use as a bridge is on this list |
| [personal-stories.csv](personal-stories.csv) | 6 | Words that say "this is a novel". A text with three of them at its start and end is left out of the personal texts |
| [arabic-or-persian.csv](arabic-or-persian.csv) | 7,298 | Words that are common in Arabic and rare in Persian (5,000), and the other way around (2,298). They find Arabic passages, such as verses, in a Persian text |

- **Source** (all lists but `forms.csv`, `phrase-forms.csv`, `arabic-or-persian.csv` and `wikipedia-translated.csv`): written by Claude, an AI, for this project. The Owner, a native Persian speaker, approves them by merging. No other word list was copied.
- **Source of `forms.csv`:** made by [make_forms.py](../tools/make_forms.py). spaCy 3.8.21 with the model `en_core_web_sm` 3.8.0 (both MIT license) read 30,000 of our FineWeb texts (ODC-By 1.0). A word that is on a list itself, such as *children*, always counts as itself. The Owner noticed that British spelling was missing. We looked for it in every word on the lists, and only *colour* and *aeroplane* needed it.
- **Source of `phrase-forms.csv`:** the forms of داشتن, کردن, نمودن, دادن and فرادادن are made with a rule, by [make_verb_forms.py](../tools/make_verb_forms.py). Claude wrote the others by hand. [check_labels.py](../tools/check_labels.py) compares the cards with the grammar that linguists marked.
- **Source of `arabic-or-persian.csv`:** made by [make_arabic_signs.py](../tools/make_arabic_signs.py). It counted the words of about 40,000 Persian and 40,000 Arabic texts in FineWeb2 (`fas_Arab` and `arb_Arab`, ODC-By 1.0). A word is a sign of one language when it is at least 10 times as common there. For Persian words that start with «ال», such as «والیبال», 3 times is enough. The Arabic texts are used for this list only. They are not a corpus.
- **Source of `wikipedia-translated.csv`:** made by [make_translated_articles.py](../tools/make_translated_articles.py) from the public files of [Persian Wikipedia](https://dumps.wikimedia.org/fawiki/) of 2026-11-01: the tags of the edits, and the edit history. It has the edits up to 2023-11-01, the date of our corpus version. The list has only numbers, no text.
- **Examples in `translation-signs.csv`:** Claude shortened most of them from pages in FineWeb2 and FineWeb (ODC-By 1.0), and wrote a few of the "not a sign" ones.
- **License:** our own work. This repo has no license yet, so the lists have none either.
- **Version:** the Git commit. Every run writes it down.
- **Which words may be a bridge:** see the [word check](../../../docs/research/word-check.md).
- `tests/test_word_lists.py` guards the rules, such as "no word of the 10 ideas is an anchor".
