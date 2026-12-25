"""Saves the sentences, but only if every one of them is really in our corpus (eval D).

It opens the texts again and trusts nothing that `pick` says. So a bug there can't give us a
sentence that nobody wrote.
"""

from dataclasses import asdict
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from parallex.evidence.pick import Found, Pair, Sentence

READ_SOURCES = """
    SELECT text_id, text, site, url, license, corpus_version, origins.origin
    FROM read_parquet($texts) AS texts
    LEFT JOIN read_parquet($origins) AS origins USING (text_id)
    WHERE text_id IN (SELECT unnest($ids))
"""
SOURCE = ["site", "url", "license", "corpus_version"]
COLUMNS = pa.schema(
    [
        ("language", pa.string()),
        ("words", pa.list_(pa.string())),  # All words of the idea
        ("bridge", pa.string()),
        ("place", pa.int64()),  # Its place in the random order, from 1
        *[
            (name, pa.int64() if kind is int else pa.string())
            for name, kind in Sentence.__annotations__.items()
        ],
    ]
)


def write_sentences(
    texts: Path, origins: Path, language: str, pairs: list[Pair], found: list[Found], file: Path
) -> None:
    """One row for each sentence. With one wrong sentence, it stops and writes nothing."""
    rows = [
        {"language": language, "words": list(pair.words), "bridge": pair.bridge, "place": place}
        | asdict(sentence)
        for pair, one in zip(pairs, found, strict=True)
        for place, sentence in enumerate(one.sentences, start=1)
    ]
    if wrong := find_wrong(texts, origins, rows):
        raise ValueError("These sentences are not in our corpus:\n" + "\n".join(wrong))
    file.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows, schema=COLUMNS), file)


def find_wrong(texts: Path, origins: Path, rows: list[dict]) -> list[str]:
    names = {
        "texts": str(texts),
        "origins": str(origins),
        "ids": sorted({row["text_id"] for row in rows}),
    }
    with duckdb.connect() as db:
        sources = {
            text_id: (text, dict(zip(SOURCE, source, strict=True)), origin)
            for text_id, text, *source, origin in db.execute(READ_SOURCES, names).fetchall()
        }
    wrong = []
    for row in rows:
        text, source, origin = sources.get(row["text_id"], ("", {}, None))
        if not row["sentence"] or text[row["start"] : row["end"]] != row["sentence"]:
            wrong.append(f"{row['text_id']}: other words")
        elif row["before"] not in text or row["after"] not in text:
            wrong.append(f"{row['text_id']}: other words before or after it")
        elif {name: row[name] for name in SOURCE} != source:
            wrong.append(f"{row['text_id']}: another source")
        elif origin != "native":
            wrong.append(f"{row['text_id']}: marked {origin}, not native")
    return wrong
