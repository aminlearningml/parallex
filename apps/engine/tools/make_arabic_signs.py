"""Makes word-lists/arabic-or-persian.csv: which words tell Arabic and Persian apart?

It counts words in Persian and in Arabic web texts, both from FineWeb2. A word is a sign of one
language when it is at least 10 times as common there as in the other. We only do this when the
rule changes. The Arabic texts are used for this list alone, and never become a corpus.

    python tools/make_arabic_signs.py ../../data/texts/fa.parquet
"""

import csv
import sys
import tomllib
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

from parallex.corpus import Source, read_blocks
from parallex.corpus.arabic import THE, WORD, one_form

ENGINE = Path(__file__).parent.parent
LISTS = ENGINE / "word-lists"
BLOCKS = 40  # About 1,000 texts each. The same amount for both languages.
SEED = 11
TIMES = 10
LOOKS_ARABIC_TIMES = 3
SIZES = {"arabic": 5000, "persian": 2000}  # Longer lists found only a little more.


def main(persian_texts: str) -> None:
    settings = tomllib.loads((ENGINE / "settings.toml").read_text(encoding="utf-8"))
    source = Source(**settings["corpora"]["fa"] | {"folder": "data/arb_Arab/train"})
    texts = pq.read_table(persian_texts, columns=["text"])["text"][: BLOCKS * 1000].to_pylist()
    arabic = count(page["text"] for block in read_blocks(source, BLOCKS, SEED) for page in block)

    ours = set()  # A word we study is never a sign of Arabic, such as «قسم».
    for name in ["anchors", "choices", "practice", "everyday", "easy"]:
        with open(LISTS / f"{name}.csv", encoding="utf-8", newline="") as file:
            ours |= {row["fa"] for row in csv.DictReader(file)}

    persian = count(texts)
    # Some Persian words only look like Arabic, because they start with «ال»: والیبال, الیاف.
    looks_arabic = [
        word
        for word in signs(persian, arabic, LOOKS_ARABIC_TIMES)
        if THE.fullmatch(word) and persian[word] >= 5
    ]
    columns = {
        "arabic": [word for word in signs(arabic, persian, TIMES) if word not in ours],
        "persian": signs(persian, arabic, TIMES),
    }
    columns = {language: words[: SIZES[language]] for language, words in columns.items()}
    columns["persian"] = list(dict.fromkeys(columns["persian"] + looks_arabic))

    with open(LISTS / "arabic-or-persian.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["language", "word"])
        for language, words in columns.items():
            writer.writerows((language, word) for word in words)


def count(texts) -> Counter:
    words = Counter()
    for text in texts:
        words.update(one_form(word) for word in WORD.findall(text[:20_000]))
    return words


def signs(here: Counter, there: Counter, times: int) -> list[str]:
    """The words that are so many times as common here as there, the most common first."""
    all_here, all_there = here.total(), there.total()
    return [
        word
        for word, seen in here.most_common()
        if len(word) > 1 and seen / all_here > times * (there[word] + 1) / all_there
    ]


if __name__ == "__main__":
    main(sys.argv[1])
