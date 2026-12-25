# /// script
# requires-python = "==3.13.*"
# dependencies = [
#     "duckdb==2.0.1",
#     "en-core-web-sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl",
#     "spacy==3.8.21",
# ]
# ///
"""Makes word-lists/forms.csv: which English words are a form of a word on our lists?

spaCy reads part of our English texts and gives each word its base form: years -> year.
We only do this when the lists change. The Engine itself needs the small list, not spaCy.

    uv run --no-project tools/make_forms.py ../../data/texts/en.parquet
"""

import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import duckdb
import spacy

LISTS = Path(__file__).parent.parent / "word-lists"
TEXTS = 30_000
SEEN = 20  # A form we saw less often is mostly a typing mistake.
SURE = 2 / 3  # «left» can be leave or left. We only take a form that mostly means one word.
# spaCy doesn't know that these are the same word. We looked for British spellings of every word on
# our lists, and only found these two.
BRITISH = {"color": "colour", "airplane": "aeroplane"}


def main(texts: str) -> None:
    ours = set()
    for name in ["anchors", "practice", "everyday", "easy"]:
        with open(LISTS / f"{name}.csv", encoding="utf-8", newline="") as file:
            ours |= {row["en"] for row in csv.DictReader(file)}

    sample = duckdb.execute(
        f"SELECT text FROM read_parquet(?) USING SAMPLE {TEXTS} ROWS (reservoir, 5)", [texts]
    ).fetchall()
    english = spacy.load("en_core_web_sm", exclude=["parser", "ner"])
    found: dict[str, Counter] = defaultdict(Counter)
    for text in english.pipe((text[:20_000] for (text,) in sample), n_process=4, batch_size=200):
        for word in text:
            found[word.lower_][word.lemma_.lower()] += 1

    rows = []
    for form, bases in found.items():
        base, times = bases.most_common(1)[0]
        seen = bases.total()
        # A word on our lists always counts as itself, also «children» and «tears».
        if base in ours and form not in ours and re.fullmatch("[a-z]+", form):
            if seen >= SEEN and times / seen >= SURE:
                rows.append((base, form))
    for base, british in BRITISH.items():
        forms = [base, *(form for word, form in rows if word == base)]
        rows += [(base, form.replace(base, british)) for form in forms if base in form]
    with open(LISTS / "forms.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerows([("en", "form"), *sorted(rows)])


if __name__ == "__main__":
    main(sys.argv[1])
