"""Do we pick the texts in which people write about themselves, and only those?"""

import json
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from parallex import cli
from parallex.corpus import Personal, pick_personal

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


def test_personal_texts_wait_for_the_marks_of_the_main_texts(tmp_path: Path):
    for folder in ("texts", "personal/texts"):
        (tmp_path / folder).mkdir(parents=True)
        for language in ("fa", "en"):
            (tmp_path / folder / f"{language}.parquet").touch()

    # The Persian filter learns from the main texts, so their marks must be there first.
    with pytest.raises(SystemExit, match="Run this first: parallex origin"):
        cli.main(["--data", str(tmp_path), "origin", "--personal"])


def test_the_personal_marks_go_to_their_own_folder(tmp_path: Path, monkeypatch):
    for folder in ("texts", "personal/texts", "origins"):
        (tmp_path / folder).mkdir(parents=True)
        for language in ("fa", "en"):
            (tmp_path / folder / f"{language}.parquet").touch()
    calls = {"find_signs": [], "mark_native": [], "leave_out_topics": []}
    for name, seen in calls.items():
        monkeypatch.setattr(cli, name, lambda *a, seen=seen, **_: seen.append(a) or {"texts": 1})
    cli.main(["--data", str(tmp_path), "origin", "--personal"])

    texts, origins = tmp_path / "personal" / "texts", tmp_path / "personal" / "origins"
    main = (tmp_path / "texts" / "fa.parquet", tmp_path / "origins" / "fa.parquet")
    assert [(a[0], a[2]) for a in calls["find_signs"]] == [
        (texts / "fa.parquet", origins),
        (texts / "en.parquet", origins),
    ]
    [judged] = calls["mark_native"]
    assert judged[:2] == (texts / "fa.parquet", origins / "fa.parquet")
    assert judged[-1] == main
    assert [a[1] for a in calls["leave_out_topics"]] == [
        origins / "fa.parquet",
        origins / "en.parquet",
    ]
