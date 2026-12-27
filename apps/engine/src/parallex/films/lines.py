"""Gets the lines that people say in films, and takes out the videos that are in the set twice."""

import csv
import json
import shutil
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from io import TextIOWrapper
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem

from parallex.corpus import Source, find_words

VIDEO = 5  # The name of a line, such as 0036100012.mp3, starts with the number of its video.
LONG = 4  # Words. Everybody says "yes" or "come here", so short lines don't show a copy.
COPY = 0.5  # A video with more than this share of its long lines in another one is a copy.
COLUMNS = pa.schema(
    {
        "video": pa.string(),
        "line": pa.int32(),  # Its place in the video, so we can show the lines around it.
        "text": pa.string(),
        "clean_text": pa.string(),
    }
)


def read_subtitles(source: Source) -> Iterator[tuple[str, str]]:
    """Every line, with the number of its video. Nothing else is kept on the computer."""
    place = f"datasets/{source.dataset}@{source.version}/{source.folder}"
    with HfFileSystem().open(place, "rb") as file:
        for row in csv.DictReader(TextIOWrapper(file, "utf-8", newline=""), delimiter="\t"):
            yield row["file_name"][:VIDEO], (row["sentence"] or "").strip()


def keep_lines(source: Source, lines: Iterable[tuple[str, str]], folder: Path) -> dict:
    """Writes the lines of each video once, and a report with their source."""
    videos = defaultdict(list)
    for video, line in lines:
        videos[video].append(line)
    copies = find_copies(videos)
    rows = [
        {"video": video, "line": number, "text": line, "clean_text": plain(line)}
        for video, said in videos.items()
        if video not in copies
        for number, line in enumerate(said)
    ]

    folder.mkdir(parents=True, exist_ok=True)
    report_file = folder / "lines.json"
    report_file.unlink(missing_ok=True)  # No report means: this file is not finished.
    pq.write_table(pa.Table.from_pylist(rows, COLUMNS), folder / "lines.parquet")
    report = {
        "dataset": source.dataset,
        "version": source.version,
        "license": source.license,
        "videos": len(videos),
        "copies we leave out": len(copies),
        "videos we keep": len(videos) - len(copies),
        "lines we keep": len(rows),
        "words we keep": sum(len(row["clean_text"].split()) for row in rows),
    }
    report_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def plain(line: str) -> str:
    """The words of a line in one spelling, as in the texts that we count."""
    return " ".join(word for word, _, _ in find_words(line, "fa"))


def find_copies(videos: dict[str, list[str]]) -> set[str]:
    """The videos that mostly repeat one earlier video. The first one stays."""
    copies, seen_in = set(), defaultdict(set)
    for video, said in videos.items():
        long = {line for line in said if len(line.split()) >= LONG}
        shared = Counter(other for line in long for other in seen_in[line])
        if shared and max(shared.values()) > COPY * len(long):
            copies.add(video)
            continue
        for line in long:
            seen_in[line].add(video)
    return copies


def delete_films(folder: Path) -> bool:
    """Deletes everything about films: the lines, and what somebody answered about them."""
    if not folder.exists():
        return False
    shutil.rmtree(folder)
    return True
