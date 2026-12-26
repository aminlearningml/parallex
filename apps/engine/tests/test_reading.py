"""From a page with sentences to a tested reason: is the order guarded? (RFC-005)"""

import json
import shutil
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import pytest
from test_evidence import corpus as corpus  # A fixture: pytest finds it by its name here.

from parallex import cli
from parallex.corpus import mark_phrases, read_cards
from parallex.evidence import Limits, Reading

LIMITS = Limits(test=10, right=8, bad=3)
SETTINGS = """
seed = 1
[big_gaps]
size = 2.0
draws = 20
[came_back]
size = 1.0
[proof]
read = 10
test = 10
right = 8
bad = 3
judges = 3
meaning = 20
belongs = 15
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


def with_clear_reason(folder: Path, *has: str) -> Reading:
    """A reading where every gap has a clear reason."""
    gaps = [{"has": one, "bridge": ["water", "آب"], "enough sentences": True} for one in has]
    words = {"en": ["bread"], "fa": ["نان"]}
    reading = Reading.start(folder / "clear", {"idea": "bread", "words": words}, gaps)
    for number in range(1, len(has) + 1):
        reading.write_reason(number, "wet bread")
        reading.count(number, right=9, bad=0, read=10, limits=LIMITS)
    return reading


def test_other_words_need_a_clear_reason(reading: Reading):
    reading.write_reason(1, "wet bread")
    reading.count(1, right=7, bad=0, read=10, limits=LIMITS)

    with pytest.raises(SystemExit, match="no clear reason"):
        reading.write_other_words(1, ["لواش"])


def test_a_word_is_checked_once_also_when_two_gaps_need_it(tmp_path: Path):
    reading = with_clear_reason(tmp_path, "en", "en")

    assert reading.write_other_words(1, ["لواش", "لواش"]) == ["لواش"]
    assert reading.write_other_words(2, ["لواش", "نون"]) == ["نون"]


def test_other_words_cannot_change_and_are_new(tmp_path: Path):
    reading = with_clear_reason(tmp_path, "en")

    with pytest.raises(SystemExit, match="Already a word"):
        reading.write_other_words(1, ["نان"])
    reading.write_other_words(1, [])
    with pytest.raises(SystemExit, match="already has an answer: none"):
        reading.write_other_words(1, ["لواش"])
    with pytest.raises(SystemExit, match="count can't change"):
        reading.count(1, right=2, bad=0, read=10, limits=LIMITS)


@pytest.mark.parametrize(("right", "belongs"), [(15, True), (14, False)])
def test_a_new_word_must_mean_the_idea(tmp_path: Path, right: int, belongs: bool):
    reading = with_clear_reason(tmp_path, "en")
    reading.write_other_words(1, ["لواش"])

    assert reading.judge_word("لواش", right, of=20, needed=15) is belongs
    assert reading.new_words("fa") == (["لواش"] if belongs else [])
    assert reading.new_words("en") == []


def test_we_only_count_again_when_every_word_is_checked(tmp_path: Path):
    reading = with_clear_reason(tmp_path, "en", "en")
    assert reading.ready_to_count() == []
    reading.write_other_words(1, ["لواش"])
    assert reading.ready_to_count() == []
    reading.judge_word("لواش", 18, of=20, needed=15)

    # Gap 2 has no answer about other words yet, so its new number must stay hidden.
    assert reading.ready_to_count() == [reading.gap(1)]


def test_after_counting_again_a_word_cannot_be_dropped(tmp_path: Path):
    reading = with_clear_reason(tmp_path, "en")
    reading.write_other_words(1, ["لواش"])
    reading.judge_word("لواش", 18, of=20, needed=15)
    reading.gap(1)["counted again"] = {"size": 0.5, "big": False}

    with pytest.raises(SystemExit, match="can't change"):
        reading.judge_word("لواش", 0, of=20, needed=15)


@pytest.mark.parametrize(
    ("big", "kind", "says"),
    [
        (True, "use", "a difference, in these texts"),
        (True, "expression", "a name or fixed expression, so not a difference"),
        (False, "use", "we had missed a word, so not a difference"),
        (None, "use", "we can't tell anymore, so we claim nothing"),
    ],
)
def test_what_we_may_say(tmp_path: Path, big: bool | None, kind: str, says: str):
    reading = with_clear_reason(tmp_path, "en")
    with pytest.raises(SystemExit, match="with another word"):
        reading.choose_kind(1, kind)
    reading.write_other_words(1, [])
    with pytest.raises(SystemExit, match="check the new words"):
        reading.choose_kind(1, kind)
    reading.gap(1)["counted again"] = {"size": 2.5, "big": big}

    assert reading.choose_kind(1, kind) == says


class MadeUpIdeas:
    """Bread has a big gap with water (many websites) and with fire (few) in English."""

    anchors = [("fire", "آتش"), ("water", "آب"), ("sky", "آسمان")]

    def __init__(self, *_):
        pass

    def unclear(self, *_) -> list[str]:
        return []

    def gaps(self, idea, has: str) -> np.ndarray:
        water = 0.5 if ["لواش"] in idea.fa else 4.0  # The word we forgot
        return np.array([2.5, water, 0.0]) if has == "en" else np.zeros(3)

    def big_gaps(self, idea, has: str, size: float, draws: int) -> np.ndarray:
        return self.gaps(idea, has) >= size

    def never_counted(self, idea) -> list[str]:
        return []


@pytest.fixture
def engine(corpus, tmp_path: Path, monkeypatch):
    """An Engine with a tiny corpus. It has two ideas: bread, and a hard one."""
    texts = {
        "en": [(f"{n}.com", f"Bread and water {'very ' * n}cold.") for n in range(30)]
        + [("fire.com", "Bread on fire.")],
        "fa": [("a.ir", "نان و آب.")]
        + [(f"{n}.ir", f"لواش {'خیلی ' * n}خوب است.") for n in range(25)]
        + [("b.ir", "سنگک خوب است.")],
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
    (lists / "anchors.csv").write_text("en,fa\nfire,آتش\nwater,آب\nsky,آسمان\n")
    (lists / "forms.csv").write_text("en,form\n")
    (lists / "idea-forms.csv").write_text("language,word,form\n")
    (lists / "arabic-or-persian.csv").write_text("language,word\n")
    (lists / "phrases.csv").write_text(
        "language,phrase,first,second,between,not_after,about,one_word,job\n"
        "fa,نان تازه,نان,تازه,,,,no,count\nfa,نان خشک,نان,خشک,,,,no,not yet\n"
    )
    (lists / "phrase-forms.csv").write_text("language,word,form\n")
    for language in texts:
        cards = [card for card in read_cards(lists, language) if card.job == "count"]
        file = tmp_path / "texts" / f"{language}.parquet"
        mark_phrases(file, language, cards, tmp_path / "phrases")
    (tmp_path / "settings.toml").write_text(SETTINGS)
    for folder in ("origins", "links"):
        shutil.copytree(tmp_path / folder, tmp_path / folder / "simple")
    monkeypatch.setattr(cli, "Ideas", MadeUpIdeas)
    monkeypatch.setattr(cli, "BothWays", lambda ideas: ideas)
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


def clear_reason(engine) -> None:
    engine("proof", "bread")
    engine("reason", "bread", "1", "wet bread")
    engine("count", "bread", "1", "--right", "9", "--bad", "0")


def test_a_forgotten_word_takes_the_gap_away(engine, tmp_path: Path, capsys):
    clear_reason(engine)
    engine("words", "bread", "1", "لَواش", "سنگک")
    (page,) = tmp_path.glob("proof/*/word-لواش.html")
    text = page.read_text("utf-8")
    assert text.count('class="site"') == 20
    assert "<mark>لواش</mark>" in text and '<mark class="bridge">' not in text
    said = capsys.readouterr().out
    assert "سنگک is on too few websites" in said
    assert "the gap was" not in said  # لواش is not checked yet.

    engine("meaning", "bread", "لواش", "--right", "18")
    said = capsys.readouterr().out
    assert "1. water: the gap was 4.0 and is 0.5: we had missed a word" in said
    assert "bread,fa,لواش,used" in said


def test_without_other_words_a_person_chooses_the_kind(engine, capsys):
    clear_reason(engine)
    engine("words", "bread", "1")
    assert "is 4.0: not decided yet" in capsys.readouterr().out
    engine("kind", "bread", "1", "use")
    assert "is 4.0: a difference, in these texts" in capsys.readouterr().out


def put_wikipedia(tmp_path: Path) -> None:
    """A second source that looks like the first one."""
    for name in ("texts", "origins", "phrases", "links"):
        shutil.copytree(tmp_path / name, tmp_path / "wikipedia" / name)


def test_we_see_wikipedia_last_and_then_the_kind_stays(engine, tmp_path: Path, capsys):
    put_wikipedia(tmp_path)
    clear_reason(engine)
    engine("words", "bread", "1")
    assert "Wikipedia" not in capsys.readouterr().out

    engine("kind", "bread", "1", "expression")
    said = capsys.readouterr().out
    assert "Wikipedia: seen in both sources (the gap is 4.0 there)" in said
    assert "everyday words have gaps like this too" in said
    (file,) = tmp_path.glob("proof/*/reading.json")
    found = json.loads(file.read_text("utf-8"))["gaps"][0]["second source"]
    assert found["texts"] == {"en": "test@1", "fa": "test@1"}
    with pytest.raises(SystemExit, match="the kind stays: expression"):
        engine("kind", "bread", "1", "use")


def test_without_wikipedia_the_kind_is_saved_and_we_can_look_later(engine, tmp_path, capsys):
    clear_reason(engine)
    engine("words", "bread", "1")
    engine("kind", "bread", "1", "use")
    assert "Run this first: parallex wikipedia" in capsys.readouterr().out

    put_wikipedia(tmp_path)
    engine("kind", "bread", "1", "use")
    assert "seen in both sources" in capsys.readouterr().out


def test_a_new_word_is_counted_in_wikipedia_too(engine, tmp_path, monkeypatch, capsys):
    put_wikipedia(tmp_path)
    monkeypatch.setattr(
        MadeUpIdeas, "gaps", lambda *_: np.array([0.0, 4.0, 0.0])
    )  # The gap stays, also with the new word.
    clear_reason(engine)
    engine("words", "bread", "1", "لواش")
    engine("meaning", "bread", "لواش", "--right", "18")
    monkeypatch.setattr(MadeUpIdeas, "never_counted", lambda self, idea: ["لواش"])
    engine("kind", "bread", "1", "use")

    assert "Counting Wikipedia again" in capsys.readouterr().out
    (uses,) = tmp_path.glob("proof/*/wikipedia/fa/uses.parquet")
    words = {row["word"] for row in pq.read_table(uses).to_pylist()}
    assert words == {"نان", "لواش"}


def test_a_forgotten_word_can_be_a_phrase_with_a_card(engine, capsys):
    clear_reason(engine)
    engine("words", "bread", "1", "نان تازه")
    assert "نان تازه is on too few websites" in capsys.readouterr().out


@pytest.mark.parametrize("phrase", ["نان سفید", "نان خشک"])
def test_a_phrase_without_a_tested_card_is_refused(engine, phrase: str):
    clear_reason(engine)
    with pytest.raises(SystemExit, match="phrases with a card"):
        engine("words", "bread", "1", phrase)


def test_a_second_page_for_the_same_words_is_refused(engine):
    engine("proof", "bread")

    with pytest.raises(SystemExit, match="has a page already"):
        engine("proof", "bread")


def test_a_page_from_before_the_second_filter_does_not_stop_a_new_one(engine, tmp_path: Path):
    engine("proof", "bread")
    (file,) = tmp_path.glob("proof/*/reading.json")
    old = json.loads(file.read_text("utf-8"))
    del old["big gaps"]["counted"]
    file.write_text(json.dumps(old), "utf-8")
    file.parent.rename(file.parent.with_name("2000-01-01-000000-bread"))

    engine("proof", "bread")

    assert len(list(tmp_path.glob("proof/*/reading.json"))) == 2


def pass_the_practice(tmp_path: Path) -> None:
    options = cli.argparse.Namespace(
        settings=tmp_path / "settings.toml", data=tmp_path, word_lists=tmp_path / "word-lists"
    )
    record, folder = cli.start_record(options, "practice")
    found = {"an everyday pair": {"en": 0.8, "fa": 0.9}}
    folder.mkdir(parents=True)
    cli.write_record(
        folder, record | {"result": {"tests": {"a test": True}}, "big gaps found": found}
    )


def test_a_hard_idea_stays_closed_without_a_practice_run(engine, tmp_path: Path):
    with pytest.raises(SystemExit, match="not passed a practice run"):
        engine("proof", "fear")
    assert not (tmp_path / "proof").exists()


def test_a_hard_idea_shows_what_is_ordinary(engine, tmp_path: Path, capsys):
    ideas = tmp_path / "word-lists" / "ideas.csv"
    ideas.write_text(ideas.read_text().replace("used", "finding"))
    pass_the_practice(tmp_path)

    clear_reason(engine)
    (page,) = tmp_path.glob("proof/*/read-this.html")
    text = page.read_text("utf-8")
    assert "Big gaps here: 2. An everyday word pair has about 1.7." in text
    assert "not a difference" in text

    engine("words", "bread", "1", "لواش")
    engine("meaning", "bread", "لواش", "--right", "18")
    assert "bread,fa,لواش,finding" in capsys.readouterr().out


def test_too_little_text_does_not_mean_no_gap(engine, monkeypatch, capsys):
    monkeypatch.setattr(MadeUpIdeas, "unclear", lambda *_: ["لواش"])

    with pytest.raises(SystemExit, match="does not mean: no big gap"):
        engine("proof", "bread")
    assert "Not enough text: لواش" in capsys.readouterr().out


def test_exam_words_stay_closed(engine, tmp_path: Path):
    ideas = tmp_path / "word-lists" / "ideas.csv"
    ideas.write_text(ideas.read_text().replace("finding", "exam"))
    pass_the_practice(tmp_path)

    with pytest.raises(SystemExit, match="is not open"):
        engine("proof", "fear")
    assert not (tmp_path / "proof").exists()


def test_a_reason_needs_a_page(engine):
    with pytest.raises(SystemExit, match="No page yet"):
        engine("reason", "bread", "1", "wet bread")
