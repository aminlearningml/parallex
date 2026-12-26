"""Picks texts in which people write about themselves (RFC-009).

Two simple questions: is it from a blog website, and does the writer say "I" a lot? The answer is
about the text, not about the writer. It is often wrong, so a person reads some of the texts first.
"""

from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from parallex.corpus.build import site_of
from parallex.corpus.clean import clean

SHORTEST = 60  # Words. In a shorter text there is too little to see.


@dataclass(frozen=True)
class Personal:
    """What makes a text personal in one language."""

    sites: frozenset[str]  # Blog websites. blog.ir also means anna.blog.ir.
    words: frozenset[str]  # Words such as «I», in the spelling that `clean` makes.
    share: float  # At least this share of the words must be one of them.


def pick_personal(
    blocks: Iterable[list[dict]], language: str, personal: Personal, counts: Counter
) -> Iterator[list[dict]]:
    """The same blocks with only the personal texts. `counts` says how many we dropped, and why."""
    for block in blocks:
        kept = []
        for raw in block:
            counts["texts we looked at"] += 1
            if not is_from(site_of(raw["url"]), personal.sites):
                counts["not from a blog website"] += 1
                continue
            words = clean(raw["text"], language).split()
            if len(words) < SHORTEST:
                counts["too short to see"] += 1
            elif share_of(words, personal.words) < personal.share:
                counts["not personal"] += 1
            else:
                kept.append(raw)
        yield kept


def is_from(site: str, websites: frozenset[str]) -> bool:
    """anna.blog.ir is from blog.ir, but myblog.ir is not."""
    parts = site.split(".")
    return any(".".join(parts[start:]) in websites for start in range(len(parts)))


def share_of(words: list[str], wanted: frozenset[str]) -> float:
    return sum(word in wanted for word in words) / len(words)
