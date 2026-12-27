"""Tests the whole chain of the AI reader on gaps whose reason we know (RFC-012).

- A page with a hidden word: 20 sentences of *door*. The Engine counts *door* and *bread* as one
  word, so it must say that the gap comes from another meaning, and name a meaning of *door*.
- A mixed page: sentences of both words. The Engine must say "no clear reason".
- A normal page: 20 sentences of *bread*. The Engine may not explain them away.

All sentences are real, and the Engine draws the conclusion exactly as for a real gap.
"""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

from parallex.dictionary import Meaning, normal_meaning
from parallex.evals.hidden_words import Dictionary
from parallex.evidence import (
    ANOTHER_MEANING,
    CANDIDATE,
    NOT_CLEAR,
    Known,
    Rule,
    Sentence,
    ask_meanings,
    conclude,
    look_up,
)

HIDDEN, MIXED, NORMAL_PAGE = "hidden word", "no reason", "normal meaning"


@dataclass(frozen=True)
class Joined:
    """Two joined words, with the bridge word that we use for each: in English and in Persian."""

    language: str
    kept: str
    hidden: str
    translation: str
    near_kept: tuple[str, str]
    near_hidden: tuple[str, str]


@dataclass(frozen=True)
class Material:
    """The sentences of a pair, each from another website."""

    pair: Joined
    kept: list[Sentence]  # One page
    hidden: list[Sentence]  # One page
    mixed: list[tuple[Sentence, bool]]  # One page of new ones. True: the hidden word stood there


def prepare(
    pair: Joined, kept: list[Sentence], hidden: list[Sentence], page: int
) -> Material | None:
    """Nothing when there are too few sentences for all three pages."""
    half = page // 2
    new = hidden[page : page + half]
    seen, sites = {one.sentence for one in new}, {one.site for one in new}
    others = [one for one in kept[page:] if one.site not in sites and one.sentence not in seen]
    if len(new) < half or len(others) < half:
        return None
    mixed = [(one, True) for one in new] + [(one, False) for one in others[:half]]
    return Material(pair, kept[:page], hidden[:page], mixed)


def draw_pairs(ready: list[Material], count: int, chance: np.random.Generator) -> list[Material]:
    if len(ready) < count:
        raise SystemExit("Too few words are left for a fair test. We stop here and talk.")
    return [ready[place] for place in chance.permutation(len(ready))[:count]]


def join_lists(dictionary: Dictionary, pair: Joined) -> Known:
    """The meanings of both words in one list, as if they were one word in the dictionary."""
    kept, hidden = (dictionary[pair.language, word] for word in (pair.kept, pair.hidden))
    first = 1 + max(meaning.group for meaning in kept)
    moved = [Meaning(one.text, one.page, one.leads_to, one.group + first) for one in hidden]
    return Known([*kept, *moved], frozenset({normal_meaning(kept, pair.translation)}))


def make_test(
    chosen: list[Material],
    mixed: int,
    normal: int,
    dictionary: Dictionary,
    longest: int,
    chance: np.random.Generator,
) -> tuple[list[dict], list[dict]]:
    """The questions for the reader, and the pages with the right answers for us.

    `chosen` are the pairs of one language. The first ones also get a `mixed` page, and the next
    ones a `normal` page.
    """
    todo = [(HIDDEN, one, [(sentence, True) for sentence in one.hidden]) for one in chosen]
    for one in chosen[:mixed]:
        order = chance.permutation(len(one.mixed))
        todo.append((MIXED, one, [one.mixed[place] for place in order]))
    for one in chosen[mixed : mixed + normal]:
        todo.append((NORMAL_PAGE, one, [(sentence, False) for sentence in one.kept]))

    questions, pages = [], []
    for kind, one, sentences in todo:
        pair, language = one.pair, one.pair.language
        bridges = {
            is_hidden: look_up_bridge(dictionary, language, bridge)
            for is_hidden, bridge in ((True, pair.near_hidden), (False, pair.near_kept))
        }
        asked, key = ask_meanings(
            [sentence for sentence, _ in sentences],
            language,
            dict.fromkeys((pair.kept, pair.hidden), join_lists(dictionary, pair)),
            [bridges[is_hidden] for _, is_hidden in sentences],
            longest,
            chance,
        )
        questions.append(asked)
        pages.append(
            {
                "kind": kind,
                "language": language,
                "words": [pair.kept, pair.hidden],
                "right meanings": [one.text for one in dictionary[language, pair.hidden]],
                "key": key,
            }
        )
    return questions, pages


def look_up_bridge(dictionary: Dictionary, language: str, bridge: tuple[str, str]) -> Known | None:
    mine, theirs = bridge if language == "en" else reversed(bridge)
    return look_up(dictionary, language, mine, [theirs])


def number_questions(tests: Iterable[tuple[list, list]]) -> tuple[list[dict], list[dict]]:
    """Every page counts from 0, but in the whole test each question needs its own number."""
    questions, pages, start = [], [], 0
    for asked, page in ((a, p) for test in tests for a, p in zip(*test, strict=True)):
        questions += [question | {"id": question["id"] + start} for question in asked]
        pages.append(page | {"key": [one | {"id": one["id"] + start} for one in page["key"]]})
        start += len(page["key"])
    return questions, pages


@dataclass(frozen=True)
class Needed:
    hidden: int  # So many pages must be right
    mixed: int
    normal: int
    explained_away: int  # At most so many normal pages may say "another meaning".
    hidden_in_each_language: int


def mark_test(
    pages: Iterable[dict], picks: dict[int, int | None], rule: Rule, needed: Needed
) -> dict:
    marked = []
    for page in pages:
        found = conclude(page["key"], picks, rule)
        about = {name: page[name] for name in ("kind", "language", "words")}
        marked.append(about | {"is right": is_right(page, found), "found": found})
    limits = {HIDDEN: needed.hidden, MIXED: needed.mixed, NORMAL_PAGE: needed.normal}
    parts = {
        kind: {
            "right": sum(one["is right"] for one in marked if one["kind"] == kind),
            "of": sum(one["kind"] == kind for one in marked),
            "needed": least,
        }
        for kind, least in limits.items()
    }
    in_each = {
        language: sum(
            one["is right"]
            for one in marked
            if (one["kind"], one["language"]) == (HIDDEN, language)
        )
        for language in sorted({one["language"] for one in marked})
    }
    away = sum(
        one["kind"] == NORMAL_PAGE and one["found"]["answer"] == ANOTHER_MEANING for one in marked
    )
    return {
        "passed": all(part["right"] >= part["needed"] for part in parts.values())
        and away <= needed.explained_away
        and min(in_each.values()) >= needed.hidden_in_each_language,
        "parts": parts,
        "hidden words in each language": {
            "right": in_each,
            "needed": needed.hidden_in_each_language,
        },
        "explained away": {"pages": away, "at most": needed.explained_away},
        "answers": dict(Counter(f"{one['kind']}: {one['found']['answer']}" for one in marked)),
        "pages": marked,
    }


def is_right(page: dict, found: dict) -> bool:
    if page["kind"] == MIXED:
        return found["answer"] == NOT_CLEAR
    if page["kind"] == NORMAL_PAGE:
        return found["answer"] == CANDIDATE
    # The Engine must also name the word itself, and a meaning of the hidden word.
    named = (found["suggested"] or {}).get("idea")
    return found["answer"] == ANOTHER_MEANING and named in page["right meanings"]
