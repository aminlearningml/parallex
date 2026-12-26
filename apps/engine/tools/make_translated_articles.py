"""Makes word-lists/wikipedia-translated.csv: articles that were made with a translation tool.

Wikipedia puts a tag on an edit that was made with its translation tool. The tags know the number of
the edit, but not the article. So we also read the edit history, which has both. It is a file of
3.5 GB, and it takes about 25 minutes. We keep nothing of it but the numbers.

    python tools/make_translated_articles.py 20261101

The number is the date of the files on https://dumps.wikimedia.org/fawiki/. Old ones disappear
there after some months, so take a new one. Edits after LAST_EDIT don't count.
"""

import csv
import gzip
import re
import sys
import urllib.request
from collections.abc import Iterable, Iterator
from pathlib import Path

LIST = Path(__file__).parent.parent / "word-lists" / "wikipedia-translated.csv"
FILES = "https://dumps.wikimedia.org/fawiki/{date}/fawiki-{date}-{name}.gz"
CLIENT = {"User-Agent": "read-public-dumps/1.0"}
TAGS = {"contenttranslation", "sectiontranslation"}  # A whole article, or a part of one
# Our corpus version is from 2023-11-01. Edits are numbered in order, so a later one has a higher
# number. This is the first edit of the last article that our version has.
LAST_EDIT = 38_175_727

TAG_NAME = re.compile(rb"\((\d+),'([^']+)',")
# Number, recent change, log, edit, details, tag
TAGGED_EDIT = re.compile(
    rb"\(\d+,(?:NULL|\d+),(?:NULL|\d+),(\d+),(?:NULL|'(?:[^'\\]|\\.)*'),(\d+)\)"
)


def find_tags(lines: Iterable[bytes]) -> set[int]:
    """The numbers of the tags in TAGS."""
    return {
        int(number)
        for line in lines
        for number, name in TAG_NAME.findall(line)
        if name.decode() in TAGS
    }


def find_edits(lines: Iterable[bytes], tags: set[int], last: int) -> set[int]:
    """The edits that have one of these tags."""
    return {
        int(edit)
        for line in lines
        for edit, tag in TAGGED_EDIT.findall(line)
        if int(tag) in tags and int(edit) <= last
    }


def find_articles(lines: Iterable[bytes], edits: set[int]) -> Iterator[int]:
    """The articles with one of these edits. Talk pages and such don't count."""
    page, is_article, in_edit, found = 0, False, False, False
    for line in lines:
        line = line.strip()
        if line == b"<page>":
            page, found = 0, False
        elif line.startswith(b"<ns>"):
            is_article = line == b"<ns>0</ns>"
        elif line == b"<revision>":
            in_edit = True
        elif line.startswith(b"<id>"):
            # The first number is the one of the page. After that, each edit starts with its own.
            # The number of the person comes later, and we skip it.
            number = int(line[4:-5])
            if not page:
                page = number
            elif in_edit:
                in_edit = False
                if is_article and not found and number in edits:
                    found = True
                    yield page


def read(date: str, name: str) -> Iterator[bytes]:
    # Wikimedia refuses programs that don't give a name.
    request = urllib.request.Request(FILES.format(date=date, name=name), headers=CLIENT)
    with (
        urllib.request.urlopen(request) as answer,
        gzip.open(answer) as lines,
    ):
        yield from lines


def main(date: str) -> None:
    tags = find_tags(read(date, "change_tag_def.sql"))
    edits = find_edits(read(date, "change_tag.sql"), tags, LAST_EDIT)
    print(f"{len(edits)} edits. Now the history, which takes long.")
    articles = sorted(find_articles(read(date, "stub-meta-history.xml"), edits))
    with open(LIST, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["language", "article"])
        writer.writerows(("fa", article) for article in articles)
    print(f"{len(articles)} articles")


if __name__ == "__main__":
    main(sys.argv[1])
