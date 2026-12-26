"""Builds one corpus: keeps the good texts, and writes them down with their source."""

import json
from collections import Counter
from collections.abc import Callable, Iterable
from pathlib import Path
from urllib.parse import urlsplit

import pyarrow as pa
import pyarrow.parquet as pq

from parallex.corpus.clean import clean
from parallex.corpus.fetch import Source

COLUMNS = pa.schema(
    {
        name: pa.string()
        for name in [
            "text_id",
            "language",
            "url",
            "site",
            "crawl_file",
            "license",
            "corpus_version",
            "origin",
            "text",
            "clean_text",
        ]
    }
)


def build_corpus(
    language: str,
    source: Source,
    blocks: Iterable[list[dict]],
    folder: Path,
    find_foreign: Callable[[str], list[tuple[int, int]]] = lambda text: [],
    articles: bool = False,
) -> dict:
    """Writes <language>.parquet with the texts, and <language>.json with where they came from.

    `find_foreign` says which passages are in another language. They stay in `text`, but not in
    `clean_text`, so nobody counts them.

    `articles` is for Wikipedia. It is one website, so there each article counts once (RFC-010).
    The number of the article then stands where the website stands.
    """
    counts = Counter()
    sites = set()
    seen = set()
    folder.mkdir(parents=True, exist_ok=True)
    unfinished = folder / f"{language}.unfinished"

    with pq.ParquetWriter(unfinished, COLUMNS, compression="zstd") as file:
        for block in blocks:
            kept = []
            for raw in block:
                counts["texts read"] += 1
                site = raw["id"] if articles else site_of(raw["url"])
                foreign = find_foreign(raw["text"])
                clean_text = clean(leave_out(raw["text"], foreign), language)
                start = clean_text[:200]
                if not site:
                    counts["dropped: no address"] += 1
                elif site == "wikipedia.org" or site.endswith(".wikipedia.org"):
                    counts["dropped: Wikipedia"] += 1  # It is our second corpus (ADR-001).
                elif not clean_text:
                    counts["dropped: no words"] += 1
                elif start in seen:
                    counts["dropped: copy"] += 1
                else:
                    seen.add(start)
                    sites.add(site)
                    counts["texts kept"] += 1
                    counts["words"] += clean_text.count(" ") + 1
                    if foreign:
                        counts["texts with foreign passages"] += 1
                        counts["foreign passages left out"] += len(foreign)
                    kept.append(
                        {
                            "text_id": raw["id"],
                            "language": language,
                            "url": raw["url"],
                            "site": site,
                            "crawl_file": raw["file_path"],
                            "license": source.license,
                            "corpus_version": f"{source.dataset}@{source.version}",
                            "origin": "unchecked",  # Native or translated? Nobody looked yet.
                            "text": raw["text"],
                            "clean_text": clean_text,
                        }
                    )
            file.write_table(pa.Table.from_pylist(kept, schema=COLUMNS))

    # Only a finished file gets its real name, so nobody can use half a corpus by mistake.
    unfinished.replace(folder / f"{language}.parquet")
    report = {
        "language": language,
        **vars(source),
        **counts,
        "articles" if articles else "websites": len(sites),
    }
    (folder / f"{language}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def leave_out(text: str, passages: list[tuple[int, int]]) -> str:
    """The text without these passages. Each one becomes a new line."""
    kept = []
    after = 0
    for start, end in passages:
        kept.append(text[after:start])
        after = end
    return "\n".join([*kept, text[after:]])


def site_of(url: str | None) -> str:
    """The website of a page: https://www.example.com/a becomes example.com"""
    try:
        return (urlsplit(url or "").hostname or "").removeprefix("www.")
    except ValueError:  # The address is broken.
        return ""
