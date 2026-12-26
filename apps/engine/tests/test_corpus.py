"""Are the texts cleaned well, and do we always know where they came from?"""

import json
import random
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from parallex.corpus import Source, build_corpus, clean, fetch
from parallex.corpus.fetch import pick

SOURCE = Source(dataset="test/texts", version="1", folder="data", license="ODC-By 1.0")


@pytest.mark.parametrize(
    ("written", "counted"),
    [
        ("كتاب", "کتاب"),  # Arabic ك
        ("علي", "علی"),  # Arabic ي
        ("می‌کند", "میکند"),  # The half-space
        ("گَرم", "گرم"),  # A vowel sign
        ("ســلام", "سلام"),  # A stretched word
        ("آب، نان و ۳ سیب!", "آب نان و سیب"),  # Signs and numbers
        ("قیمت iPhone در ایران", "قیمت در ایران"),  # Words in another alphabet
    ],
)
def test_a_persian_word_has_one_spelling(written: str, counted: str):
    assert clean(written, "fa") == counted


def test_english_has_no_capital_letters():
    assert clean("Water, bread & 2 fish", "en") == "water bread fish"


def page(text: str, url: str = "https://www.example.com/page", id: str = "1") -> dict:
    return {"id": id, "url": url, "file_path": "crawl/file.warc.gz", "text": text}


def build(folder: Path, *pages: dict) -> tuple[dict, list[dict]]:
    report = build_corpus("fa", SOURCE, [list(pages)], folder)
    return report, pq.read_table(folder / "fa.parquet").to_pylist()


def test_every_text_keeps_its_source_and_its_original(tmp_path: Path):
    _, texts = build(tmp_path, page("او می‌رود."))

    assert texts == [
        {
            "text_id": "1",
            "language": "fa",
            "url": "https://www.example.com/page",
            "site": "example.com",
            "crawl_file": "crawl/file.warc.gz",
            "license": "ODC-By 1.0",
            "corpus_version": "test/texts@1",
            "origin": "unchecked",
            "text": "او می‌رود.",
            "clean_text": "او میرود",
        }
    ]


def test_texts_we_cannot_use_are_dropped_and_counted(tmp_path: Path):
    report, texts = build(
        tmp_path,
        page("آب سرد است"),
        page("آب سرد است", url="https://copy.com/"),
        page("متن بی نشانی", url=""),
        page("یک دانشنامه", url="https://fa.wikipedia.org/wiki/x"),
        page("123"),
    )

    assert len(texts) == report["texts kept"] == 1
    assert report["texts read"] == 5
    for reason in ["copy", "no address", "Wikipedia", "no words"]:
        assert report[f"dropped: {reason}"] == 1
    assert json.loads((tmp_path / "fa.json").read_text()) == report


def test_a_download_that_stops_halfway_leaves_no_corpus(tmp_path: Path):
    def blocks():
        yield [page("آب")]
        raise ConnectionError

    with pytest.raises(ConnectionError):
        build_corpus("fa", SOURCE, blocks(), tmp_path)

    assert not (tmp_path / "fa.parquet").exists()


def test_a_source_without_a_license_is_refused():
    with pytest.raises(ValueError, match="no license"):
        Source(dataset="test/texts", version="1", folder="data", license="")


def test_the_same_seed_picks_the_same_texts():
    sizes = {"b.parquet": 100, "a.parquet": 300}
    other_order = {"a.parquet": 300, "b.parquet": 100}

    assert pick(sizes, 50, seed=1) == pick(other_order, 50, seed=1)
    assert pick(sizes, 50, seed=1) != pick(sizes, 50, seed=2)


def test_a_big_file_is_read_in_parts_without_losing_or_repeating_a_block(tmp_path, monkeypatch):
    rows = [{"id": str(n), "url": "u", "file_path": "f", "text": "t"} for n in range(300)]
    pq.write_table(pa.Table.from_pylist(rows), tmp_path / "a.parquet", row_group_size=1)
    chance = random.Random(1)
    positions = [chance.random() for _ in range(200)]  # Some of them hit the same block.
    monkeypatch.setattr(fetch, "HfFileSystem", lambda: LocalHub(tmp_path))
    monkeypatch.setattr(fetch, "pick", lambda *_: {"a.parquet": positions})
    source = Source(dataset="d", version="1", folder="f", license="l")
    blocks = list(fetch.read_blocks(source, 200, 1))

    assert [int(block[0]["id"]) for block in blocks] == sorted({int(p * 300) for p in positions})
    assert len(blocks) > fetch.PART


class LocalHub:
    def __init__(self, folder):
        self.folder = folder

    def ls(self, _, detail):
        return [{"name": file.name, "size": 1} for file in self.folder.iterdir()]

    def open(self, name):
        return open(self.folder / name, "rb")
