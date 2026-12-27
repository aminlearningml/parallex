"""Finds words for testing the AI reader: words with a meaning that we can hide (RFC-012).

*Light* is not heavy, and it also comes from a lamp. Persian has two words for that. We compare
*light* with the lamp word only. Then a gap appears near *weight*, and we know the reason: the
meaning whose Persian word we took away.

Nobody chooses the words. The dictionary, the texts and chance do. Half of all words is put aside
for the exam before we know which ones we can use, and nobody looks at those.
"""

import zlib
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from itertools import combinations

from parallex.comparison import BothWays, Idea
from parallex.dictionary import Meaning, normal_meaning
from parallex.evals.big_gaps import find_jobs

OTHER = {"en": "fa", "fa": "en"}
SMALLER = 5  # So many gaps that are not big are enough to find half of a mixed page.
Dictionary = dict[tuple[str, str], list[Meaning]]


@dataclass(frozen=True)
class Common:
    """How often a word must stand in a million words of our texts."""

    word: float  # The word with two meanings. At least this
    translation: float  # At least this
    most: float  # Words such as "in" and "the" stand near everything.


@dataclass(frozen=True)
class Candidate:
    language: str
    word: str
    choices: tuple[str, ...]  # One word in the other language for each meaning


@dataclass(frozen=True)
class Hidden:
    """A gap with a meaning that we hid."""

    language: str  # The language of the word, and of the sentences
    word: str
    kept: str  # The word in the other language that we still have
    gone: str  # The one we took away. Its meaning is the right answer
    bridge: tuple[str, str]  # In English and in Persian
    big: bool = True  # Without a big gap, it can only be half of a mixed page.

    def near(self) -> tuple[tuple[str, ...], str]:
        """What to look for in the texts: the word, and the bridge word."""
        return (self.word,), self.bridge[0 if self.language == "en" else 1]


def find_candidates(
    dictionary: Dictionary,
    how_common: dict[str, dict[str, float]],
    left_out: dict[str, set[str]],
    common: Common,
) -> list[Candidate]:
    """Words with at least two meanings that we can tell apart by their translation.

    The dictionary must connect a word and its translation from both sides. A page can link to any
    word in an explanation, so one side alone gives strange pairs. Of each meaning we take the most
    common translation. `left_out` are words that somebody has seen or practised on.
    """

    def usable(language: str, word: str, least: float) -> bool:
        uses = how_common[language].get(word, 0)
        return least <= uses <= common.most and word not in left_out[language]

    found = []
    for (language, word), meanings in sorted(dictionary.items()):
        if not usable(language, word, common.word):
            continue
        other = OTHER[language]
        translations = defaultdict(set)
        for meaning in meanings:
            for one in meaning.leads_to:
                back = dictionary.get((other, one), [])
                if usable(other, one, common.translation) and leads(back, word):
                    translations[meaning.group].add(one)
        # The word itself decides when two are equally common, so the order is always the same.
        best = [
            max(some, key=lambda one: (how_common[other][one], one))
            for some in translations.values()
        ]
        if len(best) > 1:
            best.sort(key=lambda one: (-how_common[other][one], one))
            found.append(Candidate(language, word, tuple(best)))
    return found


def leads(meanings: list[Meaning], word: str) -> bool:
    return normal_meaning(meanings, word) is not None


def words_to_count(candidates: Iterable[Candidate]) -> dict[str, list[str]]:
    words = {"en": set(), "fa": set()}
    for one in candidates:
        words[one.language].add(one.word)
        words[OTHER[one.language]].update(one.choices)
    return {language: sorted(some) for language, some in words.items()}


def find_hidden(
    ideas: BothWays,
    candidates: Iterable[Candidate],
    dictionary: Dictionary,
    alike: float,
    size: float,
    draws: int,
) -> Iterator[Hidden]:
    """Every gap that we can make, for each word the biggest first. Then some that are not big.

    The two words of the other language must not be used `alike`. Then their meanings are close, and
    a sentence can fit both. The reader must know the bridge word too, so it needs a normal meaning.
    """
    for one in candidates:
        gaps = []
        for pair in combinations(one.choices, 2):
            idea = Idea([], [])
            idea.words(one.language).append([one.word])
            idea.words(OTHER[one.language]).extend([word] for word in pair)
            if ideas.alike(idea, OTHER[one.language], *pair) >= alike:
                continue
            for job in find_jobs(ideas, idea, size, draws):
                kept = next(word for word in pair if word != job.gone)
                sizes = ideas.gaps(job.idea, one.language)
                for number in job.noticed + job.others[:SMALLER]:
                    bridge = ideas.anchors[number]
                    near, far = bridge if one.language == "en" else reversed(bridge)
                    if leads(dictionary.get((one.language, near), []), far):
                        hidden = Hidden(
                            one.language, one.word, kept, job.gone, bridge, number in job.noticed
                        )
                        gaps.append((float(sizes[number]), hidden))
        gaps.sort(key=lambda gap: (not gap[1].big, -gap[0]))
        yield from (hidden for _, hidden in gaps)


def is_for_the_exam(language: str, word: str, seed: int) -> bool:
    """Half of all words, by chance. It depends only on the word, so no later choice changes it."""
    return zlib.crc32(f"{seed} {language} {word}".encode()) % 2 == 0


@dataclass(frozen=True)
class Usable:
    """A word for the test, with the gap we use."""

    hidden: Hidden
    # A bridge word of its other meaning, with a big gap or not. With sentences of both, we make a
    # page without one clear reason.
    mix_with: Hidden | None


def choose_gaps(
    hidden: Iterable[Hidden], sentences: Iterable[int], page: int, half: int
) -> list[Usable]:
    """Of each word, the biggest gap with enough sentences for one page.

    `sentences` says how many we found for each gap, on different websites. The mixed page has half
    a page of each meaning, and no sentence of the first page.
    """
    gaps = defaultdict(list)
    for one, found in zip(hidden, sentences, strict=True):
        gaps[one.language, one.word].append((one, found))
    usable = []
    for some in gaps.values():
        enough = [(one, found) for one, found in some if one.big and found >= page]
        if not enough:
            continue
        chosen, found = enough[0]
        others = [one for one, many in some if one.gone != chosen.gone and many >= half]
        can_mix = others and found >= page + half
        usable.append(Usable(chosen, others[0] if can_mix else None))
    return usable
