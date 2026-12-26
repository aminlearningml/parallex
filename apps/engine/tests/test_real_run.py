"""Is the exam fair? It opens once, for an Engine that passed the practice, and marks strictly.

All words here are made up. The words of the real test are never used in a test.
"""

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from parallex import cli
from parallex.evals import ALSO_REPORTED, mark_real

EVERYDAY = [(f"en{n}", f"fa{n}") for n in range(59)]
EASY = [(f"easy{n}", f"asan{n}") for n in range(5)]
RIGHT, WRONG, UNCLEAR = (1, 0.7), (6, 0.7), (1, 0.39)  # Place and self-match.


def write_scores(file: Path, marks: dict[tuple[str, str], tuple[int, float]]) -> Path:
    rows = [
        {
            "en_word": en,
            "fa_word": fa,
            "score": 0.5,
            "rank": place,
            "self_match_en": 0.9,
            "self_match_fa": seen,
        }
        for (en, fa), (place, seen) in marks.items()
    ]
    pq.write_table(pa.Table.from_pylist(rows), file)
    return file


def take_exam(folder: Path, everyday: list, easy: list) -> dict:
    marks = dict(zip(EVERYDAY + EASY, everyday + easy, strict=True))
    return mark_real(
        write_scores(folder / "scores", marks),
        write_scores(folder / "also", {ALSO_REPORTED: WRONG}),
        EVERYDAY,
        EASY,
    )


@pytest.mark.parametrize(
    ("everyday", "easy", "result"),
    [
        ([RIGHT] * 40 + [WRONG] * 19, [RIGHT] * 3 + [WRONG] * 2, "passed"),
        ([RIGHT] * 39 + [WRONG] * 20, [RIGHT] * 5, "FAILED"),
        ([RIGHT] * 59, [RIGHT] * 2 + [WRONG] * 3, "FAILED"),
        ([RIGHT] * 49 + [UNCLEAR] * 10, [RIGHT] * 5, "not finished: not enough text"),
        ([RIGHT] * 59, [RIGHT] * 2 + [UNCLEAR] * 3, "not finished: not enough text"),
        # The easy ideas can't be saved by more text, so this is a fail.
        ([RIGHT] * 49 + [UNCLEAR] * 10, [WRONG] * 3 + [RIGHT] * 2, "FAILED"),
    ],
)
def test_the_limits(tmp_path: Path, everyday: list, easy: list, result: str):
    assert take_exam(tmp_path, everyday, easy)["result"] == result


def test_only_the_first_fifty_clear_pairs_count(tmp_path: Path):
    # 9 unclear ones, then 11 wrong and 39 right. A spare can't replace a wrong answer.
    result = take_exam(tmp_path, [UNCLEAR] * 9 + [WRONG] * 11 + [RIGHT] * 39, [RIGHT] * 5)

    assert result["everyday pairs that count"] == 50
    assert result["everyday pairs right"] == 39
    assert result["result"] == "FAILED"


def test_spare_pairs_never_help(tmp_path: Path):
    result = take_exam(tmp_path, [WRONG] * 11 + [RIGHT] * 48, [RIGHT] * 5)

    assert result["everyday pairs right"] == 39
    assert len(result["answers"]["not used"]) == 9


NO_GAPS = {
    "size": 2.0,
    "draws": 100,
    "everyday pairs": 0,
    "a word against itself": {"en": None, "fa": None},
    "an everyday pair": {"en": None, "fa": None},
    "an everyday pair, with one filter": {"strict": None, "simple": None},
    "missing jobs": 0,
    "missing jobs noticed": 0,
    "ideas": {},
}


@pytest.fixture
def engine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """An Engine with made-up words and texts, that finds every answer."""
    lists = tmp_path / "word-lists"
    lists.mkdir()
    practice = [(f"try{n}", f"emtehan{n}") for n in range(30)]
    for name, pairs in {"practice": practice, "everyday": EVERYDAY, "easy": EASY}.items():
        lines = ["en,fa", *(f"{en},{fa}" for en, fa in pairs)]
        (lists / f"{name}.csv").write_text("\n".join(lines))
    answers = dict([*practice, *EVERYDAY, *EASY, ALSO_REPORTED])
    choices = [fa for _, fa in [*practice, *EVERYDAY, *EASY]]
    (lists / "choices.csv").write_text("\n".join(["fa", *choices]))
    for language in ("en", "fa", "simple/fa"):
        folder = tmp_path / "links" / language
        folder.mkdir(parents=True)
        report = {"origin": "native", "corpus version": "test@1", "license": "ODC-By 1.0"}
        (folder / "report.json").write_text(json.dumps(report))

    def perfect(links, en_words, fa_words, seed, file, seen=lambda word, rows: None):
        file.parent.mkdir(parents=True, exist_ok=True)
        marks = {
            (en, fa): RIGHT if answers[en] == fa else WRONG for en in en_words for fa in fa_words
        }
        write_scores(file, marks)
        for en in en_words:
            seen(en, [row for row in pq.read_table(file).to_pylist() if row["en_word"] == en])

    monkeypatch.setattr(cli, "compare", perfect)
    # There are no links to glue words from. test_ideas.py tests the made-up words.
    monkeypatch.setattr(cli, "Ideas", lambda links, seed: None)
    monkeypatch.setattr(cli, "BothWays", lambda ideas: None)
    nothing = {"made-up words": 0, "sizes": {}}
    monkeypatch.setattr(cli, "try_made_up_words", lambda ideas, pairs, seed: nothing)
    # And no gaps. test_big_gaps.py tests those.
    (lists / "ideas.csv").write_text("idea,language,word,use")
    monkeypatch.setattr(cli, "try_big_gaps", lambda ideas, pairs, used, size, draws: NO_GAPS)
    settings = tmp_path / "settings.toml"
    settings.write_text("seed = 1\n[big_gaps]\nsize = 2.0\ndraws = 100\n[came_back]\nsize = 1.0")
    places = ["--settings", settings, "--data", tmp_path, "--word-lists", lists]
    return lambda *words: cli.main([*map(str, places), *words, "--reason", "a test"])


def sheets(folder: Path) -> list[str]:
    return [file.read_text("utf-8") for file in sorted(folder.glob("runs/*-real/answer-sheet.md"))]


def test_the_exam_stays_closed_without_a_practice_run(tmp_path: Path, engine):
    with pytest.raises(SystemExit, match="not passed a practice run"):
        engine("run", "--real")

    assert not list(tmp_path.glob("runs/*-real"))


@pytest.mark.parametrize("persian", ["fa", "simple/fa"])
def test_a_practice_run_with_other_texts_does_not_count(tmp_path: Path, engine, persian: str):
    engine("run")
    report = {"origin": "native", "corpus version": "test@2", "license": "ODC-By 1.0"}
    (tmp_path / "links" / persian / "report.json").write_text(json.dumps(report))

    with pytest.raises(SystemExit, match="not passed a practice run"):
        engine("run", "--real")


def test_after_the_practice_the_exam_opens_and_says_what_it_is(tmp_path: Path, engine):
    engine("run")
    engine("run", "--real")
    (sheet,) = sheets(tmp_path)

    assert "# Answer Sheet: Real Run 1" in sheet
    assert "**Result: passed**" in sheet
    assert "test@1 (ODC-By 1.0)" in sheet
    assert "checked on 10 texts" in sheet
    assert "مامان" in sheet


def test_a_second_look_needs_a_reason_and_the_sheet_shows_it(
    tmp_path: Path, engine, monkeypatch: pytest.MonkeyPatch
):
    engine("run")
    engine("run", "--real")
    with pytest.raises(SystemExit, match="already opened"):
        engine("run", "--real")
    with pytest.raises(SystemExit, match="already opened"):
        engine("run", "--real", "--again", " ")

    first = next(tmp_path.glob("runs/*-real"))
    first.rename(first.with_name("2000-01-01-000000-real"))  # Two runs in one second would clash.
    engine("run", "--real", "--again", "we added more text")
    last = sheets(tmp_path)[-1]

    assert "# Answer Sheet: Real Run 2" in last
    assert "Not the first look" in last
    assert "we added more text" in last


def test_a_run_that_breaks_halfway_still_counts_as_opened(engine, monkeypatch: pytest.MonkeyPatch):
    engine("run")

    def broken(*_):
        raise OSError("the disk is full")

    monkeypatch.setattr(cli, "compare", broken)
    with pytest.raises(OSError):
        engine("run", "--real")
    with pytest.raises(SystemExit, match="already opened"):
        engine("run", "--real")
