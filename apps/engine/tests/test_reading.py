"""From a page with sentences to a tested reason: is the order guarded? (RFC-005)"""

import json
from pathlib import Path

import numpy as np
import pytest
from test_evidence import corpus as corpus  # A fixture: pytest finds it by its name here.

from parallex import cli
from parallex.evidence import Limits, Reading

LIMITS = Limits(test=10, right=8, bad=3)
SETTINGS = """
seed = 1
[big_gaps]
size = 2.0
draws = 20
[proof]
read = 10
test = 10
right = 8
bad = 3
judges = 3
other_language = 5
longest = 60
"""


@pytest.fixture
def reading(tmp_path: Path) -> Reading:
    gaps = [{"enough sentences": True}, {"enough sentences": False}]
    return Reading.start(tmp_path / "reading", {"idea": "bread"}, gaps)


def test_the_reason_is_saved_and_can_never_change(reading: Reading):
    reading.write_reason(1, " wet bread ")

    again = Reading(reading.folder)
    assert again.gap(1)["reason"] == "wet bread"
    with pytest.raises(SystemExit, match="can't change"):
        again.write_reason(1, "a better reason")


def test_an_empty_reason_is_no_reason(reading: Reading):
    with pytest.raises(SystemExit, match="in one line first"):
        reading.write_reason(1, "  ")


def test_no_counting_without_a_reason(reading: Reading):
    with pytest.raises(SystemExit, match="no reason yet"):
        reading.count(1, right=9, bad=0, read=10, limits=LIMITS)


@pytest.mark.parametrize(("number", "says"), [(0, "no gap 0"), (3, "1 to 2"), (2, "claim nothing")])
def test_a_gap_that_we_cannot_read(reading: Reading, number: int, says: str):
    with pytest.raises(SystemExit, match=says):
        reading.write_reason(number, "wet bread")


@pytest.mark.parametrize(
    ("right", "bad", "answer"),
    [
        (10, 0, "clear reason"),
        (8, 2, "clear reason"),
        (7, 0, "no clear reason"),
        (8, 3, "too many bad sentences"),
        (0, 20, "too many bad sentences"),
    ],
)
def test_the_limits(reading: Reading, right: int, bad: int, answer: str):
    reading.write_reason(1, "wet bread")

    assert reading.count(1, right, bad, read=10, limits=LIMITS) == answer


@pytest.mark.parametrize(("right", "bad"), [(11, 0), (-1, 0), (8, 13), (8, -1)])
def test_counts_that_are_impossible(reading: Reading, right: int, bad: int):
    reading.write_reason(1, "wet bread")

    with pytest.raises(SystemExit):
        reading.count(1, right, bad, read=10, limits=LIMITS)
    assert reading.gap(1)["counts"] == []


def test_counting_again_keeps_the_first_count(reading: Reading):
    reading.write_reason(1, "wet bread")
    reading.count(1, right=1, bad=0, read=10, limits=LIMITS)
    reading.count(1, right=9, bad=0, read=10, limits=LIMITS)

    counts = Reading(reading.folder).gap(1)["counts"]
    assert [one["right"] for one in counts] == [1, 9]


class MadeUpIdeas:
    """Bread has a big gap with water (many websites) and with fire (few) in English."""

    anchors = [("fire", "آتش"), ("water", "آب"), ("sky", "آسمان")]

    def __init__(self, *_):
        pass

    def unclear(self, *_) -> list[str]:
        return []

    def gaps(self, _, has: str) -> np.ndarray:
        return np.array([2.5, 4.0, 0.0]) if has == "en" else np.zeros(3)

    def big_gaps(self, idea, has: str, size: float, draws: int) -> np.ndarray:
        return self.gaps(idea, has) >= size


@pytest.fixture
def engine(corpus, tmp_path: Path, monkeypatch):
    """An Engine with a tiny corpus. It has two ideas: bread, and one that must stay closed."""
    texts = {
        "en": [(f"{n}.com", f"Bread and water {'very ' * n}cold.") for n in range(30)]
        + [("fire.com", "Bread on fire.")],
        "fa": [("a.ir", "نان و آب.")],
    }
    for language, rows in texts.items():
        files = corpus(*rows, language=language)
        for name in ("texts", "origins"):
            (tmp_path / name).mkdir(exist_ok=True)
            files[name].rename(tmp_path / name / f"{language}.parquet")
        (tmp_path / "links" / language).mkdir(parents=True)
        (tmp_path / "links" / language / "report.json").write_text('{"corpus version": "test@1"}')
    lists = tmp_path / "word-lists"
    lists.mkdir()
    (lists / "ideas.csv").write_text(
        "idea,language,word,use\nbread,en,bread,used\nbread,fa,نان,used\n"
        "fear,en,fear,finding\nfear,fa,ترس,finding\n"
    )
    (lists / "forms.csv").write_text("en,form\n")
    (lists / "arabic-or-persian.csv").write_text("language,word\n")
    (tmp_path / "settings.toml").write_text(SETTINGS)
    monkeypatch.setattr(cli, "Ideas", MadeUpIdeas)
    places = ["--settings", tmp_path / "settings.toml", "--data", tmp_path, "--word-lists", lists]
    return lambda *words: cli.main([*map(str, places), *words])


def test_the_whole_path(engine, tmp_path: Path):
    engine("proof", "bread")
    (folder,) = (tmp_path / "proof").iterdir()
    first = (folder / "read-this.html").read_text("utf-8")
    shown = {n for n in range(30) if f">{n}.com<" in first}

    # The biggest gap comes first. The one with fire stands on one website only.
    assert first.index("near <bdi>water") < first.index("near <bdi>fire")
    assert "Not enough sentences" in first and "fire.com" not in first
    assert len(shown) == 10
    assert not (folder / "test-1.html").exists()

    engine("reason", "bread", "1", "cold & wet")
    second = (folder / "test-1.html").read_text("utf-8")
    new = {n for n in range(30) if f">{n}.com<" in second}

    assert "cold &amp; wet" in second
    assert len(new) == 10
    assert not new & shown

    engine("count", "bread", "1", "--right", "8", "--bad", "0")
    gap = json.loads((folder / "reading.json").read_text("utf-8"))["gaps"][0]
    assert gap["counts"] == [{"right": 8, "bad": 0, "answer": "clear reason"}]


def test_a_second_page_for_the_same_words_is_refused(engine):
    engine("proof", "bread")

    with pytest.raises(SystemExit, match="has a page already"):
        engine("proof", "bread")


def test_a_hard_idea_stays_closed(engine, tmp_path: Path):
    with pytest.raises(SystemExit, match="stay closed"):
        engine("proof", "fear")
    assert not (tmp_path / "proof").exists()


def test_a_reason_needs_a_page(engine):
    with pytest.raises(SystemExit, match="No page yet"):
        engine("reason", "bread", "1", "wet bread")
