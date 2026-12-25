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
AT_ONCE = 4  # Files we read at the same time.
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
    hub = HfFileSystem()
    files = hub.ls(f"datasets/{source.dataset}@{source.version}/{source.folder}", detail=True)
    sizes = {file["name"]: file["size"] for file in files if file["name"].endswith(".parquet")}
    places = pick(sizes, blocks, seed)
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for group in batched(places.items(), AT_ONCE, strict=False):
            for texts in pool.map(lambda place: read_file(hub, *place), group):
                yield from texts


def pick(sizes: dict[str, int], blocks: int, seed: int) -> dict[str, list[float]]:
    """Random places: for each file, how far into it we read (0 is the start, 1 the end).

    A bigger file is picked more often, so every text has about the same chance.
    """
    chance = random.Random(seed)
    names = sorted(sizes)
    places = {}
    for name in sorted(chance.choices(names, weights=[sizes[n] for n in names], k=blocks)):
        places.setdefault(name, []).append(chance.random())
    return places


def read_file(hub: HfFileSystem, name: str, positions: list[float]) -> list[list[dict]]:
    """Reads some blocks of one file. If the network fails, it tries again, then stops.

    We open each file only once: Hugging Face makes us wait after too many requests.
    """
    for attempt in range(1, TRIES + 1):
        try:
            with hub.open(name) as file:
                parquet = pq.ParquetFile(file)
                # A set, so the same block is never read twice.
                numbers = sorted({int(p * parquet.num_row_groups) for p in positions})
                return [parquet.read_row_group(n, columns=COLUMNS).to_pylist() for n in numbers]
        except Exception:
            if attempt == TRIES:
                raise
            time.sleep(2**attempt)
