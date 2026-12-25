"""Compares ideas that have several words in a language, such as heart: قلب and دل (RFC-003).

The rule has two halves:
- Something is missing in a language only if every word of the idea lacks it.
- A language has something only if we still see it when we count its words together.

We never turn an idea into one score. Each word keeps its own score, as in scores.py.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from parallex.comparison.profiles import Language, Links, make_profile, self_match, similarity
from parallex.comparison.scores import read

OTHER = {"en": "fa", "fa": "en"}


@dataclass(frozen=True)
class Idea:
    """The words of one idea. A word is a list, because we can glue words together for a test:
    ["dog", "road"] is one made-up word. A normal word is a list with one word in it.
    """

    en: list[list[str]]
    fa: list[list[str]]

    def words(self, language: str) -> list[list[str]]:
        return self.en if language == "en" else self.fa

    def all_parts(self, language: str) -> list[str]:
        return [part for word in self.words(language) for part in word]


class Ideas:
    """Answers questions about ideas, from the links that `learning` saved."""

    def __init__(self, links: Path, seed: int):
        self.languages = {language: read(links / language) for language in ("en", "fa")}
        self.seed = seed
        en, fa = (self.languages[language].anchors for language in ("en", "fa"))
        if len(en) != len(fa):
            raise ValueError("The two languages were counted with different anchor lists.")
        self.anchors = list(zip(en, fa, strict=True))

    def strength(self, language: str, parts: list[str]) -> np.ndarray:
        """How strongly these words are linked to each anchor, counted as if they were one word."""
        one = self.languages[language]
        return make_profile(count_together(one, parts), one.by_chance)

    def usable(self, idea: Idea) -> np.ndarray:
        """Which anchors count. We hide the words of the idea: they can't be a bridge to it."""
        en, fa = idea.all_parts("en"), idea.all_parts("fa")
        return np.array([a not in en and b not in fa for a, b in self.anchors])

    def score(self, idea: Idea, en_word: list[str], fa_word: list[str]) -> float:
        """How alike two words of the idea are used."""
        return similarity(
            self.strength("en", en_word), self.strength("fa", fa_word), self.usable(idea)
        )

    def gaps(self, idea: Idea, has: str) -> np.ndarray:
        """For each anchor: how much stronger is it in the language `has` than in the other one?

        Above 0 means that every word of the other language has less of it. A hidden anchor
        gives "not a number", which is never above any limit.
        """
        lacks = OTHER[has]
        together = self.strength(has, idea.all_parts(has))
        best = np.max([self.strength(lacks, word) for word in idea.words(lacks)], axis=0)
        return np.where(self.usable(idea), together - best, np.nan)

    def unclear(self, idea: Idea, has: str, limit: float) -> list[str]:
        """The words we see too little of. With any of them, `gaps` can't be trusted: "can't tell".

        In the other language every word must be clear, because every word must lack it.
        In the language that has it, the words must be clear when we count them together.
        """
        lacks = OTHER[has]
        asked = [(lacks, word) for word in idea.words(lacks)] + [(has, idea.all_parts(has))]
        return [
            " + ".join(parts)
            for language, parts in asked
            if self.self_match(language, parts) < limit
        ]

    def self_match(self, language: str, parts: list[str]) -> float:
        one = self.languages[language]
        name = "+".join(parts)
        together = Language({name: count_together(one, parts)}, one.anchors, one.by_chance)
        return self_match(name, together, self.seed)


def count_together(language: Language, parts: list[str]) -> Links:
    """As if these words were one word. So a website that uses two of them still counts once."""
    nothing = Links(0, np.array([], int), np.array([], int), np.array([], float))
    found = [language.words[part] for part in dict.fromkeys(parts) if part in language.words]
    if len(found) < 2:
        return found[0] if found else nothing

    websites, place = np.unique(np.concatenate([w.websites for w in found]), return_inverse=True)
    uses = np.concatenate([word.uses for word in found])
    all_uses = np.bincount(place, uses)
    starts = np.cumsum([0, *(word.sites for word in found)])
    site, share = [], []
    for word, start in zip(found, starts[:-1], strict=True):
        row = word.site + start
        site.append(place[row])
        # «anchor near 2 of 4 uses» of one word, and 6 uses of the other: it is 2 of 10 together.
        share.append(word.share * uses[row] / all_uses[place[row]])
    anchor = np.concatenate([word.anchor for word in found])
    return Links(
        len(websites), np.concatenate(site), anchor, np.concatenate(share), websites, all_uses
    )
