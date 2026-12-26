"""Picks texts in which people write about themselves (RFC-009).

Three simple questions: is it from a blog website, does the writer say "I" a lot, and is it not a
novel? The answer is about the text, not about the writer. It is often wrong, so a person reads
some of the texts first.
"""

from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from parallex.corpus.build import site_of
from parallex.corpus.clean import clean

SHORTEST = 60  # Words. In a shorter text there is too little to see.

# In a novel, "I" is an invented person. Blogs that share novels say so at the start or the end,
# again and again. Someone who tells about a novel they read says it once or twice.
ENDS = 100  # Words we look at on each side.
STORY_WORDS = 3


@dataclass(frozen=True)
class Personal:
    """What makes a text personal in one language."""

    sites: frozenset[str]  # Blog websites. blog.ir also means anna.blog.ir.
    words: frozenset[str]  # Words such as «I», in the spelling that `clean` makes.
    share: float  # At least this share of the words must be one of them.
    stories: frozenset[str] = frozenset()  # Words such as «novel».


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
            elif is_story(words, personal.stories):
                counts["looks like a novel"] += 1
            else:
                kept.append(raw)
        yield kept


def is_from(site: str, websites: frozenset[str]) -> bool:
    """anna.blog.ir is from blog.ir, but myblog.ir is not."""
    parts = site.split(".")
    return any(".".join(parts[start:]) in websites for start in range(len(parts)))


def is_story(words: list[str], stories: frozenset[str]) -> bool:
    ends = words if len(words) <= 2 * ENDS else words[:ENDS] + words[-ENDS:]
    return sum(word in stories for word in ends) >= STORY_WORDS


def share_of(words: list[str], wanted: frozenset[str]) -> float:
    return sum(word in wanted for word in words) / len(words)
