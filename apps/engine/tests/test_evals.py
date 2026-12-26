"""Is the examiner strict enough? It must fail an Engine that doesn't work."""

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from parallex.cli import main
from parallex.evals import mark, refuse_real_run, write_answer_sheet

WORDS = [(f"en{n}", f"fa{n}") for n in range(100)]


def scores(folder: Path, place, self_match=lambda n: 0.7) -> Path:
    """`place` says where each Persian word lands for each English word."""
    rows = [
        {
            "en_word": f"en{one}",
            "fa_word": f"fa{other}",
            "score": 0.5,
            "rank": place(one, other),
            "self_match_en": 0.9,
            "self_match_fa": self_match(other),
        }
        for one in range(100)
        for other in range(100)
    ]
    pq.write_table(pa.Table.from_pylist(rows), folder / "scores.parquet")
    return folder / "scores.parquet"


def good_engine(one: int, other: int) -> int:
    return (other - one) % 100 + 1  # The correct word is always first.


def test_a_good_engine_passes(tmp_path: Path):
    result = mark(scores(tmp_path, good_engine), WORDS)

    assert result["share right"] == 1.0
    assert result["tests"]["Practice pairs: at least 80% right"] is True
    assert result["tests"]["Mixed-up pairs: at most 10% right"] is True


def test_the_correct_word_must_be_in_the_top_five(tmp_path: Path):
    fifth = mark(scores(tmp_path, lambda one, other: (other - one + 4) % 100 + 1), WORDS)
    sixth = mark(scores(tmp_path, lambda one, other: (other - one + 5) % 100 + 1), WORDS)

    assert fifth["share right"] == 1.0
    assert sixth["share right"] == 0.0
    assert sixth["tests"]["Practice pairs: at least 80% right"] is False


def test_the_mixed_up_test_catches_an_engine_that_says_yes_to_everything(tmp_path: Path):
    result = mark(scores(tmp_path, lambda one, other: 1), WORDS)

    assert result["tests"]["Practice pairs: at least 80% right"] is True  # It looks perfect,
    assert result["tests"]["Mixed-up pairs: at most 10% right"] is False  # but it isn't.


def test_a_word_we_cannot_see_clearly_is_not_counted(tmp_path: Path):
    unclear_last_ten = scores(tmp_path, good_engine, lambda n: 0.39 if n >= 90 else 0.4)
    result = mark(unclear_last_ten, WORDS)

    assert result["clear pairs"] == 90
    assert result["unclear pairs"] == 10


def test_with_nothing_to_compare_it_does_not_say_passed(tmp_path: Path):
    all_clear = mark(scores(tmp_path, good_engine), WORDS)
    none_clear = mark(scores(tmp_path, good_engine, lambda n: 0.1), WORDS)

    assert all_clear["tests"]["Clear pairs are right more often than unclear ones"] is None
    assert none_clear["tests"]["Practice pairs: at least 80% right"] is False


def test_the_answer_sheet_says_it_is_practice(tmp_path: Path):
    result = mark(scores(tmp_path, good_engine), WORDS)
    write_answer_sheet(result, {"fa": "unchecked"}, tmp_path / "sheet.md")
    sheet = (tmp_path / "sheet.md").read_text(encoding="utf-8")

    assert "Practice run. Not a result, and not for publishing." in sheet
    assert "fa: unchecked" in sheet


@pytest.mark.parametrize("origin", ["unchecked", "translated", "native, unchecked", ""])
def test_a_real_run_is_refused_on_texts_nobody_checked(origin: str):
    with pytest.raises(SystemExit, match="No real run"):
        refuse_real_run({"en": "native", "fa": origin})


def test_the_command_refuses_it_too(tmp_path: Path):
    for language in ("en", "fa", "simple/fa"):
        folder = tmp_path / "links" / language
        folder.mkdir(parents=True)
        (folder / "report.json").write_text(json.dumps({"origin": "unchecked"}))

    with pytest.raises(SystemExit, match="No real run"):
        main(["--data", str(tmp_path), "run", "--real", "--reason", "a test"])
