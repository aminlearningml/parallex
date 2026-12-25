"""The profile of a word: how strongly it is linked to each anchor word.

A link is strong when the anchor stands near the word more often than by chance. «و» stands
near every word, so it says little. «برنج» is rare, so seeing it near «نان» says a lot.
"""

import zlib
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
import numpy as np

HALVES = 20  # How many times we cut the websites in two for the self-match.


@dataclass(frozen=True)
class Links:
    """What `learning` found for one word."""

    sites: int  # How many websites use the word, also when no anchor is near it.
    site: np.ndarray  # One row per link: the website (a number from 0),
    anchor: np.ndarray  # the anchor,
    share: np.ndarray  # and in what share of the uses the anchor was near.
    # To count two words together, we must know which websites they share, and how often each
    # website uses them. One row per website.
    websites: np.ndarray = field(default_factory=lambda: np.array([], int))
    uses: np.ndarray = field(default_factory=lambda: np.array([], int))


@dataclass(frozen=True)
class Language:
    words: dict[str, Links]
    anchors: list[str]
    by_chance: np.ndarray  # How often each anchor would be near any word, just by chance.


def read_language(folder: Path, words_in_texts: int, window: int) -> Language:
    with duckdb.connect() as db:
        anchors = db.execute(
            "SELECT word, uses FROM read_parquet($file) ORDER BY anchor_id",
            {"file": str(folder / "anchor_uses.parquet")},
        ).fetchall()
        sites = db.execute(
            """
            SELECT word, dense_rank() OVER (ORDER BY site) AS website, uses
            FROM read_parquet($file)
            ORDER BY word, site
            """,
            {"file": str(folder / "uses.parquet")},
        ).fetchnumpy()
        links = db.execute(
            """
            SELECT word, uses.place AS site, anchor_id AS anchor, share
            FROM read_parquet($links) AS links
            JOIN (
                SELECT word, site, row_number() OVER (PARTITION BY word ORDER BY site) - 1 AS place
                FROM read_parquet($uses)
            ) AS uses USING (word, site)
            ORDER BY word, uses.place, anchor_id
            """,
            {"links": str(folder / "links.parquet"), "uses": str(folder / "uses.parquet")},
        ).fetchnumpy()

    words = {}
    for word in np.unique(sites["word"]):
        rows, places = rows_of(word, links["word"]), rows_of(word, sites["word"])
        words[str(word)] = Links(
            places.stop - places.start,
            links["site"][rows],
            links["anchor"][rows],
            links["share"][rows],
            sites["website"][places],
            sites["uses"][places],
        )

    places = 2 * window  # 5 words before and 5 words after are 10 places to see an anchor.
    by_chance = np.array([uses for _, uses in anchors]) / words_in_texts * places
    return Language(words, [word for word, _ in anchors], by_chance)


def rows_of(word: str, column: np.ndarray) -> slice:
    """Where a word stands in a sorted column."""
    return slice(
        int(np.searchsorted(column, word, side="left")),
        int(np.searchsorted(column, word, side="right")),
    )


def make_profile(links: Links, by_chance: np.ndarray, sites: np.ndarray | None = None):
    """One number per anchor. 0 means: not more than by chance.

    `sites` picks some of the websites (True or False for each). Without it, we use all.
    """
    rows = slice(None) if sites is None else sites[links.site]
    count = links.sites if sites is None else sites.sum()
    total = np.bincount(links.anchor[rows], links.share[rows], minlength=len(by_chance))
    return strength_of(total, count, by_chance)


def redraw_profile(links: Links, by_chance: np.ndarray, draws: int, chance: np.random.Generator):
    """The profile again, once for each draw. One row per draw.

    For each draw we pick as many websites as the word has, by chance. A website can come twice,
    or not at all. So a link that hangs on a few lucky websites is often gone. The name to look up
    is "bootstrap".
    """
    profiles = np.zeros((draws, len(by_chance)))
    if links.sites == 0:
        return profiles
    for draw in range(draws):
        picked = chance.integers(links.sites, size=links.sites)
        times = np.bincount(picked, minlength=links.sites)  # How often each website was picked
        shares = links.share * times[links.site]
        total = np.bincount(links.anchor, shares, minlength=len(by_chance))
        profiles[draw] = strength_of(total, links.sites, by_chance)
    return profiles


def cut_in_two(links: Links, chance: np.random.Generator) -> tuple[Links, Links]:
    """Two halves of the websites of a word, picked by chance."""
    order = chance.permutation(links.sites)
    half = links.sites // 2
    return part_of(links, order[:half]), part_of(links, order[half : 2 * half])


def part_of(links: Links, chosen: np.ndarray) -> Links:
    """Only these websites, with new numbers from 0."""
    place = np.full(links.sites, -1)
    place[chosen] = np.arange(len(chosen))
    new = place[links.site]
    rows = new >= 0
    return Links(len(chosen), new[rows], links.anchor[rows], links.share[rows])


def strength_of(total: np.ndarray, count: int, by_chance: np.ndarray) -> np.ndarray:
    # We add half a website that behaves like chance. So one lucky website can't make a strong link.
    near = (total + 0.5 * by_chance) / (count + 0.5)
    with np.errstate(divide="ignore", invalid="ignore"):
        strength = np.log(near / by_chance)
    # An anchor that is in no text at all has no strength.
    return np.maximum(0, np.where(by_chance > 0, strength, 0))


def similarity(one: np.ndarray, other: np.ndarray, use: np.ndarray) -> float:
    """1 means the same shape, about 0 means not related. `use` says which anchors count."""
    one = one[use] - one[use].mean()
    other = other[use] - other[use].mean()
    size = np.linalg.norm(one) * np.linalg.norm(other)
    return float(one @ other / size) if size > 0 else 0.0


def self_match(word: str, language: Language, seed: int) -> float:
    """Does a word look like itself, when we compare one half of its websites with the other?

    If not, we have seen too little of it, and we can't compare it with another word.
    """
    links = language.words.get(word)
    if links is None or links.sites < 2:
        return 0.0
    # The word itself is part of the seed, so a new word in the list never changes the others.
    chance = np.random.default_rng([seed, zlib.crc32(word.encode())])
    use = np.array([anchor != word for anchor in language.anchors])
    half = links.sites // 2
    results = []
    for _ in range(HALVES):
        order = chance.permutation(links.sites)
        profiles = []
        for chosen in (order[:half], order[half : 2 * half]):
            sites = np.zeros(links.sites, dtype=bool)
            sites[chosen] = True
            profiles.append(make_profile(links, language.by_chance, sites))
        results.append(similarity(*profiles, use))
    return float(np.mean(results))
