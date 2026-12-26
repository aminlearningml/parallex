"""Can a person see the reason for a gap in the sentences? A test with reasons we know (RFC-005).

We make the gap ourselves: we take one word of an old exam idea away. Without کابینه (the
ministers), *cabinet* gets a big gap with *minister*. If the sentences are good, a reader can say
which word is gone.
"""

from dataclasses import dataclass

import numpy as np

from parallex.comparison import BothWays, Idea
from parallex.evals.big_gaps import find_jobs

ASKED = 10  # Gaps on the page. The reader must be right about at least 8 of them (RFC-005).


@dataclass(frozen=True)
class KnownReason:
    idea: str
    has: str  # The language with the sentences
    gone: str  # The word we took away. The page never shows it
    en: tuple[str, ...]  # The words we still have
    fa: tuple[str, ...]
    bridge: tuple[str, str]  # In English and in Persian

    def words(self, language: str) -> tuple[tuple[str, ...], str]:
        """The words of the idea in this language, and the bridge word."""
        return (self.en, self.bridge[0]) if language == "en" else (self.fa, self.bridge[1])


def find_known_reasons(
    ideas: BothWays, used: dict[str, Idea], size: float, draws: int
) -> list[KnownReason]:
    """Every word we can take away, with each bridge word that notices it, the biggest gap first."""
    return [
        KnownReason(
            name,
            job.has,
            job.gone,
            tuple(job.idea.all_parts("en")),
            tuple(job.idea.all_parts("fa")),
            ideas.anchors[bridge],
        )
        for name, idea in used.items()
        for job in find_jobs(ideas, idea, size, draws)
        for bridge in job.noticed
    ]


def pick_known_reasons(known: list[KnownReason], enough: list[bool], seed: int) -> list[int]:
    """Ten of them by chance, as places in the list. Each word that is gone comes once.

    `enough` says which ones have enough sentences.
    """
    first = {}
    for place, (one, is_enough) in enumerate(zip(known, enough, strict=True)):
        if is_enough:
            first.setdefault((one.idea, one.gone), place)
    places = list(first.values())
    if len(places) < ASKED:
        raise SystemExit(f"Only {len(places)} gaps have enough sentences, and we need {ASKED}.")
    return [places[n] for n in np.random.default_rng(seed).permutation(len(places))[:ASKED]]
