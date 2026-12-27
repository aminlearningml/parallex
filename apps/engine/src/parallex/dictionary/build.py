"""Makes one file with the meanings of every word, and a report about it."""

from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from parallex.dictionary.copying import Copy
from parallex.dictionary.meanings import Found, Meaning, find_meanings, join
from parallex.dictionary.pages import read_pages
from parallex.jsonfile import write_json

COLUMNS = pa.schema(
    {
        "language": pa.string(),
        "word": pa.string(),
        "meaning": pa.string(),
        "page": pa.string(),
        "leads_to": pa.list_(pa.string()),
        "group": pa.int32(),
    }
)
Dictionary = dict[tuple[str, str], list[Meaning]]  # For each language and word


def build_dictionary(copy: Copy, file: Path, folder: Path) -> dict:
    report_file = folder / "report.json"
    report_file.unlink(missing_ok=True)  # No report means: this is not finished.
    dictionary = by_word(read_pages(file, find_meanings))
    rows = [
        {
            "language": language,
            "word": word,
            "meaning": meaning.text,
            "page": meaning.page,
            "leads_to": sorted(meaning.leads_to),
            "group": meaning.group,
        }
        for (language, word), meanings in sorted(dictionary.items())
        for meaning in meanings
    ]
    pq.write_table(pa.Table.from_pylist(rows, COLUMNS), folder / "meanings.parquet")

    report = {
        "name": copy.name,
        "version": copy.version,
        "address": copy.address,
        "sha1": copy.sha1,
        "license": copy.license,
    }
    for language in ("en", "fa"):
        words = [meanings for (its, _), meanings in dictionary.items() if its == language]
        several = sum(len({meaning.group for meaning in meanings}) > 1 for meanings in words)
        report[f"{language}, words"] = len(words)
        report[f"{language}, words with several meanings"] = several
    write_json(report_file, report)
    return report


def by_word(found: Iterable[Found]) -> Dictionary:
    """We leave out English words without any Persian translation: nothing connects them."""
    words = defaultdict(list)
    for meaning in found:
        words[meaning.language, meaning.word].append(meaning)
    return {
        (language, word): join(meanings)
        for (language, word), meanings in words.items()
        if language == "fa" or any(meaning.leads_to for meaning in meanings)
    }


def read_dictionary(folder: Path) -> Dictionary:
    if not (folder / "report.json").exists():
        raise SystemExit(f"{folder} is not ready yet. Run this first: parallex dictionary")
    dictionary = defaultdict(list)
    for row in pq.read_table(folder / "meanings.parquet").to_pylist():
        meaning = Meaning(row["meaning"], row["page"], frozenset(row["leads_to"]), row["group"])
        dictionary[row["language"], row["word"]].append(meaning)
    return dict(dictionary)
