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
