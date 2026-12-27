"""Tests the whole chain of the AI reader on gaps whose reason we know (RFC-012).

- A hidden page: 20 sentences of a gap that we made. The answer must be the meaning that we hid.
- A mixed page: sentences of two meanings of one word. The answer must be "no clear reason".

Both use only real web sentences, and the Engine draws the conclusion exactly as for a real gap.
"""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

from parallex.dictionary import normal_meaning
from parallex.evals.hidden_meanings import Dictionary, Usable
from parallex.evidence import (
    ANOTHER_MEANING,
    NOT_CLEAR,
    Rule,
    Sentence,
    ask_meanings,
    conclude,
    look_up,
)

HIDDEN, MIXED = "hidden meaning", "no reason"


@dataclass(frozen=True)
class Material:
    """The sentences that we have for a word."""

    usable: Usable
    hidden: list[Sentence]  # One page
    mixed: list[tuple[Sentence, str]]  # One page, with the bridge word of each. Can be empty


def prepare(usable: Usable, near: list[Sentence], other: list[Sentence], page: int) -> Material:
    """`near` are the sentences of the gap, and `other` those near the other meaning.

    The mixed page has only new sentences, and every one is from another website.
    """
    half = page // 2
    hidden, new = near[:page], near[page : page + half]
    seen = {one.sentence for one in hidden}
    sites = {one.site for one in new}
    others = [one for one in other if one.sentence not in seen and one.site not in sites][:half]
    if usable.mix_with is None or len(new) < half or len(others) < half:
        return Material(usable, hidden, [])
    bridges = usable.hidden.near()[1], usable.mix_with.near()[1]
    mixed = [(one, bridges[0]) for one in new] + [(one, bridges[1]) for one in others]
    return Material(usable, hidden, mixed)


def draw_words(
    ready: list[Material], hidden: int, mixed: int, chance: np.random.Generator
) -> list[Material]:
    """`hidden` words by chance. The first `mixed` of them can also make a mixed page.

    For the rest we first take words that can't, because the next practice needs such words too.
    """
    order = [ready[place] for place in chance.permutation(len(ready))]
    can_mix = [one for one in order if one.mixed]
    rest = [one for one in order if not one.mixed] + can_mix[mixed:]
    chosen = can_mix[:mixed] + rest[: hidden - mixed]
    if len(can_mix) < mixed or len(chosen) < hidden:
        raise SystemExit("Too few words are left for a fair test. We stop here and talk.")
    return chosen


def make_test(
    chosen: list[Material],
    mixed: int,
    dictionary: Dictionary,
    longest: int,
    chance: np.random.Generator,
) -> tuple[list[dict], list[dict]]:
    """The questions for the reader, and the pages with the right answers for us.

    In each language, the first `mixed` words that can do it also get a mixed page.
    """
    questions, pages = [], []
    todo = [(HIDDEN, one) for one in chosen]
    for language in ("en", "fa"):
        can_mix = [one for one in chosen if one.mixed and one.usable.hidden.language == language]
        todo += [(MIXED, one) for one in can_mix[:mixed]]
    for kind, one in todo:
        gap = one.usable.hidden
        language, bridge = gap.language, gap.near()[1]
        sentences = [(sentence, bridge) for sentence in one.hidden]
        if kind == MIXED:
            sentences = [one.mixed[place] for place in chance.permutation(len(one.mixed))]
        known = {
            word: look_up(dictionary, language, word, [other])
            for word, other in others_of(one.usable).items()
        }
        asked, key = ask_meanings(
            [sentence for sentence, _ in sentences],
            language,
            {gap.word: look_up(dictionary, language, gap.word, [gap.kept])},
            [known[word] for _, word in sentences],
            longest,
            chance,
        )
        # Every page counts from 0, but in the whole test each question needs its own number.
        start = sum(len(page["key"]) for page in pages)
        questions += [question | {"id": question["id"] + start} for question in asked]
        right = {"answer": NOT_CLEAR}
        if kind == HIDDEN:
            meaning = hidden_meaning(dictionary, language, gap.word, gap.gone)
            right = {"answer": ANOTHER_MEANING, "suggested": {"idea": meaning}}
        pages.append(
            {
                "kind": kind,
                "language": language,
                "word": gap.word,
                "right": right,
                "key": [line | {"id": line["id"] + start} for line in key],
            }
        )
    return questions, pages


def others_of(usable: Usable) -> dict[str, str]:
    """The bridge words in the language of the sentences, with the other half of each pair."""
    gaps = [one for one in (usable.hidden, usable.mix_with) if one]
    return {one.near()[1]: one.bridge[1 if one.language == "en" else 0] for one in gaps}


def hidden_meaning(dictionary: Dictionary, language: str, word: str, gone: str) -> str:
    """The name that the Engine gives to the meaning whose word we took away."""
    meanings = dictionary[language, word]
    group = normal_meaning(meanings, gone)
    return next(one.text for one in meanings if one.group == group)


def mark_test(
    pages: Iterable[dict], picks: dict[int, int | None], rule: Rule, needed: dict[str, int]
) -> dict:
    """`needed` says how many pages of each kind must be right."""
    marked = []
    for page in pages:
        found = conclude(page["key"], picks, rule)
        right = all(found[name] == value for name, value in page["right"].items())
        marked.append(
            {name: page[name] for name in ("kind", "language", "word")}
            | {
                "is right": right,
                "right": page["right"],
                "found": found,
            }
        )
    parts = {
        kind: {
            "right": sum(one["is right"] for one in marked if one["kind"] == kind),
            "of": sum(one["kind"] == kind for one in marked),
            "needed": least,
        }
        for kind, least in needed.items()
    }
    return {
        "passed": all(part["right"] >= part["needed"] for part in parts.values()),
        "parts": parts,
        "answers": dict(Counter(f"{one['kind']}: {one['found']['answer']}" for one in marked)),
        "pages": marked,
    }
