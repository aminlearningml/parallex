"""Reads the pages out of the big packed file, with several workers at the same time.

The file is a long row of small packed pieces, each with about 100 pages. So a worker can start
anywhere: it looks for the start of the next piece.
"""

import bz2
import html
import re
from collections.abc import Callable, Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import partial
from multiprocessing import get_context
from pathlib import Path

PIECE = b"BZh91AY&SY"  # Every packed piece starts with these signs.
SHARE = 16_000_000  # Bytes that one worker reads before it takes the next share.
STEP = 1 << 20

PAGE = re.compile(r"<page>(.*?)</page>", re.DOTALL)
TITLE = re.compile(r"<title>(.*?)</title>")
WORDS_ONLY = "<ns>0</ns>"  # Other pages are talk, help and rules.
TEXT = re.compile(r"<text[^>]*>(.*?)</text>", re.DOTALL)


@dataclass(frozen=True)
class Page:
    title: str
    text: str


def read_pages(file: Path, use: Callable[[Page], list], share: int = SHARE) -> Iterator:
    """What `use` makes of every page, in the order of the file."""
    starts = range(0, file.stat().st_size, share)
    if len(starts) == 1:  # Workers cost more time than they save.
        yield from read_share(file, use, share, 0)
        return
    # Fresh workers. A copy of a busy program can get stuck.
    with ProcessPoolExecutor(mp_context=get_context("forkserver")) as workers:
        for found in workers.map(partial(read_share, file, use, share), starts):
            yield from found


def read_share(file: Path, use: Callable[[Page], list], share: int, start: int) -> list:
    found = []
    with open(file, "rb") as packed:
        place = find_piece(packed, start)
        while place is not None and place < start + share:
            piece, place = unpack(packed, place)
            for page in PAGE.finditer(piece):
                if WORDS_ONLY in page[1] and (text := TEXT.search(page[1])):
                    title = html.unescape(TITLE.search(page[1])[1])
                    found.extend(use(Page(title, html.unescape(text[1]))))
    return found


def find_piece(packed, start: int) -> int | None:
    """The first place, at or after `start`, where a piece begins."""
    packed.seek(start)
    seen, before = b"", start
    while more := packed.read(STEP):
        seen += more
        if (found := seen.find(PIECE)) >= 0:
            return before + found
        kept = seen[-(len(PIECE) - 1) :]  # A start can be cut in two by our steps.
        before += len(seen) - len(kept)
        seen = kept
    return None


def unpack(packed, place: int) -> tuple[str, int | None]:
    """The text of one piece, and where the next one begins. A broken piece stops everything."""
    packed.seek(place)
    piece, parts = bz2.BZ2Decompressor(), []
    while not piece.eof:
        more = packed.read(STEP)
        if not more:
            raise EOFError(f"The dictionary stops in the middle, at byte {place:,}")
        parts.append(piece.decompress(more))
    after = packed.tell() - len(piece.unused_data)
    is_last = not piece.unused_data and not packed.read(1)
    return b"".join(parts).decode("utf-8"), None if is_last else after
