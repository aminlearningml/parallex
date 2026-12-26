"""Is the exam for ideas with several words fair? (RFC-003)

All words here are made up. The words of the real exam are never used in a test.
"""

import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import pytest
from test_ideas import SITES, make_ideas

from parallex import cli
from parallex.comparison import BothWays, Idea, Ideas, write_gaps
from parallex.comparison.profiles import Links
from parallex.evals import mark_exam
from parallex.evals.exam import judge

NEAR = 0.3
ANCHORS = {language: [f"{language}-a{n}" for n in range(22)] for language in ("en", "fa")}


def make_world(folder: Path) -> tuple[Ideas, dict[str, Idea], dict[str, list[str]]]:
    """11 ideas, as in the exam. Each one has two jobs, and each job has its own anchor.

    In the first 6, one English word does both jobs. In the others, one Persian word does.
    """
    asked = {}
    words = {"en": {}, "fa": {}}
    for n in range(11):
        one, two = ("en", "fa") if n < 6 else ("fa", "en")
        jobs = (2 * n, 2 * n + 1)
        words[one][f"{one}{n}"] = ({f"{one}-a{job}": NEAR for job in jobs}, 1)
        for name, job in zip("xy", jobs, strict=True):
            words[two][f"{two}{n}{name}"] = ({f"{two}-a{job}": NEAR}, 1)
        both = {one: [[f"{one}{n}"]], two: [[f"{two}{n}x"], [f"{two}{n}y"]]}
        asked[f"idea {n}"] = Idea(both["en"], both["fa"])
    # The words we swap in: each is linked to one anchor, a little less than the right word.
    for language in ("en", "fa"):
        for n in range(22):
            words[language][f"{language}-other{n}"] = ({f"{language}-a{n}": 0.1}, 1)
    others = {language: [f"{language}-other{n}" for n in range(22)] for language in ("en", "fa")}
    return make_ideas(folder, ANCHORS, words), asked, others


def test_the_right_words_earn_their_place(tmp_path: Path):
    result = mark_exam(*make_world(tmp_path))

    assert result["result"] == "passed"
    assert result["words that count"] == 20  # The spare doesn't count.
    assert result["words that earn their place"] == 20
    assert {answer["place"] for answer in result["answers"]} == {1}
    first = result["answers"][0]
    assert (first["one word"], first["kept"], first["word"]) == ("en0", "fa0y", "fa0x")


def test_a_wrong_word_does_not_earn_its_place(tmp_path: Path):
    ideas, asked, others = make_world(tmp_path)
    asked["idea 0"] = Idea([["en0"]], [["fa1x"], ["fa0y"]])  # fa1x does a job of another idea.

    wrong, kept, *_ = mark_exam(ideas, asked, others)["answers"]

    assert wrong["word"] == "fa1x"
    assert not wrong["right"]
    assert wrong["came first"][0] == "fa-other0"
    assert kept["word"] == "fa0y"
    assert kept["right"]


def test_a_word_that_is_linked_to_everything_does_not_win(tmp_path: Path):
    """Why the first exam failed. With this word nothing is missing, but far too much is there."""
    ideas, asked, others = make_world(tmp_path)
    fa = ideas.languages["fa"]
    count = len(fa.anchors)
    fa.words["loud"] = Links(
        SITES,
        site=np.repeat(np.arange(SITES), count),
        anchor=np.tile(np.arange(count), SITES),
        share=np.full(SITES * count, 0.9),
        websites=fa.words["fa0x"].websites,
        uses=np.ones(SITES),
    )
    idea, kept = asked["idea 0"], ["fa0y"]

    answer = mark_exam(ideas, asked, others | {"fa": [*others["fa"], "loud"]})["answers"][0]

    assert ideas.missing(Idea(idea.en, [kept, ["loud"]]), "en") < 0.5
    assert answer["place"] == 1


def test_with_a_tie_the_other_word_wins(tmp_path: Path):
    ideas, asked, others = make_world(tmp_path)
    # These do the same job as fa0x, exactly as well.
    ideas.languages["fa"].words["twin"] = ideas.languages["fa"].words["fa0x"]

    answer = mark_exam(ideas, asked, others | {"fa": [*others["fa"], "twin"]})["answers"][0]

    assert answer["place"] == 2
    assert answer["came first"] == ["twin"]


def test_with_an_unclear_word_the_spare_idea_steps_in(tmp_path: Path):
    ideas, asked, others = make_world(tmp_path)
    asked["idea 3"] = Idea([["en3"]], [["fa3x"], ["never seen"]])

    result = mark_exam(ideas, asked, others)

    assert result["words that count"] == 20
    assert result["result"] == "passed"
    # Both words of the idea are out: we can't tell what the unclear one lacks.
    out = [answer["word"] for answer in result["answers"] if answer["unclear words"]]
    assert out == ["fa3x", "never seen"]

    asked["idea 4"] = Idea([["en4"]], [["fa4x"], ["never seen"]])
    assert mark_exam(ideas, asked, others)["result"] == "not finished: not enough text"


@pytest.mark.parametrize(
    ("right", "result"),
    [
        ([True] * 14 + [False] * 6, "passed"),
        ([True] * 13 + [False] * 7, "FAILED"),
        # A spare can't replace a wrong answer.
        ([False] * 7 + [True] * 15, "FAILED"),
        ([True] * 19, "not finished: not enough text"),
    ],
)
def test_the_limits(right: list[bool], result: str):
    answers = [{"right": one, "unclear words": []} for one in right]

    assert judge(answers)["result"] == result


def test_the_gaps_say_what_is_missing_and_when_we_cannot_tell(tmp_path: Path):
    _, asked, _ = make_world(tmp_path)
    file = tmp_path / "gaps.parquet"
    chosen = {
        "both": asked["idea 0"],
        "forgotten": Idea([["en0"]], [["fa0x"]]),
        "unclear": Idea([["en0"]], [["fa0x"], ["never seen"]]),
    }

    write_gaps(BothWays(Ideas(tmp_path, seed=1)), chosen, 0.4, size=2.0, draws=100, file=file)
    rows = {(row["idea"], row["anchor_en"]): row for row in pq.read_table(file).to_pylist()}

    assert len(rows) == 3 * 22
    assert rows["both", "en-a1"]["only_en"] <= 0
    assert rows["both", "en-a1"]["fa_words"] == ["fa0x", "fa0y"]
    assert rows["both", "en-a1"]["fa_strengths"][1] > 1
    assert rows["forgotten", "en-a1"]["only_en"] > 1
    assert rows["unclear", "en-a1"]["only_en"] is None
    assert rows["unclear", "en-a1"]["only_en_unclear_words"] == ["never seen"]


@pytest.fixture
def engine(tmp_path: Path):
    """An Engine with a made-up world. A practice run has passed, so the exam may open."""
    _, asked, others = make_world(tmp_path / "links")
    lists = tmp_path / "word-lists"
    lists.mkdir()
    rows = [
        f"{name},{language},{word},exam"
        for name, idea in asked.items()
        for language in ("en", "fa")
        for (word,) in idea.words(language)
    ]
    (lists / "ideas.csv").write_text("\n".join(["idea,language,word,use", *rows]))
    (lists / "choices.csv").write_text("\n".join(["fa", *others["fa"]]))
    pairs = list(zip(others["en"], others["fa"], strict=True))
    for name, part in {
        "practice": pairs[:10],
        "everyday": pairs[10:20],
        "easy": pairs[20:],
    }.items():
        (lists / f"{name}.csv").write_text("\n".join(["en,fa", *map(",".join, part)]))
    for language in ("en", "fa", "simple/fa"):
        file = tmp_path / "links" / language / "report.json"
        about = {"origin": "native", "corpus version": "test@1", "license": "ODC-By 1.0"}
        file.write_text(json.dumps(json.loads(file.read_text()) | about))
    settings = tmp_path / "settings.toml"
    settings.write_text("seed = 1\n[big_gaps]\nsize = 2.0\ndraws = 100\n[came_back]\nsize = 1.0")
    places = ["--settings", settings, "--data", tmp_path, "--word-lists", lists]

    def run(*words: str) -> None:
        cli.main([*map(str, places), *words, "--reason", "a test"])

    options = cli.argparse.Namespace(settings=settings, data=tmp_path, word_lists=lists)
    run.practice = lambda: pass_the_practice(options)
    return run


def pass_the_practice(options) -> None:
    record, folder = cli.start_record(options, "practice")
    folder.mkdir(parents=True, exist_ok=True)
    cli.write_record(folder, record | {"result": {"tests": {"a test": True}}})


def exams(folder: Path) -> list[Path]:
    return sorted(folder.glob("runs/*-exam"))


def test_the_exam_stays_closed_without_a_practice_run(tmp_path: Path, engine):
    with pytest.raises(SystemExit, match="not passed a practice run"):
        engine("exam")

    assert not exams(tmp_path)


def test_after_the_practice_the_exam_opens_once(tmp_path: Path, engine):
    engine.practice()
    engine("exam")
    (folder,) = exams(tmp_path)
    sheet = (folder / "answer-sheet.md").read_text("utf-8")

    assert "**Result: passed**" in sheet
    assert "**20 of 20** words" in sheet
    assert "test@1 (ODC-By 1.0)" in sheet
    assert "## Spare Words" in sheet
    assert (folder / "gaps.parquet").exists()
    assert json.loads((folder / "run.json").read_text("utf-8"))["result"]["result"] == "passed"

    with pytest.raises(SystemExit, match="already opened"):
        engine("exam")


def test_a_second_look_needs_a_reason_and_the_sheet_shows_it(tmp_path: Path, engine):
    engine.practice()
    engine("exam")
    first = exams(tmp_path)[0]
    first.rename(first.with_name("2000-01-01-000000-exam"))  # Two runs in one second would clash.
    engine("exam", "--again", "we added more text")
    sheet = (exams(tmp_path)[-1] / "answer-sheet.md").read_text("utf-8")

    assert "Exam 2" in sheet
    assert "Why it was opened again: we added more text" in sheet


def test_the_exam_never_shows_a_hard_idea(tmp_path: Path, engine):
    file = tmp_path / "word-lists" / "ideas.csv"
    file.write_text(file.read_text() + "\nhard,en,en-other1,finding\nhard,fa,fa-other1,finding")
    engine.practice()

    with pytest.raises(SystemExit, match="not exam words: hard"):
        engine("exam")

    assert not exams(tmp_path)


def test_new_words_are_a_new_exam_and_used_words_stay_out(tmp_path: Path, engine):
    engine.practice()
    engine("exam")
    first = exams(tmp_path)[0]
    first.rename(first.with_name("2000-01-01-000000-exam"))
    file = tmp_path / "word-lists" / "ideas.csv"
    old = file.read_text().replace(",exam", ",used")
    file.write_text(old)
    engine.practice()
    with pytest.raises(SystemExit, match="used up"):
        engine("exam")

    file.write_text(old + "\nnew,en,en-other1,exam\nnew,fa,fa-other1,exam\nnew,fa,fa-other2,exam")
    engine.practice()
    engine("exam")  # Without a reason: nobody has seen these words.
    sheet = (exams(tmp_path)[-1] / "answer-sheet.md").read_text("utf-8")

    assert "Exam 2" in sheet
    assert "Not the first look" not in sheet
    assert "fa0x" not in sheet


def test_words_that_are_not_counted_yet_do_not_open_the_exam(tmp_path: Path, engine):
    file = tmp_path / "word-lists" / "ideas.csv"
    file.write_text(file.read_text().replace("fa0x", "forgotten"))
    engine.practice()

    with pytest.raises(SystemExit, match="not counted yet: forgotten"):
        engine("exam")

    assert not exams(tmp_path)


def test_an_exam_that_breaks_halfway_still_counts_as_opened(
    engine, monkeypatch: pytest.MonkeyPatch
):
    engine.practice()

    def broken(*_):
        raise OSError("the disk is full")

    monkeypatch.setattr(cli, "mark_exam", broken)
    with pytest.raises(OSError):
        engine("exam")
    with pytest.raises(SystemExit, match="already opened"):
        engine("exam")
