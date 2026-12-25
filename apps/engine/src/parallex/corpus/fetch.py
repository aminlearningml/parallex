"""Reads random blocks of a big dataset, without downloading all of it."""

import random
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from itertools import batched

import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem

COLUMNS = ["id", "url", "file_path", "text"]
AT_ONCE = 8  # Blocks we read at the same time.
TRIES = 4


@dataclass(frozen=True)
class Source:
    """Where a corpus comes from. A corpus without all of this is refused (rule P2)."""

    dataset: str
    version: str
    folder: str
    license: str

    def __post_init__(self):
        for name, value in vars(self).items():
            if not value:
                raise ValueError(f"The source has no {name}")


def read_blocks(source: Source, blocks: int, seed: int) -> Iterator[list[dict]]:
    """The texts of some random blocks. The same seed gives the same blocks, in the same order."""
    files = HfFileSystem().ls(
        f"datasets/{source.dataset}@{source.version}/{source.folder}", detail=True
    )
    sizes = {file["name"]: file["size"] for file in files if file["name"].endswith(".parquet")}
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for group in batched(pick(sizes, blocks, seed), AT_ONCE, strict=False):
            yield from pool.map(read_block, group)


def pick(sizes: dict[str, int], blocks: int, seed: int) -> list[tuple[str, float]]:
    """Random places: a file, and how far into it (0 is the start, 1 the end).

    A bigger file is picked more often, so every text has about the same chance.
    """
    chance = random.Random(seed)
    names = sorted(sizes)
    picked = chance.choices(names, weights=[sizes[name] for name in names], k=blocks)
    return [(name, chance.random()) for name in picked]


def read_block(place: tuple[str, float]) -> list[dict]:
    """Reads one block. If the network fails, it tries again, and then stops with an error."""
    name, position = place
    for attempt in range(1, TRIES + 1):
        try:
            with HfFileSystem().open(name) as file:
                parquet = pq.ParquetFile(file)
                block = int(position * parquet.num_row_groups)
                return parquet.read_row_group(block, columns=COLUMNS).to_pylist()
        except Exception:
            if attempt == TRIES:
                raise
            time.sleep(2**attempt)
