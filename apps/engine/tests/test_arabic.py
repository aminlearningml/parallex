"""Do we find the Arabic passages in a Persian text, and leave the Persian alone?"""

import csv
import json
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from parallex.corpus import Source, arabic_finder, build_corpus

LIST = Path(__file__).parent.parent / "word-lists" / "arabic-or-persian.csv"
SOURCE = Source(dataset="test/texts", version="1", folder="data", license="ODC-By 1.0")


@pytest.fixture(scope="module")
def signs() -> dict[str, set[str]]:
    with open(LIST, encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    return {
        language: {row["word"] for row in rows if row["language"] == language}
        for language in ("arabic", "persian")
    }


@pytest.fixture(scope="module")
def find(signs):
    return arabic_finder(**signs)


@pytest.mark.parametrize(
    ("before", "arabic", "after"),
    [
        # With all vowel signs, the way the Quran is written.
        ("خداوند می فرماید: «", "إِنَّ اللَّهَ لَا يُغَيِّرُ مَا بِقَوْمٍ", "» و این آیه مهم است."),
        # Without vowel signs, and typed with the Persian ی and ک.
        ("در قرآن آمده است ", "ان الله لا یهدی القوم الفاسقین", " و مکرر گفته ایم که"),
        # Not religious: an Arabic advertisement in a Persian page.
        ("سنگ شکن معادن. ", "الدردشة مع المبيعات", " سنگ شکن معدن یکی از"),
        ("", "الحمد لله رب العالمين", ""),
    ],
)
def test_an_arabic_passage_is_found(find, before: str, arabic: str, after: str):
    text = before + arabic + after

    assert [text[start:end] for start, end in find(text)] == [arabic]


@pytest.mark.parametrize(
    "persian",
    [
        # Almost every noun here came from Arabic, long ago. They are Persian words now.
        "علم و دین در تاریخ و فرهنگ ملت ها تاثیر عمیق و مستقیم داشته است",
        "مطالعه کتاب باعث تقویت حافظه و افزایش اطلاعات عمومی می شود",
        # Arabic pieces that are part of a Persian name or word.
        "فارغ التحصیلان روابط بین الملل در دارالفنون",
        "حضرت آیت الله العظمی بروجردی در قم درس می داد",
        # Persian words that only start like Arabic ones.
        "والیبال، والیبال ساحلی و والیبال نشسته",
        # Written with the Arabic ي and ك, but Persian.
        "علي كتاب را به من داد و رفت",
        # Phrases that people use like any Persian word.
        "ان شاء الله فردا به خانه می رسیم",
        "قرارداد کان لم یکن تلقی می شود",
    ],
)
def test_persian_with_arabic_words_stays(find, persian: str):
    assert find(persian) == []


def test_an_arabic_passage_is_not_counted_but_stays_in_the_original(find, tmp_path: Path):
    text = "او گفت «إِنَّا لِلَّهِ وَإِنَّا إِلَيْهِ رَاجِعُونَ» و گریه کرد"
    page = {"id": "1", "url": "https://example.com/", "file_path": "crawl/1.gz", "text": text}

    report = build_corpus("fa", SOURCE, [[page]], tmp_path, find)

    [row] = pq.read_table(tmp_path / "fa.parquet").to_pylist()
    assert row["clean_text"] == "او گفت و گریه کرد"
    assert row["text"] == text
    assert report["texts with foreign passages"] == report["foreign passages left out"] == 1
    assert json.loads((tmp_path / "fa.json").read_text()) == report


def test_a_word_is_a_sign_of_one_language_only(signs):
    assert signs["arabic"] and signs["persian"]
    assert signs["arabic"].isdisjoint(signs["persian"])


def test_a_word_we_study_is_never_a_sign_of_arabic(signs):
    for name in ["anchors", "choices", "practice", "everyday", "easy"]:
        with open(LIST.with_name(f"{name}.csv"), encoding="utf-8", newline="") as file:
            assert signs["arabic"].isdisjoint(row["fa"] for row in csv.DictReader(file))
