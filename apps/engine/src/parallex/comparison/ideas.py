"""Compares ideas that have several words in a language, such as heart: قلب and دل (RFC-003).

The rule has two halves:
- Something is missing in a language only if every word of the idea lacks it.
- A language has something only if we still see it when we count its words together.

Some words shout: all their links are strong. Others whisper. So first we make them the same size,
and then we compare what stands out. The name to look up is "normalization".

A gap is big when it has the agreed size and is not luck (RFC-004). A big gap is a place to look.
It is not a difference yet: that needs proof sentences.

We never turn an idea into one score. Each word keeps its own score, as in scores.py.
"""

import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from parallex.comparison.profiles import (
    Language,
    Links,
    cut_in_two,
    make_profile,
    redraw_profile,
    self_match,
    similarity,
)
from parallex.comparison.scores import read

# The name of how we compare ideas with several words. The dashboard shows it for each run, so
# change it when you change how `misfit` works.
METHOD = "every word counts equally"

OTHER = {"en": "fa", "fa": "en"}
SIZE = 9.0  # The size every word gets before we compare: about the usual size of our words.
STILL_THERE = 0.95  # A gap is not luck when we still see it in 95 of 100 draws (RFC-004).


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
        self.known: dict[tuple[str, ...], np.ndarray] = {}  # So we count nothing twice.
        self.redrawn: dict[tuple, np.ndarray] = {}

    def strength(self, language: str, parts: list[str]) -> np.ndarray:
        """How strongly these words are linked to each anchor, counted as if they were one word."""
        if (key := (language, *parts)) not in self.known:
            one = self.languages[language]
            self.known[key] = make_profile(count_together(one, parts), one.by_chance)
        return self.known[key]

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

        All words are the same size here. Above 0 means that every word of the other language has
        less of it. A hidden anchor gives "not a number", which is never above any limit.
        """
        lacks, use = OTHER[has], self.usable(idea)
        together = same_size(self.strength(has, idea.all_parts(has)), use)
        words = [same_size(self.strength(lacks, word), use) for word in idea.words(lacks)]
        return np.where(use, together - np.max(words, axis=0), np.nan)

    def big_gaps(self, idea: Idea, has: str, size: float, draws: int) -> np.ndarray:
        """For each anchor: is the gap big, and not luck? True or False (RFC-004)."""
        return (self.gaps(idea, has) >= size) & self.not_luck(idea, has, draws)

    def not_luck(self, idea: Idea, has: str, draws: int) -> np.ndarray:
        """For each anchor: is there still a gap when we draw the websites again?"""
        lacks, use = OTHER[has], self.usable(idea)
        together = self.redraw(has, idea.all_parts(has), draws)
        words = [self.redraw(lacks, word, draws) for word in idea.words(lacks)]
        seen = np.zeros(len(use))
        for draw in range(draws):
            most = np.max([same_size(word[draw], use) for word in words], axis=0)
            seen += same_size(together[draw], use) - most > 0
        return use & (seen >= STILL_THERE * draws)

    def redraw(self, language: str, parts: list[str], draws: int) -> np.ndarray:
        """`strength`, but with the websites drawn again. One row per draw."""
        if (key := (draws, language, *parts)) not in self.redrawn:
            one = self.languages[language]
            # The word itself is part of the seed, so another word never changes this one.
            name = zlib.crc32("+".join(parts).encode())
            chance = np.random.default_rng([self.seed, name])
            links = count_together(one, parts)
            self.redrawn[key] = redraw_profile(links, one.by_chance, draws, chance)
        return self.redrawn[key]

    def big_gaps_with_itself(self, language: str, word: str, size: float, draws: int) -> int:
        """We cut the websites of a word in two halves, and act as if they were two words.

        It is the same word, so every big gap here is a mistake of the rule.
        """
        one = self.languages[language]
        links = count_together(one, [word])
        chance = np.random.default_rng([self.seed, zlib.crc32(word.encode())])
        use = np.array([anchor != word for anchor in one.anchors])
        halves = cut_in_two(links, chance)
        first, second = (same_size(make_profile(half, one.by_chance), use) for half in halves)
        again = [redraw_profile(half, one.by_chance, draws, chance) for half in halves]
        seen = np.zeros(len(use))
        for one_draw, other_draw in zip(*again, strict=True):
            seen += same_size(one_draw, use) - same_size(other_draw, use) > 0
        big = use & (first - second >= size) & (seen >= STILL_THERE * draws)
        return int(big.sum())

    def missing(self, idea: Idea, has: str) -> float:
        """How much is missing in the other language: the average gap, where 0 means nothing.

        Only for comparing two choices of words. It is never the score of an idea.
        """
        return float(np.nanmean(np.maximum(0, self.gaps(idea, has))))

    def misfit(self, idea: Idea) -> float:
        """What is missing and what is too much, added up. 0 means: the words fit perfectly.

        Without the second half, a word that is linked to everything would always win.
        """
        return self.missing(idea, "en") + self.missing(idea, "fa")

    def never_counted(self, idea: Idea) -> list[str]:
        """The words that `learning` has not counted, or never saw in the texts."""
        return [
            part
            for language, one in self.languages.items()
            for part in idea.all_parts(language)
            if part not in one.words
        ]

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


def same_size(strength: np.ndarray, use: np.ndarray) -> np.ndarray:
    """Makes the links of a word equally long, without changing which ones stand out.

    Only the anchors we use decide the size. A word without any link stays empty.
    """
    length = np.linalg.norm(strength[use])
    return strength * (SIZE / length) if length > 0 else strength


def write_gaps(
    ideas: Ideas, asked: dict[str, Idea], limit: float, size: float, draws: int, file: Path
) -> None:
    """One row for each idea with each anchor: how strong each word is, and what is left missing.

    The strengths are the real ones, so we still see that a word is weak. The gaps are not: there
    every word has the same size.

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
