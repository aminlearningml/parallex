"""Do we pick the texts in which people write about themselves, and only those?"""

import json
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from parallex import cli
from parallex.corpus import Personal, clean, pick_personal

RULE = Personal(frozenset({"blog.ir", "ninisite.com"}), frozenset({"من", "رفتم", "میدانم"}), 0.02)
DIARY = "دیروز با بچه ها به بازار رفتم و هوا خیلی خوب بود " * 6  # 1 in 12 words says "I".
NEWS = "شهردار گفت که بازار تازه شهر تا پایان سال باز خواهد شد " * 6


def page(text: str, url: str) -> dict:
    return {"id": url, "url": url, "file_path": "crawl/file.warc.gz", "text": text}


def pick(*pages: dict) -> tuple[list[str], Counter]:
    counts = Counter()
    blocks = list(pick_personal([list(pages)], "fa", RULE, counts))
    return [raw["url"] for block in blocks for raw in block], counts


def test_a_diary_on_a_blog_comes_in():
    assert pick(page(DIARY, "https://anna.blog.ir/1"))[0] == ["https://anna.blog.ir/1"]


@pytest.mark.parametrize(
    ("text", "url", "reason"),
    [
        (NEWS, "https://anna.blog.ir/1", "not personal"),
        (DIARY, "https://news.ir/1", "not from a blog website"),
        (DIARY, "https://myblog.ir/1", "not from a blog website"),  # It only looks like blog.ir.
        (DIARY, "", "not from a blog website"),
        ("من رفتم", "https://anna.blog.ir/1", "too short to see"),
    ],
)
def test_other_texts_stay_out_and_we_count_why(text: str, url: str, reason: str):
    kept, counts = pick(page(text, url))

    assert kept == []
    assert counts == {"texts we looked at": 1, reason: 1}


def test_the_share_of_i_words_decides():
    words = ["بازار"] * 98

    assert pick(page(" ".join([*words, "من", "رفتم"]), "https://a.blog.ir/"))[0]  # 2 in 100
    assert not pick(page(" ".join([*words, "شهر", "رفتم"]), "https://a.blog.ir/"))[0]  # 1 in 100


def test_a_novel_stays_out_but_a_reader_of_novels_comes_in():
    rule = replace(RULE, stories=frozenset({"رمان"}))
    pages = [
        page("رمان عاشقانه رمان ایرانی دانلود رمان " + DIARY, "https://a.blog.ir/"),
        page("دیشب یک رمان خواندم " + DIARY, "https://b.blog.ir/"),
        page(
            DIARY * 3 + "رمان رمان رمان " + DIARY * 3, "https://c.blog.ir/"
        ),  # Only the ends count.
    ]
    counts = Counter()
    [kept] = pick_personal([pages], "fa", rule, counts)

    assert [raw["url"] for raw in kept] == ["https://b.blog.ir/", "https://c.blog.ir/"]
    assert counts["looks like a novel"] == 1


def test_a_word_with_a_half_space_counts_too():
    text = " ".join(["بازار"] * 60 + ["می\u200cدانم"] * 2)

    assert pick(page(text, "https://a.blog.ir/"))[0]


def test_the_step_writes_its_own_corpus_with_its_source(tmp_path: Path, monkeypatch):
    english = "yesterday i went to the market with my sister and it was nice " * 6
    pages = {
        "fas_Arab": [page(DIARY, "https://anna.blog.ir/1"), page(NEWS, "https://news.ir/2")],
        "CC-MAIN": [page(english, "https://anna.blogspot.com/1")],
    }
    asked = []

    def read_blocks(source, blocks, seed):
        asked.append(blocks)
        return [next(texts for name, texts in pages.items() if name in source.folder)]

    monkeypatch.setattr(cli, "read_blocks", read_blocks)
    cli.main(["--data", str(tmp_path), "personal", "--blocks", "3"])

    folder = tmp_path / "personal" / "texts"
    texts = pq.read_table(folder / "fa.parquet").to_pylist()
    report = json.loads((folder / "fa.json").read_text())
    assert asked == [3, 3]
    assert [text["url"] for text in texts] == ["https://anna.blog.ir/1"]
    assert texts[0]["license"] == "ODC-By 1.0"
    assert texts[0]["origin"] == "unchecked"  # The native filter is the next step (RFC-009).
    assert report["texts we looked at"] == 2
    assert report["picked as personal"] == report["texts kept"] == 1
    assert pq.read_table(folder / "en.parquet").num_rows == 1
    assert not (tmp_path / "texts").exists()  # The main corpus is never touched.


def test_the_same_simple_rule_marks_the_personal_texts_of_both_languages(tmp_path: Path):
    texts = tmp_path / "personal" / "texts"
    texts.mkdir(parents=True)
    pages = {
        "fa": [DIARY, DIARY + " مترجم: رضا کریمی", "درمان عفونت " * 40],
        "en": [
            "my day was nice " * 20,
            "my day " * 40 + "Translated by Ann Smith",
            "infection " * 80,
        ],
    }
    for language, rows in pages.items():
        table = [
            {"text_id": str(n), "text": text, "clean_text": clean(text, language)}
            for n, text in enumerate(rows)
        ]
        pq.write_table(pa.Table.from_pylist(table), texts / f"{language}.parquet")
    # The main texts are not there. This step doesn't need them.
    cli.main(["--data", str(tmp_path), "origin", "--personal"])

    for language in pages:
        marks = pq.read_table(tmp_path / "personal" / "origins" / f"{language}.parquet")
        assert marks["origin"].to_pylist() == ["native", "translated", "unchecked"], language
    simple = tmp_path / "personal" / "origins" / "simple" / "fa.parquet"
    assert pq.read_table(simple)["origin"].to_pylist() == ["native", "translated", "unchecked"]
    assert not (tmp_path / "origins").exists()


def test_it_says_what_to_run_first(tmp_path: Path):
    with pytest.raises(SystemExit, match="Run this first: parallex personal"):
        cli.main(["--data", str(tmp_path), "origin", "--personal"])
