"""Picks sentences by chance: one per website, and no copies (RFC-005).

Nobody can ask for better sentences. The order only depends on the seed and on the words, so
everyone gets the same sentences in the same order.
"""

import re
import zlib
from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
import numpy as np

from parallex.corpus import find_words
from parallex.learning import WINDOW, find_places, quote

# A sentence ends at a new line, or at one of these signs with a space after it.
END = re.compile(r"[.!?؟…]+[\"'»”)\]]*(?=\s)|\n+")
WEBSITES_AT_ONCE = 50  # We read the texts of this many websites, and more only if we need them.


@dataclass(frozen=True)
class Pair:
    """What we look for: any of the words of an idea, near one bridge word.

    Without a bridge word, we look for every use of the words.
    """

    words: tuple[str, ...]
    bridge: str = ""


@dataclass(frozen=True)
class Sentence:
    word: str  # The word of the idea that stands here
    sentence: str  # Exactly as it is in our corpus
    before: str  # The sentence before it, or nothing
    after: str
    start: int  # Its place in the text: text[start:end]
    end: int
    word_start: int  # The place of the word in the text, and of the bridge word below
    word_end: int
    bridge_start: int  # Without a bridge word, this is the word itself again.
    bridge_end: int
    text_id: str
    site: str
    url: str
    license: str
    corpus_version: str


@dataclass
class Found:
    websites: int = 0  # On how many websites the pair stands
    word_websites: int = 0  # On how many websites we saw a word of the idea at all
    sentences: list[Sentence] = field(default_factory=list)  # In their random order


# The texts that look native. `find_places` then finds the words, exactly as in `learning`.
CHOOSE_TEXTS = """
    CREATE TEMP VIEW chosen AS
    SELECT text_id AS text, text_id, site, clean_text
    FROM read_parquet({texts})
    SEMI JOIN (FROM read_parquet({origins}) WHERE origin = 'native') USING (text_id)
"""
FIND_PAIRS = """
    SELECT
        pair,
        used.site,
        used.text,
        used.word,
        used.place,
        used.last,
        list(other.place ORDER BY other.place)
    FROM asked
    JOIN places AS used ON used.word = asked.word
    JOIN places AS other
        ON other.text = used.text
        AND other.word = asked.bridge
        AND other.place NOT BETWEEN used.place AND used.last
        AND other.place BETWEEN used.place - $window AND used.last + $window
    GROUP BY ALL
    ORDER BY pair, used.site, used.text, used.place, used.word
"""
FIND_USES = """
    SELECT pair, site, text, word, place, last, []
    FROM asked JOIN places USING (word)
    WHERE bridge = ''
    ORDER BY pair, site, text, place, word
"""
COUNT_WEBSITES = """
    SELECT pair, count(DISTINCT site) FROM asked JOIN places USING (word) GROUP BY pair
"""
READ_TEXTS = """
    SELECT text_id, text, clean_text, url, license, corpus_version
    FROM read_parquet($texts)
    WHERE text_id IN (SELECT unnest($ids))
"""


def pick_sentences(
    texts: Path,
    origins: Path,
    language: str,
    pairs: list[Pair],
    most: int,
    seed: int,
    forms: dict[str, str] | None = None,
    find_foreign: Callable[[str], list[tuple[int, int]]] = lambda text: [],
    phrases: Path | None = None,
) -> list[Found]:
    """For each pair: at most `most` sentences, picked by chance.

    `forms`, `find_foreign` and `phrases` must be the same as when we counted.
    """
    found = [Found() for _ in pairs]
    with duckdb.connect() as db:
        waiting = find_websites(db, texts, origins, pairs, found, seed, forms or {}, phrases)
        seen: list[set[str]] = [set() for _ in pairs]
        while any(waiting):
            now = [websites[:WEBSITES_AT_ONCE] for websites in waiting]
            waiting = [websites[WEBSITES_AT_ONCE:] for websites in waiting]
            ids = {use.text_id for websites in now for uses in websites for use in uses}
            pages = read_pages(db, texts, ids, language, find_foreign)
            for number, websites in enumerate(now):
                for uses in websites:
                    if len(found[number].sentences) == most:
                        break
                    if sentence := first_new(uses, pages, seen[number]):
                        found[number].sentences.append(sentence)
                if len(found[number].sentences) == most:
                    waiting[number] = []
    return found


@dataclass(frozen=True)
class Use:
    site: str
    text_id: str
    word: str
    place: int  # The how-many-th word of the text it is, from 1
    last: int  # The same for its last word. Only a phrase has more than one.
    bridges: list[int]  # The same for the bridge words near it


def find_websites(
    db: duckdb.DuckDBPyConnection,
    texts: Path,
    origins: Path,
    pairs: list[Pair],
    found: list[Found],
    seed: int,
    forms: dict[str, str],
    phrases: Path | None,
) -> list[list[list[Use]]]:
    """For each pair its websites, and for each website its uses. All in a random order."""
    asked = [(n, word, pair.bridge) for n, pair in enumerate(pairs) for word in pair.words]
    needed = {word for _, *both in asked for word in both if word}
    all_forms = {form: word for form, word in forms.items() if word in needed}
    all_forms |= {word: word for word in needed}
    db.execute("CREATE TEMP TABLE asked (pair INTEGER, word VARCHAR, bridge VARCHAR)")
    db.execute("CREATE TEMP TABLE forms (form VARCHAR, word VARCHAR)")
    if not asked:
        return []
    db.executemany("INSERT INTO asked VALUES (?, ?, ?)", asked)
    db.executemany("INSERT INTO forms VALUES (?, ?)", sorted(all_forms.items()))
    db.execute(CHOOSE_TEXTS.format(texts=quote(texts), origins=quote(origins)))
    find_places(db, phrases)

    for number, websites in db.execute(COUNT_WEBSITES).fetchall():
        found[number].word_websites = websites
    uses: list[dict[str, list[Use]]] = [defaultdict(list) for _ in pairs]
    near = db.execute(FIND_PAIRS, {"window": WINDOW}).fetchall()
    for number, *use in near + db.execute(FIND_USES).fetchall():
        uses[number][use[0]].append(Use(*use))

    shuffled = []
    for number, (pair, websites) in enumerate(zip(pairs, uses, strict=True)):
        found[number].websites = len(websites)
        # The words are part of the seed, so another pair on the list never changes this one.
        name = zlib.crc32(" ".join([*pair.words, pair.bridge]).encode())
        chance = np.random.default_rng([seed, name])
        shuffled.append([mix(uses, chance) for uses in mix(list(websites.values()), chance)])
    return shuffled


def mix(things: list, chance: np.random.Generator) -> list:
    return [things[place] for place in chance.permutation(len(things))]


@dataclass(frozen=True)
class Page:
    text: str
    words: list[tuple[str, int, int]]  # Each word, with where it starts and ends in the text
    sentences: list[tuple[int, int]]
    source: dict[str, str]


def read_pages(
    db: duckdb.DuckDBPyConnection,
    texts: Path,
    ids: Iterable[str],
    language: str,
    find_foreign: Callable[[str], list[tuple[int, int]]],
) -> dict[str, Page]:
    pages = {}
    rows = db.execute(READ_TEXTS, {"texts": str(texts), "ids": sorted(ids)}).fetchall()
    for text_id, text, clean_text, url, license_, version in rows:
        words = find_words(text, language, find_foreign(text))
        if " ".join(word for word, _, _ in words) != clean_text:
            # Then every place could be wrong, and we would show the wrong sentences.
            raise ValueError(f"We can't find the words of {text_id} again. Run: parallex corpus")
        source = {"text_id": text_id, "url": url, "license": license_, "corpus_version": version}
        pages[text_id] = Page(text, words, cut(text), source)
    return pages


def first_new(uses: list[Use], pages: dict[str, Page], seen: set[str]) -> Sentence | None:
    """The first use of this website with both words in one sentence that is not a copy."""
    for use in uses:
        page = pages[use.text_id]
        sentence = sentence_of(use, page)
        if sentence is None:
            continue
        # Two copies can have other signs or spaces, so we only compare the words.
        words = " ".join(
            word
            for word, start, end in page.words
            if sentence.start <= start and end <= sentence.end
        )
        if words not in seen:
            seen.add(words)
            return sentence
    return None


def sentence_of(use: Use, page: Page) -> Sentence | None:
    """The sentence around the word, or nothing when its bridge word is not in it."""
    word_start, word_end = page.words[use.place - 1][1], page.words[use.last - 1][2]
    here = [
        number
        for number, (start, end) in enumerate(page.sentences)
        if start <= word_start and word_end <= end
    ]
    if not here:
        return None
    number = here[0]
    start, end = page.sentences[number]
    bridges = [page.words[place - 1][1:] for place in use.bridges] or [(word_start, word_end)]
    inside = [(first, last) for first, last in bridges if start <= first and last <= end]
    if not inside:
        return None
    around = {
        name: page.text[slice(*page.sentences[other])] if 0 <= other < len(page.sentences) else ""
        for name, other in (("before", number - 1), ("after", number + 1))
    }
    return Sentence(
        word=use.word,
        sentence=page.text[start:end],
        start=start,
        end=end,
        word_start=word_start,
        word_end=word_end,
        bridge_start=inside[0][0],
        bridge_end=inside[0][1],
        site=use.site,
        **around,
        **page.source,
    )


def cut(text: str) -> list[tuple[int, int]]:
    """Where each sentence starts and ends, without the empty space around it."""
    ends = [end.end() for end in END.finditer(text)] + [len(text)]
    sentences = []
    start = 0
    for end in ends:
        part = text[start:end]
        if part.strip():
            first = start + len(part) - len(part.lstrip())
            sentences.append((first, first + len(part.strip())))
        start = end
    return sentences
