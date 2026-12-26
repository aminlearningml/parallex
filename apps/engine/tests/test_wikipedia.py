"""Do we get the articles of Wikipedia, and do the translated ones stay out?"""

import csv
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from parallex import cli
from parallex.corpus import Sign, Source, build_corpus, fetch, mark_articles

LIST = Path(__file__).parent.parent / "word-lists" / "wikipedia-signs.csv"
with open(LIST, encoding="utf-8", newline="") as file:
    ROWS = list(csv.DictReader(file))
SIGNS = [Sign(row["sign"], row["pattern"]) for row in ROWS]
SOURCE = Source(dataset="test/articles", version="1", folder="data", license="CC BY-SA 4.0")


def article(number: int, text: str, title: str = "آب") -> dict:
    url = f"https://fa.wikipedia.org/wiki/{title}"
    return {"id": str(number), "url": url, "title": title, "text": text}


def mark(folder: Path, *texts: str, translated: tuple[str, ...] = ()) -> tuple[dict, list[tuple]]:
    """The first text is article 0, and so on."""
    rows = [
        {"text_id": str(number), "text": text, "clean_text": text}
        for number, text in enumerate(texts)
    ]
    pq.write_table(pa.Table.from_pylist(rows), folder / "fa.parquet")
    report = mark_articles(folder / "fa.parquet", list(translated), SIGNS, folder / "origins")
    found = pq.read_table(folder / "origins" / "fa.parquet").to_pylist()
    assert [row["text_id"] for row in found] == [row["text_id"] for row in rows]
    return report, [(row["origin"], row["sign"]) for row in found]


def test_each_article_counts_as_its_own_website(tmp_path: Path):
    # The title of the second one ends like the address of Wikipedia itself.
    pages = [article(7, "آب سرد است"), article(8, "نان گرم است", title="fa.wikipedia.org")]
    pages = [page | {"file_path": "a.parquet"} for page in pages]
    report = build_corpus("fa", SOURCE, [pages], tmp_path, articles=True)
    texts = pq.read_table(tmp_path / "fa.parquet").to_pylist()

    assert [text["site"] for text in texts] == ["7", "8"]
    assert texts[0]["url"] == "https://fa.wikipedia.org/wiki/آب"
    assert texts[0]["license"] == "CC BY-SA 4.0"
    assert report["articles"] == 2
    assert "websites" not in report


@pytest.mark.parametrize("row", ROWS, ids=lambda row: row["pattern"][:20])
def test_each_sign_finds_its_example_and_not_the_other_one(tmp_path: Path, row: dict):
    _, found = mark(tmp_path, row["example"], row["not_a_sign"])

    assert found == [("translated", row["sign"]), ("native", None)]


def test_an_article_from_the_translation_tool_stays_out(tmp_path: Path):
    report, found = mark(tmp_path, "آب سرد است", "نان", translated=("0", "99"))

    assert found == [("translated", "translation tool"), ("native", None)]
    assert report["translated"] == report["native"] == 1
    assert report["words we keep"] == 1
    assert report["share of all words we keep"] == 0.25


def test_an_article_about_the_english_wikipedia_is_not_translated(tmp_path: Path):
    about = "ویکی‌پدیای انگلیسی بزرگ است. " + "این متن دربارهٔ آن است. " * 100

    assert mark(tmp_path, about)[1] == [("native", None)]


def test_every_article_is_read_once(tmp_path: Path, monkeypatch):
    for name, numbers in [("b.parquet", range(60, 65)), ("a.parquet", range(60))]:
        rows = [article(number, "آب") for number in numbers]
        pq.write_table(pa.Table.from_pylist(rows), tmp_path / name, row_group_size=1)
    monkeypatch.setattr(fetch, "HfFileSystem", lambda: LocalHub(tmp_path))
    texts = [text for block in fetch.read_all_blocks(SOURCE) for text in block]

    assert [text["id"] for text in texts] == [str(number) for number in range(65)]
    assert texts[0]["file_path"] == "a.parquet"  # Wikipedia has no crawl file.
    assert texts[-1]["file_path"] == "b.parquet"


@pytest.fixture
def step(tmp_path: Path, monkeypatch) -> Path:
    """What `parallex wikipedia` makes of a few articles."""
    texts = {
        "fa": [
            article(1, "نان و آب. نان سرد است. نان"),
            article(2, "دوستت دارم. آب"),
            article(3, "نان گرم است. منابع: ویکی‌پدیای انگلیسی"),
        ],
        "en": [article(1, "He is afraid of water. Wikipedia contributors")],
    }

    def read(source: Source, *_):
        page = {"file_path": "a.parquet"}
        return [[text | page for text in texts[source.folder.split(".")[-1]]]]

    monkeypatch.setattr(cli, "read_all_blocks", read)
    monkeypatch.setattr(cli, "read_blocks", read)
    cli.main(["--data", str(tmp_path), "wikipedia"])
    return tmp_path / "wikipedia"


def test_the_step_keeps_wikipedia_apart_with_its_source(step: Path):
    marks = {
        language: pq.read_table(step / "origins" / f"{language}.parquet")["origin"].to_pylist()
        for language in ("fa", "en")
    }

    assert marks == {"fa": ["native", "native", "translated"], "en": ["native"]}
    report = json.loads((step / "texts" / "fa.json").read_text(encoding="utf-8"))
    assert report["dataset"] == "wikimedia/wikipedia"
    assert [file.name for file in step.parent.iterdir()] == ["wikipedia"]


def test_the_step_counts_each_native_article_once(step: Path):
    uses, english = (
        pq.read_table(step / "links" / language / "uses.parquet").to_pylist()
        for language in ("fa", "en")
    )

    # Article 1 has the word three times, and article 3 is translated.
    assert {"word": "نان", "site": "1", "uses": 3} in uses
    assert {row["site"] for row in uses} == {"1", "2"}
    assert {"word": "afraid of", "site": "1", "uses": 1} in english  # A phrase is one word.
    assert not (step / "links" / "simple").exists()  # Only web pages have a second filter.


def test_we_can_count_again_without_getting_the_articles(step: Path, monkeypatch):
    before = (step / "links" / "fa" / "links.parquet").read_bytes()
    (step / "links" / "fa" / "links.parquet").unlink()
    monkeypatch.setattr(cli, "read_all_blocks", None)  # Using it would fail.
    cli.main(["--data", str(step.parent), "wikipedia", "--count-only"])

    assert (step / "links" / "fa" / "links.parquet").read_bytes() == before


def test_without_articles_there_is_nothing_to_count(tmp_path: Path):
    with pytest.raises(SystemExit, match="Run this first: parallex wikipedia"):
        cli.main(["--data", str(tmp_path), "wikipedia", "--count-only"])


class LocalHub:
    def __init__(self, folder: Path):
        self.folder = folder

    def ls(self, _, detail):
        return [{"name": file.name, "size": 1} for file in self.folder.iterdir()]

    def open(self, name):
        return open(self.folder / name, "rb")
