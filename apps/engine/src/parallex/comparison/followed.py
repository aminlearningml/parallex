"""Shows how the Engine came to its answer for one word, step by step.

It explains a run that is done: the scores and places come from that run, and nothing is scored
again. The dashboard shows it as "How it works" (RFC-007).
"""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from parallex.comparison.profiles import Language, make_profile
from parallex.comparison.scores import read


@dataclass(frozen=True)
class Clues:
    """The anchors that we show for a word. Some stand near it, and some don't."""

    near: tuple[str, ...]  # For these, we compare with chance.
    bridge: tuple[str, ...]  # For these, we compare the two languages.


# Only practice words. An exam word or a hard idea may never come in here.
FOLLOWED = {
    "dog": Clues(
        ("cat", "horse", "rain", "table"),
        ("cat", "sheep", "cow", "horse", "bird", "bone")
        + ("meat", "ear", "rain", "summer", "yellow", "table"),
    ),
    "old": Clues(
        ("year", "brother", "seven", "table"),
        ("year", "brother", "young", "sister", "seven", "school")
        + ("friend", "mosque", "new", "song", "baby", "table"),
    ),
}


def follow(links: Path, scores: Path, correct: dict[str, str], top: int) -> list[dict]:
    """One part for each word that we follow. `correct` holds the practice pairs."""
    pairs = [(word, correct[word], clues) for word, clues in FOLLOWED.items() if word in correct]
    if not pairs:
        return []
    en, fa = (read(links / language) for language in ("en", "fa"))
    return [
        follow_one(en, fa, read_scores(scores, word), word, answer, clues, top)
        for word, answer, clues in pairs
        if word in en.words
    ]


def read_scores(scores: Path, word: str) -> list[dict]:
    """The Persian words for this English word, the best one first."""
    rows = pq.read_table(scores, filters=[("en_word", "=", word)]).to_pylist()
    return sorted(rows, key=lambda row: (row["rank"], -row["score"]))


def follow_one(
    en: Language, fa: Language, rows: list[dict], word: str, answer: str, clues: Clues, top: int
) -> dict:
    [right] = [row for row in rows if row["fa_word"] == answer]
    # The first ones, and the correct word if it is not one of them.
    shown = rows[:top] + ([] if right in rows[:top] else [right])
    strength = make_profile(en.words[word], en.by_chance)
    others = {
        row["fa_word"]: make_profile(fa.words[row["fa_word"]], fa.by_chance)
        for row in shown
        if row["fa_word"] in fa.words
    }
    return {
        "asked": word,
        "correct": answer,
        "place": right["rank"],
        "en": uses_of(en, word) | {"self_match": right["self_match_en"]},
        "fa": uses_of(fa, answer) | {"self_match": right["self_match_fa"]},
        "compared": [
            {"word": row["fa_word"], "place": row["rank"], "score": row["score"]} for row in shown
        ],
        "near": [
            {"bridge": en.anchors[place], **near_of(en, word, place)}
            for place in places_of(en, clues.near)
        ],
        "bridge": [
            {
                "en": en.anchors[place],
                "fa": fa.anchors[place],
                "strength": float(strength[place]),
                "others": {other: float(profile[place]) for other, profile in others.items()},
            }
            for place in places_of(en, clues.bridge)
        ],
    }


def places_of(language: Language, words: Iterable[str]) -> list[int]:
    return [language.anchors.index(word) for word in words if word in language.anchors]


def uses_of(language: Language, word: str) -> dict:
    links = language.words.get(word)
    return {"uses": int(links.uses.sum()) if links else 0, "sites": links.sites if links else 0}


def near_of(language: Language, word: str, place: int) -> dict:
    """In what share of the uses the anchor is near, and what it would be by chance."""
    links = language.words[word]
    total = links.share[links.anchor == place].sum()
    # The strength is a logarithm, so this takes it back to "so many times more than by chance".
    times = np.exp(make_profile(links, language.by_chance)[place])
    return {
        "share": float(total / links.sites),  # Each website counts once.
        "by_chance": float(language.by_chance[place]),
        "times": float(times),
    }
