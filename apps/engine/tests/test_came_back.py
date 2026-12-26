"""Does a big gap come back in Wikipedia? The three labels, and the check on practice words."""

import shutil
from pathlib import Path

import numpy as np
import pytest
from test_exam import engine  # noqa: F401
from test_ideas import HEART_ANCHORS, make_ideas

from parallex.comparison import BothWays, Idea, came_back
from parallex.evals import table_of_second_source, try_second_source

HEART = Idea([["heart"]], [["دل"]])
LOVE, TABLE = ("love", "عشق"), ("table", "میز")
RULE = {"size": 1.0, "draws": 20, "self_match": 0.4}


def world(folder: Path, persian: dict[str, float], word: str = "دل"):
    """«heart» is near «blood» and «love». We choose what the Persian word is near."""
    english = {
        "heart": ({"blood": 0.1, "love": 0.1}, 1),
        "tea": ({"blood": 0.1, "table": 0.1}, 1),
    }
    words = {"en": english, "fa": {word: (persian, 1), "چای": ({"خون": 0.1, "میز": 0.1}, 1)}}
    return make_ideas(folder, HEART_ANCHORS, words)


def test_a_gap_that_is_there_again_came_back(tmp_path: Path):
    found = came_back(world(tmp_path, {"خون": 0.1}), HEART, "en", LOVE, **RULE)

    assert found["label"] == "seen in both sources"
    assert found["size"] > 1


def test_a_gap_that_is_gone_is_only_in_web_texts(tmp_path: Path):
    same = world(tmp_path, {"خون": 0.1, "عشق": 0.1})

    assert came_back(same, HEART, "en", LOVE, **RULE)["label"] == "seen only in web texts"


def test_the_other_direction_does_not_count(tmp_path: Path):
    """On the web English had more of «table», and here Persian has."""
    turned = world(tmp_path, {"خون": 0.1, "میز": 0.1})
    found = came_back(turned, HEART, "en", TABLE, **RULE)

    assert found["label"] == "seen only in web texts"
    assert found["size"] < -1


def test_a_word_that_we_see_too_little_of_is_not_tested(tmp_path: Path):
    rare = world(tmp_path, {"خون": 0.5, "میز": 0.5}, word="rare")
    found = came_back(rare, Idea([["heart"]], [["rare"]]), "en", LOVE, **RULE)

    assert found == {"label": "couldn't test", "size": None}


@pytest.mark.parametrize(
    ("size", "sure", "label"),
    [
        (1.0, True, "seen in both sources"),  # Exactly on the limit is enough.
        (0.99, True, "seen only in web texts"),
        (3.0, False, "seen only in web texts"),  # Big, but it can be luck.
    ],
)
def test_the_limit(tmp_path: Path, monkeypatch, size: float, sure: bool, label: str):
    ideas = world(tmp_path, {"خون": 0.1})
    monkeypatch.setattr(ideas, "gaps", lambda *_: np.array([0, size, 0]))
    monkeypatch.setattr(ideas, "not_luck", lambda *_: np.array([True, sure, True]))

    assert came_back(ideas, HEART, "en", LOVE, **RULE)["label"] == label


def test_the_check_counts_labels_and_what_chance_does(tmp_path: Path):
    web = BothWays(world(tmp_path / "web", {"خون": 0.1}))
    again = world(tmp_path / "again", {"خون": 0.1})
    gone = world(tmp_path / "gone", {"خون": 0.1, "عشق": 0.1})
    pairs = [("heart", "دل"), ("tea", "چای")]
    rule = {"came_back_size": 1.0, "size": 2.0, "draws": 20}

    result = try_second_source(web, again, pairs, **rule)
    # English has more of «love», and so Persian has more of «blood».
    assert result["labels"] == {"seen in both sources": 2}
    assert result["by chance"] == 0  # «tea» and چای have no gap.
    assert "| seen in both sources | 2 |" in table_of_second_source(result)
    assert try_second_source(web, gone, pairs, **rule)["labels"] == {"seen only in web texts": 2}


def test_a_practice_run_looks_in_wikipedia_when_it_is_counted(tmp_path: Path, engine):  # noqa: F811
    def sheet() -> str:
        engine("run")
        (run,) = tmp_path.glob("runs/*")
        text = (run / "answer-sheet.md").read_text("utf-8")
        shutil.rmtree(run)
        return text

    assert "Back in Wikipedia?" not in sheet()
    (tmp_path / "wikipedia").mkdir()
    (tmp_path / "wikipedia" / "links").symlink_to(tmp_path / "links")
    assert "Back in Wikipedia?" in sheet()
