"""Finds words for testing the AI reader: two real words behind one made-up word (RFC-012).

We act as if *bread* and *door* were one word, *blint*, and compare it with the Persian word for
*bread* only. Then a gap appears near words about doors. We know the reason for sure, because the
text says which word stood there.

Nobody chooses the words. The dictionary, the texts and chance do. Half of all words is put aside
for the exam before we know which ones we can use, and nobody looks at those.
"""

import zlib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, replace

import numpy as np

from parallex.comparison import BothWays, Idea
from parallex.corpus import find_words
from parallex.dictionary import Meaning, normal_meaning
from parallex.evals.made_up import STRONG, WEAK
from parallex.evals.practice import SELF_MATCH
from parallex.evidence import Sentence

OTHER = {"en": "fa", "fa": "en"}
MADE_UP = {"en": "blint", "fa": "زمفور"}  # They mean nothing. A test looks in the dictionary.
LEAST_MEANINGS = 3  # Of the hidden word. With fewer, the list for the reader is too easy.
SHORT = 3  # Persian words such as «در» are the start of too many others.
Dictionary = dict[tuple[str, str], list[Meaning]]


@dataclass(frozen=True)
class Common:
    """How often a word must stand in a million words of our texts."""

    word: float  # At least this
    translation: float  # At least this
    most: float  # Words such as "in" and "the" stand near everything.


@dataclass(frozen=True)
class Choices:
    """The words of one language that a pair can be made of."""

    language: str
    kept: dict[str, str]  # Words with one meaning, each with its word in the other language
    hidden: list[str]  # Words with several meanings


@dataclass(frozen=True)
class MadeUp:
    """Two real words that we join."""

    language: str
    kept: str  # Its translation is the word that we compare with.
    hidden: str  # The right answer
    translation: str
    near_kept: list[tuple[str, str]]  # Bridge words of each, in English and in Persian
    near_hidden: list[tuple[str, str]]  # These have a big gap. The biggest first


def find_choices(
    dictionary: Dictionary,
    how_common: dict[str, dict[str, float]],
    left_out: dict[str, set[str]],
    common: Common,
) -> list[Choices]:
    """`left_out` are words that somebody has seen or practised on.

    The dictionary must connect a word and its translation from both sides. A page can link to any
    word in an explanation, so one side alone gives strange pairs.
    """

    def usable(language: str, word: str, least: float) -> bool:
        uses = how_common[language].get(word, 0)
        return least <= uses <= common.most and word not in left_out[language]

    found = {language: Choices(language, {}, []) for language in OTHER}
    for (language, word), meanings in sorted(dictionary.items()):
        if not usable(language, word, common.word):
            continue
        other = OTHER[language]
        translations = [
            one
            for one in sorted({one for meaning in meanings for one in meaning.leads_to})
            if usable(other, one, common.translation)
            and leads(dictionary.get((other, one), []), word)
        ]
        count = len({meaning.group for meaning in meanings})
        if translations and count == 1:
            best = max(translations, key=lambda one: (how_common[other][one], one))
            found[language].kept[word] = best
        elif translations and count >= LEAST_MEANINGS:
            found[language].hidden.append(word)
    return list(found.values())


def leads(meanings: list[Meaning], word: str) -> bool:
    return normal_meaning(meanings, word) is not None


def words_to_count(choices: Iterable[Choices]) -> dict[str, list[str]]:
    words = {"en": set(), "fa": set()}
    for one in choices:
        words[one.language].update(one.kept, one.hidden)
        words[OTHER[one.language]].update(one.kept.values())
    return {language: sorted(some) for language, some in words.items()}


def is_for_the_exam(language: str, word: str, seed: int) -> bool:
    """Half of all words, by chance. It depends only on the word, so no later choice changes it."""
    return zlib.crc32(f"{seed} {language} {word}".encode()) % 2 == 0


def make_pairs(
    ideas: BothWays,
    choices: Choices,
    dictionary: Dictionary,
    size: float,
    draws: int,
    tries: int,
    bridges: int,
    most: int,
    chance: np.random.Generator,
) -> Iterator[MadeUp]:
    """Joins each word with one meaning to another word by chance, until there is a big gap.

    After so many `tries` the word is left out. No word is used twice, and we stop at the
    `most` pairs that we need.
    """
    language, other = choices.language, OTHER[choices.language]
    left = [choices.hidden[place] for place in chance.permutation(len(choices.hidden))]
    known = np.array([knows(dictionary, language, bridge) for bridge in ideas.anchors])
    order = list(choices.kept)
    found = 0
    for place in chance.permutation(len(order)):
        if found == most:
            return
        kept = order[place]
        for hidden in left[:tries]:
            idea = Idea([], [])
            idea.words(language).append([kept, hidden])
            idea.words(other).append([choices.kept[kept]])
            if ideas.unclear(idea, language, SELF_MATCH):
                continue
            of_kept, of_hidden = (ideas.strength(language, [word]) for word in (kept, hidden))
            usable = ideas.usable(idea) & known
            only_kept = usable & (of_kept > STRONG) & (of_hidden < WEAK)
            only_hidden = usable & (of_hidden > STRONG) & (of_kept < WEAK)
            # Looking for luck is slow. So first we see if a gap can be big enough at all.
            only_hidden &= ideas.gaps(idea, language) >= size
            if only_kept.any() and only_hidden.any():
                only_hidden &= ideas.big_gaps(idea, language, size, draws)
            if not only_kept.any() or not only_hidden.any():
                continue
            near_kept, near_hidden = (
                [
                    ideas.anchors[n]
                    for n in sorted(np.flatnonzero(places), key=lambda n: -strength[n])[:bridges]
                ]
                for places, strength in (
                    (only_kept, of_kept),
                    (only_hidden, ideas.gaps(idea, language)),
                )
            )
            left.remove(hidden)
            found += 1
            yield MadeUp(language, kept, hidden, choices.kept[kept], near_kept, near_hidden)
            break


def knows(dictionary: Dictionary, language: str, bridge: tuple[str, str]) -> bool:
    """The reader is asked about the bridge word too, so it needs a normal meaning."""
    mine, theirs = bridge if language == "en" else reversed(bridge)
    return leads(dictionary.get((language, mine), []), theirs)


def hide(one: Sentence, language: str, words: set[str]) -> Sentence | None:
    """The sentence with the made-up word in place of every one of the two real `words`.

    Nothing when something else gives the real word away, such as *doors* next to *door*.
    """
    found = find_words(one.sentence, language)
    places = [(start, end) for word, start, end in found if word in words]
    others = [word for word, _, _ in found if word not in words]
    if (one.word_start - one.start, one.word_end - one.start) not in places:
        return None  # It stands there in another form, so its form could give it away.
    if any(other.startswith(word) for word in words if len(word) >= SHORT for other in others):
        return None

    text, last, moved = "", 0, {}
    for start, end in places:
        text += one.sentence[last:start]
        moved[start] = len(text)
        text += MADE_UP[language]
        last = end
    text += one.sentence[last:]

    def move(place: int) -> int:
        """Where a place in the old sentence is now."""
        before = [(start, end) for start, end in places if end <= place]
        return place + sum(len(MADE_UP[language]) - (end - start) for start, end in before)

    start = moved[one.word_start - one.start]
    bridge = [move(place - one.start) for place in (one.bridge_start, one.bridge_end)]
    return replace(
        one,
        word=MADE_UP[language],
        sentence=text,
        before="",
        after="",
        start=0,
        end=len(text),
        word_start=start,
        word_end=start + len(MADE_UP[language]),
        bridge_start=bridge[0],
        bridge_end=bridge[1],
    )
