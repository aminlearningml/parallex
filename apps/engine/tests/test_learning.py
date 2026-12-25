"""Do we count nearby words correctly? The texts here are small enough to count by hand."""

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from parallex.cli import main
from parallex.learning import count_neighbors


def learn(
    folder: Path,
    *texts: tuple[str, str],
    studied: list[str],
    anchors: list[str],
    forms: dict[str, str] | None = None,
) -> dict[str, list[dict]]:
    """Each text is a website and its words."""
    rows = [
        {
            "site": site,
            "clean_text": words,
            "corpus_version": "test@1",
            "license": "ODC-By 1.0",
            "origin": "unchecked",
        }
        for site, words in texts
    ]
    pq.write_table(pa.Table.from_pylist(rows), folder / "texts.parquet")
    count_neighbors(folder / "texts.parquet", studied, anchors, folder / "links", forms)
    return {
        name: pq.read_table(folder / "links" / f"{name}.parquet").to_pylist()
        for name in ["links", "uses", "anchor_uses"]
    }


def test_a_persian_sentence(tmp_path: Path):
    found = learn(
        tmp_path,
        ("a.ir", "مادر برای بچه نان و آب آورد"),
        studied=["نان"],
        anchors=["آب", "مادر", "ماه"],
    )

    # نان stands near آب and مادر, but there is no ماه (moon) in this sentence.
    assert found["links"] == [
        {"word": "نان", "site": "a.ir", "anchor_id": 0, "share": 1.0},
        {"word": "نان", "site": "a.ir", "anchor_id": 1, "share": 1.0},
    ]


@pytest.mark.parametrize(
    ("words", "is_near"),
    [
        ("bread a b c d water", True),  # The 5th word after
        ("bread a b c d e water", False),  # The 6th word after
        ("water a b c d bread", True),  # The 5th word before
        ("water a b c d e bread", False),  # The 6th word before
    ],
)
def test_near_means_five_words_to_each_side(tmp_path: Path, words: str, is_near: bool):
    found = learn(tmp_path, ("a.com", words), studied=["bread"], anchors=["water"])

    assert bool(found["links"]) == is_near


def test_a_neighbor_is_never_in_another_text(tmp_path: Path):
    found = learn(
        tmp_path, ("a.com", "fresh bread"), ("a.com", "water"), studied=["bread"], anchors=["water"]
    )

    assert found["links"] == []


def test_a_word_is_not_its_own_neighbor(tmp_path: Path):
    alone = learn(tmp_path, ("a.com", "some water"), studied=["water"], anchors=["water"])
    twice = learn(tmp_path, ("a.com", "water water"), studied=["water"], anchors=["water"])

    assert alone["links"] == []
    assert twice["links"][0]["share"] == 1.0  # The other one is a real neighbor.


def test_the_share_is_counted_for_each_website(tmp_path: Path):
    found = learn(
        tmp_path,
        ("big.com", "bread water"),
        ("big.com", "bread alone here"),
        ("big.com", "just bread"),
        ("big.com", "bread again"),
        ("small.com", "water bread water"),  # Two times water, but one use of bread
        ("none.com", "bread only"),
        studied=["bread"],
        anchors=["water"],
    )

    assert {row["site"]: row["share"] for row in found["links"]} == {
        "big.com": 0.25,
        "small.com": 1.0,
    }
    # A website with no link must stay in the count, or every link looks stronger than it is.
    assert {row["site"]: row["uses"] for row in found["uses"]} == {
        "big.com": 4,
        "small.com": 1,
        "none.com": 1,
    }


def test_an_anchor_we_never_saw_is_counted_as_zero(tmp_path: Path):
    found = learn(tmp_path, ("a.com", "water water"), studied=["bread"], anchors=["water", "moon"])

    assert [(row["word"], row["uses"]) for row in found["anchor_uses"]] == [
        ("water", 2),
        ("moon", 0),
    ]


def test_another_form_counts_as_the_word(tmp_path: Path):
    found = learn(
        tmp_path,
        ("a.com", "mothers with a child"),
        ("a.com", "mother and nothing"),
        ("b.com", "a mother of kids"),
        studied=["mother"],
        anchors=["child"],
        forms={"mothers": "mother", "kids": "child", "cars": "car"},
    )

    assert found["uses"] == [
        {"word": "mother", "site": "a.com", "uses": 2},
        {"word": "mother", "site": "b.com", "uses": 1},
    ]
    assert [(row["site"], row["share"]) for row in found["links"]] == [("a.com", 0.5), ("b.com", 1)]
    assert found["anchor_uses"][0]["uses"] == 2


def test_a_word_on_the_lists_cannot_be_a_form_too(tmp_path: Path):
    with pytest.raises(ValueError, match="children"):
        learn(
            tmp_path,
            ("a.com", "children"),
            studied=["children"],
            anchors=["child"],
            forms={"children": "child"},
        )


def test_the_report_says_where_the_texts_came_from(tmp_path: Path):
    learn(tmp_path, ("a.com", "fresh bread"), studied=["bread", "moon"], anchors=["water"])
    report = json.loads((tmp_path / "links" / "report.json").read_text(encoding="utf-8"))

    assert report["corpus version"] == "test@1"
    assert report["license"] == "ODC-By 1.0"
    assert report["origin"] == "unchecked"
    assert report["words we never saw"] == 1


def test_it_says_what_to_do_when_there_are_no_texts(tmp_path: Path):
    with pytest.raises(SystemExit, match="Run this first: parallex corpus"):
        main(["--data", str(tmp_path), "learning"])
