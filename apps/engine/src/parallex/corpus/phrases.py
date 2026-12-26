"""Finds phrases such as «دوست داشتن» in a text (RFC-008).

Every phrase has a card: its first word, its second word, and what may stand in between. The finder
only follows the card, so anyone can see why it took a sentence. It never guesses.
"""

import csv
import re
from collections.abc import Iterable
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from parallex.corpus.clean import find_words

ONLY_SPACE = re.compile(r"[\s\u200cـ]*")  # Between the words of one phrase: no signs, no numbers.
NEW_LINE = re.compile(r"\n")
END = re.compile(r"[.!?؟؛:\n]")
LOOK_BACK = 4  # Words before the phrase where we look for someone or something.
ANY = "*"  # On a card, «از *» means: «از» with one word after it, whatever it is.


@dataclass(frozen=True)
class Card:
    """What a phrase looks like in one language, in the spelling that `clean` makes."""

    phrase: str
    first: frozenset[str]
    second: frozenset[str]
    between: frozenset[str] = frozenset()  # Words that may stand between the two.
    with_one_more: frozenset[str] = frozenset()  # The same, with any one word after them.
    not_after: frozenset[str] = frozenset()  # Behind one of these words, it is another phrase.
    # Words that show that the phrase is about someone or something, such as «را».
    # Empty means: it doesn't matter for this phrase.
    about: frozenset[str] = frozenset()
    about_forms: frozenset[str] = frozenset()  # First words that say it themselves: «دوستت».
    # May the two stand together as one word? Yes for «خوششانس». No for a verb: «بازی» + «کن» is
    # «بازیکن», a player.
    one_word: bool = False
    # "take out": then it only hides its words. "not yet": it has not passed its tests, so the
    # finder knows it, but nothing uses it.
    job: str = "count"

    @cached_property
    def as_one(self) -> frozenset[str]:
        """The two words written as one, such as «خوششانس»."""
        if not self.one_word:
            return frozenset()
        return frozenset(first + second for first in self.first for second in self.second)


@dataclass(frozen=True)
class Found:
    """One phrase in a text. The place is the number of its first word, as in `find_words`."""

    phrase: str
    place: int
    length: int  # In words, with the ones in between.
    counts: bool  # Does it count for an idea? If not, it still hides its words.


def read_cards(word_lists: Path, language: str) -> list[Card]:
    forms: dict[str, set[str]] = {}
    for row in read(word_lists / "phrase-forms.csv", language):
        forms.setdefault(row["word"], set()).add(row["form"])

    def words(cell: str) -> frozenset[str]:
        """The words of a cell. A word with forms on the other list stands for all of them."""
        return frozenset().union(*(forms.get(word, {word}) for word in cell.split()))

    cards = []
    for row in read(word_lists / "phrases.csv", language):
        parts = [part.strip() for part in row["between"].split("+")]
        more = [part.removesuffix(ANY).strip() for part in parts if part.endswith(ANY)]
        first, about = words(row["first"]), words(row["about"])
        cards.append(
            Card(
                phrase=row["phrase"],
                first=first,
                second=words(row["second"]),
                between=words(" ".join(part for part in parts if not part.endswith(ANY))),
                with_one_more=words(" ".join(more)),
                not_after=words(row["not_after"]),
                about=about,
                about_forms=first - {row["first"]} if about else frozenset(),
                one_word=row["one_word"] == "yes",
                job=row["job"],
            )
        )
    return cards


def read(file: Path, language: str) -> list[dict[str, str]]:
    with open(file, encoding="utf-8", newline="") as lines:
        return [row for row in csv.DictReader(lines) if row["language"] == language]


def find_phrases(
    text: str, language: str, cards: list[Card], left_out: Iterable[tuple[int, int]] = ()
) -> list[Found]:
    """The phrases of one text, in order. One word belongs to one phrase at most.

    It reads the original text, because `clean` takes the full stops away. In «من یک دوست. دارم»
    there is no phrase.
    """
    return phrases_among(find_words(text, language, left_out), text, cards)


def phrases_among(words: list[tuple[str, int, int]], text: str, cards: list[Card]) -> list[Found]:
    # Is there only space between this word and the one before it?
    joined = [False] + [
        bool(ONLY_SPACE.fullmatch(text, before[2], after[1]))
        and not is_new_line(text, before, after)
        for before, after in zip(words, words[1:], strict=False)
    ]
    found = []
    place = 0
    while place < len(words):
        for card in cards:
            if length := length_at(card, words, joined, place):
                counts = card.job != "take out" and is_about(card, text, words, place)
                found.append(Found(card.phrase, place, length, counts))
                place += length
                break
        else:
            place += 1
    return found


def may_have(words: list[str], cards: list[Card]) -> bool:
    """A quick look at the clean words. Without a phrase here, there is none in the text either."""
    seen = set(words)
    return any(
        not seen.isdisjoint(card.as_one)
        or not (seen.isdisjoint(card.first) or seen.isdisjoint(card.second))
        for card in cards
    )


def is_new_line(text: str, before: tuple[str, int, int], after: tuple[str, int, int]) -> bool:
    return bool(NEW_LINE.search(text, before[2], after[1]))


def length_at(card: Card, words: list, joined: list[bool], place: int) -> int:
    """How many words the phrase has if it starts here, or 0 if it doesn't."""
    word = words[place][0]
    if joined[place] and words[place - 1][0] in card.not_after:
        return 0
    if word not in card.first:
        # Our web texts lost the half-space, so «خوش‌شانس» is one word there: «خوششانس».
        return int(word in card.as_one)
    here = place + 1
    while here < len(words) and joined[here]:
        word = words[here][0]
        if word in card.second:
            return here - place + 1
        if word in card.with_one_more:
            here += 1  # And the word after it, whatever it is.
            if here >= len(words) or not joined[here]:
                return 0
        elif word not in card.between:
            return 0
        here += 1
    return 0


def is_about(card: Card, text: str, words: list, place: int) -> bool:
    """Is it about someone or something? «تو را دوست دارم» is, «دوست دارم بدانم» is not."""
    if not card.about or words[place][0] in card.about_forms:
        return True
    after = place
    for before in range(place - 1, max(place - 1 - LOOK_BACK, -1), -1):
        if END.search(text, words[before][2], words[after][1]):
            return False
        if words[before][0] in card.about:
            return True
        if words[before][0] == "که":  # Before «که» another part of the sentence starts.
            return False
        after = before
    return False
