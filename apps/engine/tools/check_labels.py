"""Do the cards agree with linguists? The first test of a phrase (RFC-008, eval F).

It downloads 35,104 Persian sentences in which linguists marked the grammar (PerDT and Seraji,
CC BY-SA 4.0). They stay in data/, never in Git, and we never learn from them.

    python tools/check_labels.py /data/labels

«صبر کردن» has fewer than 50 labels, so its card is also tried on its family: every word that
linguists often join with «کردن», such as «فکر کردن».
"""

import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download

from parallex.corpus import Card, clean, find_phrases, find_words, read_cards

DATASET = "universal-dependencies/universal_dependencies"
VERSION = "cbd383da6c09e4d79342b531a3abf92ba8f1ca47"
FILES = [
    f"{name}/{part}" for name in ("fa_perdt", "fa_seraji") for part in ("train", "dev", "test")
]
LISTS = Path(__file__).parent.parent / "word-lists"

PRECISION, RECALL, ENOUGH = 0.95, 0.80, 50  # The limits of eval F
OFTEN = 45  # A word belongs to the family if linguists join it with the verb this often.
# The words and verbs of each card. The labels name a verb by its past stem.
LABELS = {
    "دوست داشتن": {("دوست", "داشت")},
    "صبر کردن": {("صبر", "کرد"), ("صبر", "نمود")},
    "گوش دادن": {("گوش", "داد"), ("گوش", "کرد"), ("گوش", "نمود"), ("گوش", "فراداد")},
}


def main(folder: str) -> None:
    sentences = [one for name in FILES for one in read_sentences(name, folder)]
    cards = {card.phrase: card for card in read_cards(LISTS, "fa")}
    print(f"{len(sentences):,} sentences\n")

    for phrase, labels in LABELS.items():
        show(phrase, *test(cards[phrase], labels, sentences))

    family = Counter(pair for one in sentences for pair in one["pairs"].values())
    total = Counter()
    passed = members = 0
    for (word, verb), uses in family.most_common():
        if verb == "کرد" and uses >= OFTEN and word != "صبر":
            card = replace(cards["صبر کردن"], first=frozenset({word}))
            result, _ = test(card, {(word, verb), (word, "نمود")}, sentences)
            total += result
            members += 1
            passed += passes(result)
    show(f"The family of کردن, {members} words", total, [])
    print(f"  {passed} of the {members} pass on their own")


def read_sentences(name: str, folder: str) -> list[dict]:
    file = hf_hub_download(
        DATASET, f"parquet/{name}.parquet", repo_type="dataset", revision=VERSION, local_dir=folder
    )
    columns = ["text", "tokens", "lemmas", "head", "deprel", "mwt"]
    return [prepare(row) for row in pq.read_table(file, columns=columns).to_pylist()]


def prepare(row: dict) -> dict:
    """The sentence, which labeled token each word belongs to, and the verbs of two words."""
    # Linguists cut «دوستش» in two. The web page has one word, so we glue it again.
    glued = {}
    for one in row["mwt"] or []:
        first, last = map(int, one["id"].split("-"))
        glued[first] = (last, one["form"])
    text, tokens, number = [], [], 1
    while number <= len(row["tokens"]):
        last, form = glued.get(number, (number, row["tokens"][number - 1]))
        text.append(form)
        # One labeled token can be two words, such as «خواهم داشت», or none, such as a comma.
        tokens += [set(range(number, last + 1))] * len(find_words(form, "fa"))
        number = last + 1
    pairs = {}
    for number, (word, head, label) in enumerate(
        zip(row["lemmas"], row["head"], row["deprel"], strict=True), start=1
    ):
        if label == "compound:lvc":
            verb = row["lemmas"][head - 1].removesuffix("ن")  # The noun «داشتن» is the verb too.
            pairs[number] = (clean(word, "fa"), verb)
    return {"text": " ".join(text), "tokens": tokens, "pairs": pairs}


def test(
    card: Card, labels: set[tuple[str, str]], sentences: list[dict]
) -> tuple[Counter, list[str]]:
    result, mistakes = Counter(), []
    words = {word for word, _ in labels}
    for one in sentences:
        real = {number for number, pair in one["pairs"].items() if pair in labels}
        if not real and not any(word in one["text"].replace("\u200c", "") for word in words):
            continue
        for found in find_phrases(one["text"], "fa", [card]):
            if hit := real & one["tokens"][found.place]:
                real -= hit
                result["right"] += 1
            else:
                result["wrong"] += 1
                mistakes.append(f"wrong:  {one['text']}")
        result["missed"] += len(real)
        mistakes += [f"missed: {one['text']}"] * len(real)
    return result, mistakes


def shares(result: Counter) -> tuple[float, float]:
    right = result["right"]
    return right / max(1, right + result["wrong"]), right / max(1, right + result["missed"])


def passes(result: Counter) -> bool:
    precision, recall = shares(result)
    return precision >= PRECISION and recall >= RECALL


def show(name: str, result: Counter, mistakes: list[str]) -> None:
    precision, recall = shares(result)
    labels = result["right"] + result["missed"]
    verdict = "passes" if passes(result) else "FAILS"
    if labels < ENOUGH:
        verdict = f"too few labels ({ENOUGH} needed), so its family decides"
    print(f"{name}: {labels:,} labels, precision {precision:.1%}, recall {recall:.1%}: {verdict}")
    for mistake in mistakes:
        print(f"  {mistake[:150]}")


if __name__ == "__main__":
    main(sys.argv[1])
