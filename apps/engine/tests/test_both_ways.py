"""A gap counts only when both filters for translated texts show it (RFC-004)."""

import json
import shutil
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from test_ideas import HEART_ANCHORS, make_ideas

from parallex import cli
from parallex.comparison import BothWays, Idea, Ideas
from parallex.corpus import clean
from parallex.evals import table_of_big_gaps, try_big_gaps

NEAR_LOVE = {"خون": 0.1, "عشق": 0.1}
NOT_NEAR_LOVE = {"خون": 0.1}
HEART = Idea([["heart"]], [["دل"]])


def both_ways(folder: Path, strict: dict, simple: dict, word: str = "دل") -> BothWays:
    """«heart» is near «blood» and «love». We choose what each filter sees near its Persian word."""
    english = {"heart": ({"blood": 0.1, "love": 0.1}, 1)}
    for name, near in {"strict": strict, "simple": simple}.items():
        make_ideas(folder / name, HEART_ANCHORS, {"en": english, "fa": {word: (near, 1)}})
    links = folder / "strict"
    shutil.rmtree(links / "simple")
    shutil.move(folder / "simple" / "fa", links / "simple" / "fa")
    return BothWays(Ideas(links, seed=1))


@pytest.mark.parametrize(
    ("strict", "simple", "big"),
    [
        (NOT_NEAR_LOVE, NOT_NEAR_LOVE, True),
        (NOT_NEAR_LOVE, NEAR_LOVE, False),  # The strict filter made this gap.
        (NEAR_LOVE, NOT_NEAR_LOVE, False),
        (NEAR_LOVE, NEAR_LOVE, False),
    ],
)
def test_a_gap_is_big_only_when_both_filters_show_it(tmp_path: Path, strict, simple, big: bool):
    ideas = both_ways(tmp_path, strict, simple)

    assert ideas.big_gaps(HEART, "en", size=2.0, draws=20).tolist() == [False, big, False]


def test_we_show_the_smaller_gap(tmp_path: Path):
    ideas = both_ways(tmp_path, NOT_NEAR_LOVE, {"خون": 0.1, "عشق": 0.03})
    strict, simple = (way.gaps(HEART, "en")[1] for way in ideas.ways.values())

    assert 0 < simple < strict
    assert ideas.gaps(HEART, "en")[1] == simple


def test_the_words_of_the_idea_stay_hidden(tmp_path: Path):
    ideas = both_ways(tmp_path, NOT_NEAR_LOVE, NOT_NEAR_LOVE)

    assert np.isnan(ideas.gaps(Idea([["heart"], ["love"]], [["دل"]]), "en")[1])


def forget_websites(ideas: Ideas) -> None:
    """Now this filter has too little text with the word."""
    ideas.languages["fa"].words.pop("دل")


@pytest.mark.parametrize("way", ["strict", "simple"])
def test_unclear_with_one_filter_means_that_we_cannot_tell(tmp_path: Path, way: str):
    ideas = both_ways(tmp_path, NOT_NEAR_LOVE, NOT_NEAR_LOVE)
    assert ideas.unclear(HEART, "en", 0.4) == []

    forget_websites(ideas.ways[way])

    assert ideas.unclear(HEART, "en", 0.4) == ["دل"]
    # Such a pair has no answer, so it doesn't count as an everyday pair without gaps.
    assert try_big_gaps(ideas, [("heart", "دل")], {}, 2.0, 20)["everyday pairs"] == 0


def test_the_sheet_shows_what_the_second_filter_changes(tmp_path: Path):
    ideas = both_ways(tmp_path, NOT_NEAR_LOVE, NEAR_LOVE)

    # Of the same size, a word with one strong link has more of it. So it is one gap each way.
    result = try_big_gaps(ideas, [("heart", "دل")], {}, size=2.0, draws=20)

    assert result["an everyday pair"] == {"en": 0, "fa": 0}
    assert result["an everyday pair, with one filter"] == {"strict": 2, "simple": 0}
    assert "would have 2.0 (strict) or 0.0 (simple) big gaps" in "\n".join(
        table_of_big_gaps(result)
    )


def test_each_filter_must_pass_when_a_word_meets_itself(tmp_path: Path, monkeypatch):
    ideas = both_ways(tmp_path, NOT_NEAR_LOVE, NOT_NEAR_LOVE)
    monkeypatch.setattr(ideas.strict, "big_gaps_with_itself", lambda *_: 1)
    monkeypatch.setattr(ideas.simple, "big_gaps_with_itself", lambda *_: 3)

    assert ideas.big_gaps_with_itself("fa", "دل", 2.0, 20) == 3
    assert ideas.big_gaps_with_itself("en", "heart", 2.0, 20) == 1  # English has one filter.


def test_other_anchors_are_refused(tmp_path: Path):
    ideas = both_ways(tmp_path, NEAR_LOVE, NEAR_LOVE)
    file = tmp_path / "strict" / "simple" / "fa" / "anchor_uses.parquet"
    pq.write_table(pq.read_table(file).slice(0, 2), file)

    assert ideas
    with pytest.raises(ValueError, match="different anchor lists"):
        BothWays(Ideas(tmp_path / "strict", seed=1))


# One page for each reason to leave a text out. The strict filter is made up here.
PAGES = {
    "fa": {
        "kept by both": "دل من خون است",
        "only looks translated": "دل من عشق است",
        "has a sign": "دل من عشق است مترجم: رضا کریمی",
        "about health": "درمان عفونت دل " * 9,
    },
    "en": {"kept": "my heart needs blood", "has a sign": "my heart. Translated by Ann Smith"},
}


@pytest.fixture
def engine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    (tmp_path / "texts").mkdir()
    for language, pages in PAGES.items():
        rows = [
            {
                "text_id": name,
                "site": f"{n}.com",
                "text": text,
                "clean_text": clean(text, language),
                "corpus_version": "test@1",
                "license": "ODC-By 1.0",
            }
            for n, (name, text) in enumerate(pages.items())
        ]
        pq.write_table(pa.Table.from_pylist(rows), tmp_path / "texts" / f"{language}.parquet")

    def strict(texts, origins, *_):
        table = pq.read_table(origins)
        marks = ["native", "unchecked", "translated", "native"]
        place = table.schema.get_field_index("origin")
        pq.write_table(table.set_column(place, "origin", pa.array(marks)), origins)
        return {"native": 2}

    monkeypatch.setattr(cli, "mark_native", strict)
    return lambda *words: cli.main(["--data", str(tmp_path), *words])


def words_in(folder: Path) -> int:
    return json.loads((folder / "report.json").read_text("utf-8"))["words in the texts"]


def test_persian_is_marked_and_counted_twice(engine, tmp_path: Path):
    engine("origin")
    engine("learning")

    def kept(file: str) -> list[str]:
        rows = pq.read_table(tmp_path / "origins" / file).to_pylist()
        return [row["text_id"] for row in rows if row["origin"] == "native"]

    assert kept("fa.parquet") == ["kept by both"]
    assert kept("simple/fa.parquet") == ["kept by both", "only looks translated"]
    assert words_in(tmp_path / "links" / "fa") == 4
    assert words_in(tmp_path / "links" / "simple" / "fa") == 8
    assert words_in(tmp_path / "links" / "en") == 4
    assert not (tmp_path / "links" / "simple" / "en").exists()


def test_without_the_second_marks_nothing_is_counted(engine, tmp_path: Path):
    engine("origin")
    (tmp_path / "origins" / "simple" / "fa.parquet").unlink()

    with pytest.raises(SystemExit, match="Run this first: parallex origin"):
        engine("learning")
    assert not (tmp_path / "links").exists()
