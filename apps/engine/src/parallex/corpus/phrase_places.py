"""Marks where the phrases stand in all texts of a language (RFC-008).

The counting only reads clean words, where the full stops are gone. So this step reads the original
texts once, and writes down the places.
"""

import json
import os
from collections import Counter
from collections.abc import Callable, Iterator
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import batched
from multiprocessing import get_context
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from parallex.corpus.clean import find_words
from parallex.corpus.phrases import Card, may_have, phrases_among

COLUMNS = pa.schema(
    [
        ("text_id", pa.string()),
        ("place", pa.int32()),  # The how-many-th word of the text it starts at, from 1
        ("length", pa.int32()),  # In words
        ("phrase", pa.string()),
        ("counts", pa.bool_()),  # If not, it only hides its words.
    ]
)
AT_ONCE = 2_000  # Texts for one worker
READ_TEXTS = "SELECT text_id, text, clean_text FROM read_parquet($texts)"

Finder = Callable[[str], list[tuple[int, int]]]


def no_passages(text: str) -> list[tuple[int, int]]:
    return []


def no_finder() -> Finder:
    return no_passages


def mark_phrases(
    texts: Path,
    language: str,
    cards: list[Card],
    folder: Path,
    make_finder: Callable[[], Finder] = no_finder,
) -> dict:
    """Writes one row for each phrase. `make_finder` gives the passages that we didn't count.

    A finder can't travel to another worker, so each worker makes its own.
    """
    folder.mkdir(parents=True, exist_ok=True)
    file, report_file = folder / f"{language}.parquet", folder / f"{language}.json"
    report_file.unlink(missing_ok=True)  # No report means: this file is not finished.
    found = Counter()
    work = partial(mark_some, language=language, cards=cards, make_finder=make_finder)
    with pq.ParquetWriter(file, COLUMNS) as writer:
        for rows in in_workers(work, read_texts(texts)) if cards else ():
            found.update((row["phrase"], row["counts"]) for row in rows)
            writer.write_table(pa.Table.from_pylist(rows, schema=COLUMNS))
    report = {
        card.phrase: {"counts": found[card.phrase, True], "only hidden": found[card.phrase, False]}
        for card in cards
    }
    report_file.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def read_texts(texts: Path) -> Iterator[list[tuple[str, str, str]]]:
    with duckdb.connect() as db:
        db.execute(READ_TEXTS, {"texts": str(texts)})
        while rows := db.fetchmany(AT_ONCE):
            yield rows


def in_workers(work: Callable, parts: Iterator[list]) -> Iterator[list[dict]]:
    """The answers in the order of the texts, so the same texts always give the same file."""
    workers = os.cpu_count() or 1
    # New workers, not copies of this process: DuckDB is busy here, and a copy of that can hang.
    with ProcessPoolExecutor(workers, get_context("spawn")) as pool:
        # A few parts at a time, so we never keep all texts in the memory.
        for some in batched(parts, workers * 2, strict=False):
            # Starting workers takes longer than reading a few texts.
            yield from map(work, some) if len(some) == 1 else pool.map(work, some)


def mark_some(
    texts: list[tuple[str, str, str]],
    language: str,
    cards: list[Card],
    make_finder: Callable[[], Finder],
) -> list[dict]:
    find_foreign = make_finder()
    rows = []
    for text_id, text, clean_text in texts:
        # Most texts have no phrase, and the clean words tell us that much faster.
        if not may_have(clean_text.split(" "), cards):
            continue
        words = find_words(text, language, find_foreign(text))
        if " ".join(word for word, *_ in words) != clean_text:
            # Then every place could be wrong.
            raise ValueError(f"We can't find the words of {text_id} again. Run: parallex corpus")
        rows += [
            {
                "text_id": text_id,
                "place": one.place + 1,
                "length": one.length,
                "phrase": one.phrase,
                "counts": one.counts,
            }
            for one in phrases_among(words, text, cards)
        ]
    return rows
