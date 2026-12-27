"""Counts a gap only when both filters for translated texts show it (RFC-004).

We never know which Persian texts are translated, so we choose the texts in two ways:
- The strict filter drops every text that looks translated. It also drops many good ones, mostly
  stories and feelings. That can make a gap that is not real.
- The simple rule drops only texts with a clear sign. More translated texts slip in. They can hide
  a gap that is real.

The two ways make different mistakes. So a gap that shows in both is safer.

English has only one way: for English, the filter was always the simple rule (RFC-002).
"""

from copy import copy
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from parallex.comparison.ideas import OTHER, Idea, Ideas
from parallex.comparison.scores import read

SIMPLE = "simple"  # The folder with the counts of the simple rule, next to the others.


class BothWays:
    """Answers the same questions about gaps as `Ideas`, but asks both ways."""

    def __init__(self, strict: Ideas):
        self.strict = strict
        self.simple = with_persian(strict, strict.links / SIMPLE / "fa")
        self.ways = {"strict": self.strict, "simple": self.simple}
        self.anchors = self.strict.anchors

    def usable(self, idea: Idea) -> np.ndarray:
        return self.strict.usable(idea)  # It depends only on the words, so both say the same.

    def strength(self, language: str, parts: list[str]) -> np.ndarray:
        """The strength with the strict filter. It is there to show, not to decide."""
        return self.strict.strength(language, parts)

    def alike(self, idea: Idea, language: str, one: str, other: str) -> float:
        """The higher of the two. So two words are only different when both ways say so."""
        return max(way.alike(idea, language, one, other) for way in self.ways.values())

    def gaps(self, idea: Idea, has: str) -> np.ndarray:
        """The smaller gap of the two. So we never show more than both ways agree on."""
        return np.minimum(*(way.gaps(idea, has) for way in self.ways.values()))

    def big_gaps(self, idea: Idea, has: str, size: float, draws: int) -> np.ndarray:
        """For each anchor: is the gap big, and not luck, in both ways?"""
        return np.logical_and(*(way.big_gaps(idea, has, size, draws) for way in self.ways.values()))

    def unclear(self, idea: Idea, has: str, limit: float) -> list[str]:
        """The words we see too little of in one of the ways. One is enough for "can't tell"."""
        words = [word for way in self.ways.values() for word in way.unclear(idea, has, limit)]
        return list(dict.fromkeys(words))

    def big_gaps_with_itself(self, language: str, word: str, size: float, draws: int) -> int:
        """Each way must pass this test on its own, so we take the one with more mistakes."""
        ways = self.ways.values() if language == "fa" else [self.strict]
        return max(way.big_gaps_with_itself(language, word, size, draws) for way in ways)


def with_persian(ideas: Ideas, folder: Path) -> Ideas:
    """The same English counts, with other Persian counts."""
    other = copy(ideas)
    other.languages = ideas.languages | {"fa": read(folder)}
    if other.languages["fa"].anchors != ideas.languages["fa"].anchors:
        raise ValueError("The two ways were counted with different anchor lists.")
    other.known, other.redrawn = {}, {}
    return other


def write_gaps(
    ideas: BothWays, asked: dict[str, Idea], limit: float, size: float, draws: int, file: Path
) -> None:
    """One row for each idea with each anchor: how strong each word is, and what is left missing.

    The strengths are the real ones, so we still see that a word is weak. The gaps are not: there
    every word has the same size, and we show the smaller gap of the two filters.

    `limit` is for the self-match. `size` and `draws` say when a gap is big.

    An empty gap means "can't tell", or that the anchor is a word of the idea itself.
    """
    rows = []
    for name, idea in asked.items():
        strong = {
            language: {
                " + ".join(word): ideas.strength(language, word) for word in idea.words(language)
            }
            for language in OTHER
        }
        unclear = {has: ideas.unclear(idea, has, limit) for has in OTHER}
        gaps = {has: ideas.gaps(idea, has) for has in OTHER}
        big = {has: ideas.big_gaps(idea, has, size, draws) for has in OTHER}
        for place, anchor in enumerate(ideas.anchors):
            row = {"idea": name, "anchor_en": anchor[0], "anchor_fa": anchor[1]}
            for language in OTHER:
                row[f"{language}_words"] = list(strong[language])
                row[f"{language}_strengths"] = [float(s[place]) for s in strong[language].values()]
            for has in OTHER:
                gap = float(gaps[has][place])
                can_tell = not unclear[has] and not np.isnan(gap)
                row[f"only_{has}"] = gap if can_tell else None
                row[f"only_{has}_is_big"] = bool(big[has][place]) if can_tell else None
                row[f"only_{has}_unclear_words"] = unclear[has]
            rows.append(row)
    file.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows), file)
