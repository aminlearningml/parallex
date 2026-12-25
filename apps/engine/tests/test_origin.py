"""Do we find the texts that say they are translated? The examples are from real pages."""

import csv
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from parallex.corpus import Sign, find_signs

LIST = Path(__file__).parent.parent / "word-lists" / "translation-signs.csv"
with open(LIST, encoding="utf-8", newline="") as file:
    ROWS = list(csv.DictReader(file))


def mark(folder: Path, language: str, *texts: str) -> list[tuple[str, str | None]]:
    rows = [{"text_id": str(place), "text": text} for place, text in enumerate(texts)]
    file = folder / f"{language}.parquet"
    pq.write_table(pa.Table.from_pylist(rows), file)
    signs = [Sign(row["sign"], row["pattern"]) for row in ROWS if row["language"] == language]
    find_signs(file, signs, folder / "origins")
    found = pq.read_table(folder / "origins" / f"{language}.parquet").to_pylist()
    assert [row["text_id"] for row in found] == [row["text_id"] for row in rows]
    return [(row["origin"], row["sign"]) for row in found]


@pytest.mark.parametrize("row", ROWS, ids=lambda row: f"{row['language']}: {row['sign']}")
def test_each_sign_finds_its_example_and_not_the_other_one(tmp_path: Path, row: dict):
    found = mark(tmp_path, row["language"], row["example"], row["not_a_sign"])

    assert found[0][0] == "translated"
    assert found[1] == ("unchecked", None)


def test_the_name_of_the_sign_is_kept(tmp_path: Path):
    assert mark(tmp_path, "fa", "برگردان: پویا موحد") == [("translated", "rendering")]


def test_two_signs_are_still_one_text(tmp_path: Path):
    found = mark(tmp_path, "fa", "منبع: healthline مترجم: فاطمه افشاریان", "او نان خرید")

    assert found == [("translated", "translator"), ("unchecked", None)]


def test_arabic_letters_do_not_hide_a_sign(tmp_path: Path):
    assert mark(tmp_path, "fa", "به نقل از خبرگزاري رويترز")[0][0] == "translated"


def test_the_translation_of_a_verse_does_not_make_the_page_translated(tmp_path: Path):
    verse = "ترجمه: خداوند نگرداند آنچه قومی در آن باشند از نیکویی تا آنگاه که خود آن را تغییر دهند"

    assert mark(tmp_path, "fa", verse) == [("unchecked", None)]


def test_a_translator_in_the_middle_belongs_to_a_book(tmp_path: Path):
    long = "این کتاب را خواندم. " * 30
    found = mark(tmp_path, "fa", long + "مترجم: رضا " + long, long + "مترجم: رضا")

    assert [origin for origin, _ in found] == ["unchecked", "translated"]
