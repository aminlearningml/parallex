"""Gets our copy of the dictionary, and checks that it is exactly that copy."""

import hashlib
import shutil
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib.request import Request, urlopen

TRIES = 5
SILENCE = 60  # Seconds. After that, we ask again.
WHO = {"User-Agent": "dictionary-download/1.0"}  # The site refuses programs without a name.


@dataclass(frozen=True)
class Copy:
    """One version of the dictionary. Without all of this we refuse it (rule P2)."""

    name: str
    version: str
    address: str
    sha1: str
    license: str

    def __post_init__(self):
        for name, value in vars(self).items():
            if not value:
                raise ValueError(f"The dictionary has no {name}")


def download(copy: Copy, folder: Path, ask: Callable = urlopen) -> Path:
    """Downloads the file once. After a lost connection it goes on where it stopped."""
    file = folder / copy.address.rsplit("/", 1)[-1]
    if file.exists():
        if is_our_copy(file, copy):
            return file
        raise SystemExit(f"{file} is not the copy we chose. Delete it, and run this again.")

    folder.mkdir(parents=True, exist_ok=True)
    half = file.with_name(file.name + ".half")
    for attempt in range(1, TRIES + 1):
        try:
            get_the_rest(copy.address, half, ask)
            break
        except OSError:  # Every problem with the network is one of these.
            if attempt == TRIES:
                raise
            time.sleep(2**attempt)
    if not is_our_copy(half, copy):
        half.unlink()  # Going on with a wrong file can never make it right.
        raise SystemExit(f"{copy.address} is not the copy we chose, so we don't use it.")
    half.replace(file)
    return file


def get_the_rest(address: str, half: Path, ask: Callable) -> None:
    there = half.stat().st_size if half.exists() else 0
    headers = WHO | ({"Range": f"bytes={there}-"} if there else {})
    with ask(Request(address, headers=headers), timeout=SILENCE) as answer:
        goes_on = answer.status == 206  # Otherwise the site sends the whole file again.
        expected = int(answer.headers["Content-Length"]) + (there if goes_on else 0)
        with open(half, "ab" if goes_on else "wb") as file:
            shutil.copyfileobj(answer, file, 1 << 20)
    if half.stat().st_size < expected:
        raise ConnectionError(f"The connection stopped after {half.stat().st_size:,} bytes")


def is_our_copy(file: Path, copy: Copy) -> bool:
    with open(file, "rb") as content:
        return hashlib.file_digest(content, "sha1").hexdigest() == copy.sha1
