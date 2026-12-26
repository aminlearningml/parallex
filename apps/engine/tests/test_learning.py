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
    phrases: list[tuple[str, int, int, str, bool]] | None = None,
) -> dict[str, list[dict]]:
    """Each text is a website and its words."""
    rows = [
        {
            "site": site,
            "text_id": words,
            "clean_text": words,
            "corpus_version": "test@1",
            "license": "ODC-By 1.0",
            "origin": "unchecked",
        }
        for site, words in texts
    ]
    pq.write_table(pa.Table.from_pylist(rows), folder / "texts.parquet")
    marked = None
    if phrases is not None:
        marked = folder / "phrases.parquet"
        names = ["text_id", "place", "length", "phrase", "counts"]
        rows = [dict(zip(names, row, strict=True)) for row in phrases]
        pq.write_table(pa.Table.from_pylist(rows), marked)
    count_neighbors(
        folder / "texts.parquet", studied, anchors, folder / "links", forms, phrases=marked
    )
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


LOVE = "من آب تو را دوست دارم مادر"


def test_a_phrase_counts_as_one_word(tmp_path: Path):
    found = learn(
        tmp_path,
        ("a.ir", LOVE),
        studied=["دوست داشتن", "دوست"],
        anchors=["آب", "مادر", "دوست"],
        phrases=[(LOVE, 5, 2, "دوست داشتن", True)],
    )

    # The friend is gone, as a word we study and as a bridge word.
    assert found["uses"] == [{"word": "دوست داشتن", "site": "a.ir", "uses": 1}]
    assert [row["anchor_id"] for row in found["links"]] == [0, 1]
    assert [row["uses"] for row in found["anchor_uses"]] == [1, 1, 0]


@pytest.mark.parametrize(
    ("text", "is_near"),
    [
        ("love a b c d e f water", True),  # The 5th word after the last word of the phrase
        ("love a b c d e f g water", False),
        ("water a b c d love b c", True),
        ("water a b c d e love b c", False),
    ],
)
def test_near_a_phrase_starts_at_its_ends(tmp_path: Path, text: str, is_near: bool):
    place = text.split().index("love") + 1
    found = learn(
        tmp_path,
        ("a.com", text),
        studied=["love it"],
        anchors=["water"],
        phrases=[(text, place, 3, "love it", True)],
    )

    assert bool(found["links"]) == is_near


def test_a_phrase_that_does_not_count_only_hides_its_words(tmp_path: Path):
    found = learn(
        tmp_path,
        ("a.ir", LOVE),
        ("b.ir", "یک دوست مادر"),
        studied=["دوست داشتن", "دوست"],
        anchors=["مادر"],
        phrases=[(LOVE, 5, 2, "دوست داشتن", False)],
    )

    assert found["uses"] == [{"word": "دوست", "site": "b.ir", "uses": 1}]


def test_without_phrases_in_the_texts_nothing_changes(tmp_path: Path):
    asked = {"studied": ["دوست", "مادر"], "anchors": ["آب", "دوست"]}
    texts = [("a.ir", LOVE), ("b.ir", "یک دوست مادر و آب")]
    other = ("nowhere", 1, 2, "دوست داشتن", True)

    before = learn(tmp_path, *texts, **asked)

    assert before["links"]
    assert learn(tmp_path, *texts, **asked, phrases=[other]) == before


def test_one_part_or_many_parts_give_the_same_counts(tmp_path: Path, monkeypatch):
    # Counting all websites at once can need more memory and disk than a small computer has.
    texts = [(f"{n}.com", f"bread water {n} moon bread sun") for n in range(40)]
    found = []
    for parts in (1, 8, 100):
        monkeypatch.setattr("parallex.learning.count.PARTS", parts)
        folder = tmp_path / str(parts)
        folder.mkdir()
        phrases = [(words, 1, 2, "bread water", True) for _, words in texts]
        found.append(
            learn(
                folder,
                *texts,
                studied=["bread", "bread water"],
                anchors=["moon", "sun", "never"],
                phrases=phrases,
            )
            | {"report": json.loads((folder / "links" / "report.json").read_text())}
        )

    assert found[0] == found[1] == found[2]
    assert found[0]["report"]["phrases"] == 40
    assert [row["uses"] for row in found[0]["anchor_uses"]] == [40, 40, 0]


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
