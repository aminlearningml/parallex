"""Can the Engine show how it came to an answer? All numbers here are made up."""

import json
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from contracts import FOLDER, read_checked
from test_real_run import engine  # noqa: F401  The same made-up Engine.

from parallex import cli
from parallex.comparison.followed import FOLLOWED, Clues, follow_one, read_scores
from parallex.comparison.profiles import Language, Links, make_profile


def links(*near: tuple[int, int, float], sites: int = 4) -> Links:
    """Each `near` is one website, one bridge word, and the share of the uses."""
    site, anchor, share = (np.array(column) for column in zip(*near, strict=True))
    return Links(sites, site, anchor, share, np.arange(sites), np.full(sites, 10))


def language(anchors: list[str], **words: Links) -> Language:
    return Language(words, anchors, np.array([0.1, 0.1, 0.0]))


EN = language(["cat", "horse", "never"], dog=links((0, 0, 1.0), (1, 0, 1.0), (2, 1, 0.1)))
FA = language(
    ["gorbe", "asb", "hargez"],
    sag=links((0, 0, 1.0), (1, 0, 0.6)),
    asb=links((0, 1, 1.0), (1, 1, 1.0)),
)


def row(word: str, rank: int, score: float) -> dict:
    return {"fa_word": word, "rank": rank, "score": score} | {
        "self_match_en": 0.9,
        "self_match_fa": 0.8,
    }


def test_it_shows_what_the_run_found():
    rows = [row("asb", 1, 0.9), row("gorbe", 2, 0.8), row("sag", 3, 0.7)]
    clues = Clues(near=("cat", "never", "unknown"), bridge=("cat", "horse"))

    found = follow_one(EN, FA, rows, "dog", "sag", clues, top=1)

    # The first word, and the correct one that came later. Nothing between them.
    assert found["compared"] == [
        {"word": "asb", "place": 1, "score": 0.9},
        {"word": "sag", "place": 3, "score": 0.7},
    ]
    assert found["place"] == 3
    assert found["en"] == {"uses": 40, "sites": 4, "self_match": 0.9}
    # On 2 of 4 websites, cat is near every use. A word that is in no text is not near anything.
    assert [one["bridge"] for one in found["near"]] == ["cat", "never"]
    assert found["near"][0]["share"] == 0.5
    assert found["near"][0]["by_chance"] == 0.1
    assert found["near"][1]["times"] == 1.0
    # The strength is the one that the scores are made of.
    strength = make_profile(EN.words["dog"], EN.by_chance)[0]
    assert found["near"][0]["times"] == pytest.approx(np.exp(strength))
    assert found["bridge"][0]["strength"] == strength
    assert found["bridge"][0]["others"]["sag"] > found["bridge"][0]["others"]["asb"] == 0


def test_a_correct_word_in_the_top_is_shown_once():
    rows = [row("sag", 1, 0.9), row("asb", 2, 0.8)]
    found = follow_one(EN, FA, rows, "dog", "sag", Clues((), ()), top=2)

    assert [one["word"] for one in found["compared"]] == ["sag", "asb"]


def test_only_practice_words_are_followed():
    lists = Path(__file__).parents[1] / "word-lists"
    practice, anchors = (
        {line.split(",")[0] for line in (lists / f"{name}.csv").read_text("utf-8").splitlines()}
        for name in ("practice", "anchors")
    )

    assert set(FOLLOWED) <= practice
    for clues in FOLLOWED.values():
        assert {*clues.near, *clues.bridge} <= anchors


def test_the_example_follows_the_format():
    read_checked(FOLDER / "examples" / "followed.json", "followed")
    read_checked(FOLDER / "examples" / "word-notes.json", "word-notes")


def test_a_problem_here_never_costs_the_result(
    tmp_path: Path,
    engine,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
    capsys,
):
    def broken(*_):
        raise ValueError("no such word")

    monkeypatch.setattr(cli, "follow", broken)
    engine("run")

    (run,) = tmp_path.glob("runs/*-practice")
    assert json.loads((run / "run.json").read_text("utf-8"))["result"] is not None
    assert not (run / "followed.json").exists()
    assert "no such word" in capsys.readouterr().out


def test_the_scores_come_in_order(tmp_path: Path):
    file = tmp_path / "scores.parquet"

    rows = [row("b", 2, 0.5), row("a", 1, 0.9), row("c", 2, 0.6)]
    others = [one | {"en_word": "other"} for one in rows]
    pq.write_table(pa.Table.from_pylist([one | {"en_word": "dog"} for one in rows] + others), file)

    assert [one["fa_word"] for one in read_scores(file, "dog")] == ["a", "c", "b"]
