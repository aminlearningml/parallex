# Real Runs

Every real run of the [known-answer eval](validation-and-claims.md) is written down here, also when it fails. The rules and the lock are in [RFC-001](../rfcs/001-first-run.md).

| Run | Date | Everyday words (needed: 40 of 50) | Easy ideas (needed: 3 of 5) | Result |
| ---: | :--- | ---: | ---: | :--- |
| 1 | 2026-12-25 | 46 | 5 | **Passed** |

## Run 1, 2026-12-25
**For 46 of 50 everyday English words, the correct Persian word is in the top 5 of 246.** The practice run on the same texts passed first. The exam was opened once.

- **How sure can we be?** With 46 of 50, the real share is probably between 81% and 97% (95%, Wilson). Related words can fail together, so this is less exact than it looks.
- **What it means:** the Engine finds known answers in these texts. It says nothing about how people think, and nothing yet about the hard ideas, such as *love*.
- **The texts:** about 107 million English and 113 million Persian words, only from texts marked `native`. The filter for translated texts was checked on 10 texts, and its last version on none ([filter check](filter-check.md)). Translated texts that slipped through can make this eval look better than it is.

### The Mistakes
| Word | Correct | Place | What came first | What we think happened |
| :--- | :--- | ---: | :--- | :--- |
| law | قانون | 11 | همسر (spouse), زندان (prison), برادر (brother) | We cut *mother-in-law* into three words, so *law* stands near family words. In these texts at least 940 of 31,243 uses are like that |
| bank | بانک | 6 | شرق (east), اروپا (Europe), غرب (west) | *Bank* is also the side of a river, and *West Bank* is a place. «بانک» is neither |
| street | خیابان | 8 | جنوب (south), شهر (city), شرق (east) | Words about places are used alike |
| child | کودک | 6 | پسر (boy), مادر (mother), دختر (girl) | Words about family are used alike |

The first two have a clear cause, but we have not proven it by fixing them. **If we fix them, these words can't show that the fix works,** because we have seen their answers. That needs new words.

*Mom* and مامان are only reported: place 9, with مادر (mother) first.

**Settings:** seed 20261225, code `edabd67c7ff9`, word lists `97cb78e07a1a`. The corpus versions are:
- English: `HuggingFaceFW/fineweb@9bb295ddab0e05d785b879661af7260fed5140fc`, ODC-By 1.0
- Persian: `HuggingFaceFW/fineweb-2@af9c13333eb981300149d5ca60a8e9d659b276b9`, ODC-By 1.0

### Everyday Words
| English | Persian | Place | Score | Self-match | Mark |
| :--- | :--- | ---: | ---: | ---: | :--- |
| bank | بانک | 6 | 0.39 | 0.85 | WRONG |
| child | کودک | 6 | 0.50 | 0.78 | WRONG |
| law | قانون | 11 | 0.33 | 0.64 | WRONG |
| street | خیابان | 8 | 0.41 | 0.83 | WRONG |
| beautiful | زیبا | 1 | 0.71 | 0.87 | right |
| big | بزرگ | 1 | 0.38 | 0.82 | right |
| blood | خون | 1 | 0.81 | 0.84 | right |
| body | بدن | 1 | 0.67 | 0.85 | right |
| china | چین | 1 | 0.62 | 0.76 | right |
| city | شهر | 1 | 0.74 | 0.89 | right |
| coach | مربی | 1 | 0.64 | 0.72 | right |
| cold | سرد | 1 | 0.68 | 0.81 | right |
| computer | کامپیوتر | 1 | 0.73 | 0.84 | right |
| doctor | پزشک | 1 | 0.67 | 0.80 | right |
| east | شرق | 1 | 0.81 | 0.94 | right |
| eight | هشت | 3 | 0.60 | 0.79 | right |
| electricity | برق | 1 | 0.44 | 0.64 | right |
| europe | اروپا | 1 | 0.83 | 0.85 | right |
| family | خانواده | 1 | 0.58 | 0.86 | right |
| father | پدر | 2 | 0.58 | 0.84 | right |
| fish | ماهی | 1 | 0.74 | 0.82 | right |
| glass | شیشه | 1 | 0.58 | 0.75 | right |
| government | دولت | 3 | 0.36 | 0.87 | right |
| hair | مو | 1 | 0.67 | 0.77 | right |
| hospital | بیمارستان | 1 | 0.72 | 0.80 | right |
| kitchen | آشپزخانه | 1 | 0.66 | 0.81 | right |
| liver | کبد | 3 | 0.71 | 0.70 | right |
| meat | گوشت | 2 | 0.81 | 0.88 | right |
| new | جدید | 1 | 0.44 | 0.85 | right |
| north | شمال | 4 | 0.70 | 0.90 | right |
| pain | درد | 1 | 0.66 | 0.74 | right |
| parliament | مجلس | 1 | 0.55 | 0.69 | right |
| percent | درصد | 1 | 0.69 | 0.82 | right |
| rain | باران | 1 | 0.81 | 0.85 | right |
| rice | برنج | 1 | 0.64 | 0.74 | right |
| river | رودخانه | 1 | 0.74 | 0.85 | right |
| room | اتاق | 1 | 0.56 | 0.76 | right |
| sea | دریا | 1 | 0.65 | 0.79 | right |
| sister | خواهر | 1 | 0.71 | 0.67 | right |
| snow | برف | 1 | 0.76 | 0.87 | right |
| summer | تابستان | 1 | 0.82 | 0.84 | right |
| sun | خورشید | 2 | 0.64 | 0.74 | right |
| tea | چای | 1 | 0.59 | 0.65 | right |
| team | تیم | 1 | 0.76 | 0.91 | right |
| two | دو | 3 | 0.56 | 0.83 | right |
| university | دانشگاه | 1 | 0.65 | 0.89 | right |
| war | جنگ | 1 | 0.69 | 0.80 | right |
| week | هفته | 2 | 0.62 | 0.86 | right |
| west | غرب | 1 | 0.82 | 0.88 | right |
| year | سال | 1 | 0.69 | 0.95 | right |

### Easy Ideas
| English | Persian | Place | Score | Self-match | Mark |
| :--- | :--- | ---: | ---: | ---: | :--- |
| bread | نان | 2 | 0.69 | 0.69 | right |
| mother | مادر | 1 | 0.73 | 0.86 | right |
| night | شب | 1 | 0.67 | 0.84 | right |
| three | سه | 1 | 0.69 | 0.84 | right |
| water | آب | 1 | 0.85 | 0.91 | right |

### Reported Only
| English | Persian | Place | Score | Self-match | Mark |
| :--- | :--- | ---: | ---: | ---: | :--- |
| mom | مامان | 9 | 0.55 | 0.45 | WRONG |

### Everyday Words That Don't Count (Spare, or Not Enough Text)
| English | Persian | Place | Score | Self-match | Mark |
| :--- | :--- | ---: | ---: | ---: | :--- |
| young | جوان | 8 | 0.51 | 0.71 | WRONG |
| language | زبان | 1 | 0.62 | 0.82 | right |
| minute | دقیقه | 2 | 0.56 | 0.75 | right |
| morning | صبح | 5 | 0.43 | 0.81 | right |
| pressure | فشار | 1 | 0.74 | 0.84 | right |
| school | مدرسه | 1 | 0.60 | 0.78 | right |
| test | آزمایش | 1 | 0.53 | 0.57 | right |
| weight | وزن | 1 | 0.59 | 0.76 | right |
| winter | زمستان | 1 | 0.84 | 0.88 | right |

## Exam for Ideas With Several Words, 2026-12-25
**Failed: 11 of 20 words earned their place, and we needed 14.** The rules are in [RFC-003](../rfcs/003-several-words-per-idea.md), and the words in [exam words](exam-words.md). The practice run on the same texts passed first. The exam was opened once.

- **How sure can we be?** With 11 of 20, the real share is probably between 34% and 74% (95%, Wilson). The two words of an idea can fail together, so this is less exact than it looks.
- **What it means:** we can't yet trust the Engine to tell the right words of an idea from other words. So no hard idea is shown.
- **These words are used up.** We have seen their answers, so they can't show that a fix works. That needs new words.

### What We Think Happened
**The way we marked the swaps likes words with strong links.** Some words, such as درخت (tree), are strongly linked to many bridge words. Others, such as *plan*, stand near everything, so all their links are weak. We only asked "what is still missing?". A strong word fills many gaps by luck, and a weak word fills few, even when it is the right one.
- In the rows marked WRONG, half of the words that came first have stronger links than 85% of the words on their list.
- *Plan* has weaker links than every other English word on our lists, and وضعیت than 94% of the Persian ones.
- With practice words we see the same: weak words lose their place more often. When we compare one word with one word, as in run 1, weak words do almost as well as the others. So a weak word is not a bad word. Our marking was unfair to it.

We found this **after** we saw the answers, so it is not a proven cause. The rule itself, "missing only if every word lacks it", has the same weak spot: a language whose words have stronger links seems to have more of everything. A fix needs a new design, and a new exam.

**Settings:** seed 20261225, code `1567e644c1b2`, word lists `93fb7e4c5813`. The corpus versions are the same as in run 1.

### The Words That Count
| One word, two jobs | We kept | We tested | Place | Needed | What came first | Mark |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- |
| bill | قبض | لایحه | 5 of 247 | 12 | مجلس, رئیس, دیروز | right |
| bill | لایحه | قبض | 1 of 247 | 12 |  | right |
| state | وضعیت | ایالت | 1 of 247 | 12 |  | right |
| state | ایالت | وضعیت | 170 of 247 | 12 | علم, دانشگاه, هنر | WRONG |
| cabinet | کابینه | کابینت | 1 of 247 | 12 |  | right |
| cabinet | کابینت | کابینه | 2 of 247 | 12 | وزیر | right |
| orange | نارنجی | پرتقال | 35 of 247 | 12 | درخت, آسمان, چای | WRONG |
| orange | پرتقال | نارنجی | 25 of 247 | 12 | آسمان, درخت, رقص | WRONG |
| turkey | بوقلمون | ترکیه | 1 of 247 | 12 |  | right |
| turkey | ترکیه | بوقلمون | 22 of 247 | 12 | شیر, میوه, گرم | WRONG |
| party | مهمانی | حزب | 1 of 247 | 12 |  | right |
| party | حزب | مهمانی | 1 of 247 | 12 |  | right |
| هوا | weather | air | 1 of 191 | 9 |  | right |
| هوا | air | weather | 5 of 191 | 9 | winter, temperature, cold | right |
| طرح | design | plan | 186 of 191 | 9 | beautiful, white, horse | WRONG |
| طرح | plan | design | 51 of 191 | 9 | beautiful, white, horse | WRONG |
| آموزش | education | training | 25 of 191 | 9 | horse, poem, bird | WRONG |
| آموزش | training | education | 2 of 191 | 9 | teacher | right |
| باز | again | open | 43 of 191 | 9 | mouth, smile, baby | WRONG |
| باز | open | again | 62 of 191 | 9 | baby, kiss, smile | WRONG |

### Spare Words
| One word, two jobs | We kept | We tested | Place | Needed | What came first | Mark |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- |
| cup | فنجان | جام | 50 of 247 | 12 | گل, آسمان, گرم | WRONG |
| cup | جام | فنجان | 5 of 247 | 12 | چای, قهوه, گرم | right |

## Second Exam for Ideas With Several Words, 2026-12-25
**Passed: 14 of 20 words earned their place, and we needed 14.** The rules are in [RFC-003](../rfcs/003-several-words-per-idea.md), and the words in [exam words](exam-words.md). They were new words, and the way we mark had changed after the first exam. The practice run on the same texts passed first. The exam was opened once, by the Owner.

- **How sure can we be?** Not very. One word less, and it would have failed. The real share is probably between 48% and 85% (95%, Wilson). The two words of an idea can fail together, so this is less exact than it looks.
- **What it means:** in these texts, the Engine can often tell the right words of an idea from other words. By luck, about 1 of 20 would be right.
- **What it doesn't mean:** that a list of words is complete, or that a difference is true. About 1 in 3 words was still wrong. It says nothing about how people think.
- **It was our second try.** The first exam failed. Two tries give more chances to pass than one.
- **These words are used up.** We have seen their answers, so they can't show that a next fix works.

*Bug* didn't count: the Engine saw too little of *bug* and باگ. So the first spare, روشن, took its place, as we had agreed before.

### The Mistakes
**Five of the six wrong words belong to three Persian words: پخش, بسته and روشن.** Before the exam we wrote down that exactly these three have [a third job](exam-words.md): پخش is also "spread", بسته is also "depending on", and روشن is also "switched on". The English side had no word for that job.

We think that is why they failed: a third job that no word covers makes the other words fit worse. It is **not proven**. But it is a warning for the hard ideas: a word that is missing from our list can look like a difference between the languages.

The sixth is کرسی (seat in a parliament), at place 14 where 12 was needed. We don't know why.

**Settings:** seed 20261225, code `44a54878883a`, word lists `511aa3ef3399`. After the exam we marked its words `used`, so the word lists have changed since. The corpus versions are the same as in run 1.

### The Words That Count
| One word, two jobs | We kept | We tested | Place | Needed | What came first | Mark |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- |
| nail | میخ | ناخن | 2 of 247 | 12 | پاسخ | right |
| nail | ناخن | میخ | 6 of 247 | 12 | پاسخ, کاغذ, سوال | right |
| port | پورت | بندر | 1 of 247 | 12 |  | right |
| port | بندر | پورت | 4 of 247 | 12 | اینترنت, برق, دوربین | right |
| seat | کرسی | صندلی | 1 of 247 | 12 |  | right |
| seat | صندلی | کرسی | 14 of 247 | 12 | قانون, سوال, مجلس | WRONG |
| penalty | پنالتی | مجازات | 1 of 247 | 12 |  | right |
| penalty | مجازات | پنالتی | 3 of 247 | 12 | سوال, پاسخ | right |
| سیاست | policy | politics | 1 of 191 | 9 |  | right |
| سیاست | politics | policy | 2 of 191 | 9 | question | right |
| حقوق | salary | rights | 1 of 191 | 9 |  | right |
| حقوق | rights | salary | 2 of 191 | 9 | respect | right |
| پخش | broadcast | distribution | 20 of 191 | 9 | film, question, internet | WRONG |
| پخش | distribution | broadcast | 16 of 191 | 9 | film, music, phone | WRONG |
| بسته | closed | package | 15 of 191 | 9 | question, fruit, answer | WRONG |
| بسته | package | closed | 129 of 191 | 9 | phone, egg, fruit | WRONG |
| نسخه | prescription | version | 1 of 191 | 9 |  | right |
| نسخه | version | prescription | 1 of 191 | 9 |  | right |
| روشن | clear | bright | 2 of 191 | 9 | color | right |
| روشن | bright | clear | 12 of 191 | 9 | phone, question, internet | WRONG |

### Spare Words
| One word, two jobs | We kept | We tested | Place | Needed | What came first | Mark |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- |
| mouse | موش | ماوس | 11 of 247 | 12 | حافظه, کلیه, اینترنت | right |
| mouse | ماوس | موش | 3 of 247 | 12 | کلیه, سوال | right |

### Not Enough Text
| One word, two jobs | We kept | We tested | Place | Needed | What came first | Mark |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- |
| bug | حشره | باگ | 17 of 247 | 12 | دما, برف, زمستان | can't tell: باگ, bug |
| bug | باگ | حشره | 5 of 247 | 12 | دما, برف, زمستان | can't tell: باگ, bug |

## Test: Reasons We Already Know, 2026-12-25
**Passed: 10 of 10, and 8 were needed.** This is the reading test of [RFC-005](../rfcs/005-proof-sentences.md), not a run of the known-answer eval.

We took one word away from an old exam idea, and that made a big gap. The Owner, a native Persian speaker, read 10 real sentences for each gap and named the missing word and the reason. Then we opened the answers.

| The idea | Missing word | Found |
| :--- | :--- | :--- |
| cabinet | کابینت | yes |
| cup | فنجان | yes |
| training and education | education | yes, *teaching* as second |
| bill | لایحه | yes |
| port | پورت | yes, درگاه as second |
| seat | صندلی | yes |
| open and again | open | yes |
| turkey | بوقلمون | yes |
| air and weather | air | yes |
| rights and salary | rights | yes, *law* as second |

- **What counts as found:** the first word that the Owner named is the word we took away.
- **What it shows:** 10 sentences picked by chance are enough for a person to see a reason that is really there.
- **What it doesn't show:** the Owner knew these words from the exams, so the test was a bit easy. Every gap had a reason, so we also don't know how often a reader sees one that isn't there. That is for eval E in the [validation plan](validation-and-claims.md).
- **Bad sentences:** the Owner called 2 of the 10 sentences for *port* spam. So some still get through the filter.

## Exam: The AI Reader, 2026-12-26
**Failed: 3 of 5 parts passed, and all 5 were needed.** This is the exam of [RFC-006](../rfcs/006-ai-reader.md). It asks if a free AI model on the Owner's computer can read sentences in place of the Owner. It was opened once, by the Owner's choice. Nobody read the questions before the marking.

| Part | Right | Needed | Result |
| :--- | ---: | ---: | :--- |
| 1. Hidden word: find the word that we took away | 7 of 16 | 13 | **FAILED** |
| 2. No reason: say so when sentences don't belong together | 10 of 10 | 9 | Passed |
| 3. Right reason: say yes | 33 of 50 | 40 | **FAILED** |
| 3. Wrong reason: say no | 50 of 50 | 48 | Passed |
| 3b. The other meaning of the word: say no | 47 of 50 | 45 | Passed |

**So the AI reader may not judge gaps.** It is careful, but it misses too much. It almost never accepts a wrong reason, but it refuses 1 in 3 right ones, and it finds the hidden word less than half of the time.

**What we saw in the mistakes,** after the marking. Claude read them, and no linguist checked this:
- **Hidden word, 9 mistakes.** Four times it saw no clear reason, where a word was really missing. Three or four answers were close, such as *light* for *bright*, or هیئت دولت for کابینه. With all of those counted as right, it would still be 11 of 16, so still too low.
- **Right reason, 17 mistakes.** About 10 are sentences where our label is open to discussion, such as *tooth and nail*, *cat and mouse* or a name. The others are plain mistakes, such as a *cabinet committee* or a ship at a *port*.
- **We changed no label and no limit.** We may not choose easier marks after we have seen the answers. Part 1 fails either way.

**Why the practice did not show this:** every practice used new sentences, but the same ten words. We improved the instructions on those words many times. The exam had other words. A later practice needs new words too, not only new sentences.

**What stays true:** the reader also passed 200 [labeled Persian pairs](ai-reader-trial.md#5-two-meanings-of-one-word). That test only asks if one word means the same in two sentences. The exam also asks for a missing word, and is harder.

**What happens now:** no gap of a hard idea is explained by this reader. These exam words are used up, so another exam needs new words.

**Settings:** the exam made its questions with the code of pull request 114, on web texts from the older, smaller settings (1,200 Persian and 400 English blocks). Model file `3eca3b8f6d7b`, llama.cpp build 13714, reader file `5f382b9659a0`, questions `a9295f8243d6`, answers `9e037069e6ff`.

## Exam: The Second AI Reader, 2026-12-27
**Failed: it found 21 of 30 hidden words, and 24 were needed.** This is the exam of [RFC-012](../rfcs/012-dictionary-reader.md). A dictionary lists the meanings of a word, a free AI model on the Owner's computer picks one, and the Engine counts. It was opened once, by the Owner's choice. Nobody read the questions before the marking.

| Part | Right | Needed | Result |
| :--- | ---: | ---: | :--- |
| 1. Pick a meaning ([small test](ai-reader-trial.md#6-picking-a-meaning-from-a-dictionary)) | 138 and 137 of 150 | 135 in each language | Passed before |
| 2. Hidden word | 21 of 30 | 24 | **FAILED** |
| 2. Of these, in English | 8 of 15 | 11 | **FAILED** |
| 2. Of these, in Persian | 13 of 15 | 11 | Passed |
| 3a. No reason: say so for a mixed page | 10 of 10 | 9 | Passed |
| 3b. The normal meaning: don't explain it away | 8 of 10 | 7 | Passed |
| 3b. Gaps rejected by mistake | 1 | at most 1 | Passed |

**So this reader may not judge gaps either.** The gaps that wait stay "seen, not explained". With 21 of 30, the real share is probably between 52% and 83% (95%, Wilson).

**What we saw in the mistakes,** after the marking. Claude looked at the counts, and no linguist checked this:
- **All 9 missed words are the careful kind of mistake.** The Engine claimed nothing. It never gave a wrong reason for a hidden word.
- **English was the weak side.** In 4 of the 7 English mistakes, many picks were meanings that the dictionary doesn't translate to Persian. Our rule claims nothing then. We added that rule to protect real gaps, and this is its price.
- **One normal page was explained away.** That is the dangerous mistake. The exam allowed one, but on only 10 pages we can't say how rare it is.
- **We changed no limit, word or rule** after we saw the answers.

**Good to know:** we changed the design of this test twice, after two failed practices. The third practice was a narrow pass. The reader also saw the real words, so this exam was easier than telling close meanings apart. It still failed.

**What happens now:** we stop with this reader. All its practice and exam words are used up. Another try needs a new design, new words and the Owner's yes. A better free model or a dictionary with more translations could be a reason for that.

**Settings:** the exam made its questions with the code of pull request 130. Model file `3eca3b8f6d7b`, llama.cpp build 13714, reader file `ca3a8c11429c`, questions `1370dd0f37e6`, answers `673147769d53`.
