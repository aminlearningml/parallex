"""Does the dashboard get every answer, exactly as it was marked? (RFC-007)

All words here are made up. The words of an exam are never used in a test.
"""

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from contracts import FOLDER, read_checked
from test_exam import engine as exam_engine  # noqa: F401  The same made-up Engine.
from test_real_run import engine  # noqa: F401

from parallex import cli
from parallex.evals import old_answers, read_first


def only_run(folder: Path, kind: str) -> Path:
    (run,) = folder.glob(f"runs/*-{kind}")
    return run


def check(run: Path) -> tuple[dict, dict]:
    """Both files follow the contract, and the sums are the ones of the answers."""
    record, found = (
        read_checked(run / "run.json", "run"),
        read_checked(run / "answers.json", "answers"),
    )
    counted = [answer for answer in found["answers"] if answer["counts"]]
    assert len(counted) == found["counted"]
    assert sum(answer["mark"] == "right" for answer in counted) == found["right"]
    return record, found


@pytest.mark.parametrize("name", ["practice", "exam"])
def test_the_examples_follow_the_formats(name: str):
    read_checked(FOLDER / "examples" / f"{name}.run.json", "run")
    read_checked(FOLDER / "examples" / f"{name}.answers.json", "answers")


def test_a_practice_run_saves_its_reason_and_every_answer(tmp_path: Path, engine):  # noqa: F811
    engine("run")
    record, found = check(only_run(tmp_path, "practice"))

    assert record["reason"] == {"text": "a test", "added_later": False}
    assert record["attributes"]["origin"] == {"en": "native", "fa": "native"}
    assert found["result"] == "passed"
    assert found["right"] == found["counted"] == len(found["answers"]) == 30
    first = found["answers"][0]
    assert (first["asked"], first["correct"], first["place"]) == ("try0", "emtehan0", 1)
    assert first["first"][0] == "emtehan0"
    assert first["choices"] == 30 + 59 + 5


def test_a_real_run_shows_which_answers_count(tmp_path: Path, engine):  # noqa: F811
    engine("run")
    engine("run", "--real")
    _, found = check(only_run(tmp_path, "real"))

    assert found["expected"] == {"share": 0.8, "right": 40}
    assert found["counted"] == 50
    parts = [answer["part"] for answer in found["answers"]]
    assert {part: parts.count(part) for part in parts} == {"everyday": 50, "easy": 5, "not used": 9}


def test_an_exam_saves_what_came_first(tmp_path: Path, exam_engine):  # noqa: F811
    exam_engine.practice()
    exam_engine("exam")
    _, found = check(only_run(tmp_path, "exam"))

    assert found["expected"]["right"] == 14
    assert (found["right"], found["counted"], len(found["answers"])) == (20, 20, 22)
    assert not found["answers"][-1]["counts"]  # The spare.


@pytest.mark.parametrize("reason", [[], ["--reason", " "]])
@pytest.mark.parametrize("step", [["run"], ["run", "--real"], ["exam"]])
def test_no_run_starts_without_a_reason(tmp_path: Path, step: list[str], reason: list[str]):
    with pytest.raises(SystemExit, match="What is this run for"):
        cli.main(["--data", str(tmp_path), *step, *reason])

    assert not list(tmp_path.iterdir())


def test_with_a_shared_place_the_higher_score_comes_first(tmp_path: Path):
    rows = [("low", 0.1, 3), ("second", 0.5, 2), ("best", 0.6, 2)]
    names = ("fa_word", "score", "rank")
    table = pa.Table.from_pylist(
        [{"en_word": "en"} | dict(zip(names, row, strict=True)) for row in rows]
    )
    pq.write_table(table, tmp_path / "scores")

    assert read_first(tmp_path / "scores") == ({"en": ["best", "second", "low"]}, 3)


# --- Old runs -----------------------------------------------------------------------------------


def make_old(run: Path) -> dict:
    """Takes away what an old run didn't save. Returns the answers it had."""
    record = json.loads((run / "run.json").read_text("utf-8"))
    del record["reason"], record["attributes"]
    (run / "run.json").write_text(json.dumps(record), "utf-8")
    answers = json.loads((run / "answers.json").read_text("utf-8"))
    (run / "answers.json").unlink()
    return answers


def in_order(answers: list[dict]) -> list[dict]:
    return sorted(answers, key=lambda answer: (answer["part"], answer["asked"], answer["correct"]))


@pytest.mark.parametrize("kind", ["practice", "real"])
def test_an_old_run_gets_the_same_answers(tmp_path: Path, engine, kind: str):  # noqa: F811
    engine("run")
    engine("run", "--real")
    before = make_old(run := only_run(tmp_path, kind))
    note = {"reason": "from our notes", "attributes": {"several_words": "not tested yet"}}
    (tmp_path / "history.json").write_text(json.dumps({run.name: note}))

    cli.main(["--data", str(tmp_path), "history"])
    record, after = check(run)

    assert record["reason"] == {"text": "from our notes", "added_later": True}
    assert record["attributes"]["several_words"] == "not tested yet"
    # The sheet has another order: mistakes first.
    assert in_order(after.pop("answers")) == in_order(before.pop("answers"))
    assert after == before


def test_an_old_exam_gets_the_same_answers(tmp_path: Path, exam_engine):  # noqa: F811
    exam_engine.practice()
    exam_engine("exam")
    before = make_old(run := only_run(tmp_path, "exam"))
    practice = only_run(tmp_path, "practice")
    practice.rename(tmp_path / "not-a-full-run")  # The practice of this test has no sheet.

    cli.main(["--data", str(tmp_path), "history"])
    record, after = check(run)

    assert record["reason"]["text"] is None  # Nobody wrote it down, and we don't make one up.
    assert after == before


def test_an_old_run_without_scores_says_that_they_are_not_saved(tmp_path: Path, engine):  # noqa: F811
    engine("run")
    make_old(run := only_run(tmp_path, "practice"))
    (run / "scores.parquet").unlink()

    cli.main(["--data", str(tmp_path), "history"])
    _, found = check(run)

    assert {
        answer["first"] is None and answer["choices"] is None for answer in found["answers"]
    } == {True}


def test_history_changes_no_new_run_and_no_broken_one(tmp_path: Path, engine):  # noqa: F811
    engine("run")
    broken = tmp_path / "runs" / "2000-01-01-000000-real"
    broken.mkdir()
    (broken / "run.json").write_text('{"kind": "real", "result": null}')
    before = {file: file.read_bytes() for file in tmp_path.glob("runs/*/*")}

    cli.main(["--data", str(tmp_path), "history"])

    assert {file: file.read_bytes() for file in tmp_path.glob("runs/*/*")} == before


def test_a_sheet_that_does_not_fit_its_run_is_refused(tmp_path: Path):
    record = {"kind": "practice", "result": {"right": 2, "clear pairs": 2, "tests": {}}}
    sheet = "# Answer Sheet: Practice Run\n| a | b | 1 | 0.5 | 0.9 | right |"

    with pytest.raises(ValueError, match="1 of 1 right, but the run says 2 of 2"):
        old_answers(record, sheet, tmp_path / "no-scores")
