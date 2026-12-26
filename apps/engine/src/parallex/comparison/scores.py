"""Compares every English word with every Persian word."""

import json
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from parallex.comparison.profiles import (
    Language,
    make_profile,
    read_language,
    self_match,
    similarity,
)


def compare(
    links: Path,
    en_words: list[str],
    fa_words: list[str],
    seed: int,
    file: Path,
    seen: Callable[[str, list[dict]], None] = lambda word, rows: None,
) -> None:
    """Writes one row for each English word with each Persian word.

    `seen` hears about each English word when it is done, with its rows."""
    en, fa = (read(links / language) for language in ("en", "fa"))
    if len(en.anchors) != len(fa.anchors):
        raise ValueError("The two languages were counted with different anchor lists.")
    en_profiles, en_self = describe(en, en_words, seed)
    fa_profiles, fa_self = describe(fa, fa_words, seed)

    rows = []
    for en_word in en_words:
        scores = {}
        for fa_word in fa_words:
            # We hide the pair we test. «water» is always near «water», and that proves nothing.
            use = np.array(
                [a != en_word and b != fa_word for a, b in zip(en.anchors, fa.anchors, strict=True)]
            )
            scores[fa_word] = similarity(en_profiles[en_word], fa_profiles[fa_word], use)
        found = [
            {
                "en_word": en_word,
                "fa_word": fa_word,
                "score": score,
                # With a tie, both get the lower place. So equal scores never look like a win.
                "rank": sum(other >= score for other in scores.values()),
                "self_match_en": en_self[en_word],
                "self_match_fa": fa_self[fa_word],
            }
            for fa_word, score in scores.items()
        ]
        rows += found
        seen(en_word, found)
    file.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows), file)


def read(folder: Path) -> Language:
    report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    return read_language(folder, report["words in the texts"], report["words on each side"])


def describe(language: Language, words: list[str], seed: int) -> tuple[dict, dict]:
    """The profile and the self-match of each word. A word we never saw gets an empty profile."""
    empty = np.zeros(len(language.anchors))
    profiles = {
        word: make_profile(language.words[word], language.by_chance)
        if word in language.words
        else empty
        for word in words
    }
    return profiles, {word: self_match(word, language, seed) for word in words}
