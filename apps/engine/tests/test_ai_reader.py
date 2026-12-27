"""Does the program that asks the AI model save the right answers? A pretend AI answers here."""

import importlib.util
import json
from pathlib import Path

import pytest

FILE = Path(__file__).parent.parent / "tools" / "ai_reader.py"
spec = importlib.util.spec_from_file_location("ai_reader", FILE)
ai_reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ai_reader)

# Part 1 of the exam was passed with exactly this question. On 2026-12-27 we compared all 360
# questions of that test: every sign that the model gets is the same. If this number changes, the
# model gets something else, and part 1 must be passed again with new questions (RFC-012).
THE_TESTED_QUESTION = "647816b2e6fd9fe12d0c5c718bb2c276fffde4d2554f18de2f3662877d941827"

CAN = {
    "id": 0,
    "language": "en",
    "word": "can",
    "sentence": "You can open the can.",
    "place": 17,
    "meanings": ["to be able to", "a metal box for food"],
}
SHIR = {
    "id": 1,
    "language": "fa",
    "word": "شیر",
    "sentence": "یک لیوان شیر نوشید",
    "place": 9,
    "meanings": ["lion", "milk", "tap"],
}


def said(folder: Path) -> list[dict]:
    lines = (folder / "said.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def test_the_question_is_exactly_the_tested_one():
    assert ai_reader.how_we_ask() == THE_TESTED_QUESTION


def test_the_question_marks_the_right_word_and_numbers_the_meanings():
    assert ai_reader.write_question(CAN) == (
        "Language: English\n"
        "Sentence: You can open the «« can »».\n"
        "\n"
        "Meanings:\n"
        "1. to be able to\n"
        "2. a metal box for food\n"
        "0. None of these"
    )
    assert "یک لیوان «« شیر »» نوشید" in ai_reader.write_question(SHIR)


@pytest.mark.parametrize(
    ("text", "answer"),
    [
        ("CLUES: open\nANSWER: 2", 2),
        ("**ANSWER:** 1", 1),
        ("ANSWER: 0", 0),
        ("First ANSWER: 1, but no. ANSWER: 2", 2),
        ("ANSWER: 3", None),  # The list has only two.
        ("ANSWER: a metal box", None),
        ("It is the second one.", None),
    ],
)
def test_only_a_number_from_the_list_is_an_answer(text: str, answer: int | None):
    assert ai_reader.read_answer(text, most=2) == answer


def test_each_answer_is_saved_and_nothing_is_asked_twice(tmp_path: Path):
    asked = []

    def pretend(question: str) -> str:
        asked.append(question)
        if len(asked) == 2:
            raise OSError("The computer went to sleep.")
        return "ANSWER: 2"

    (tmp_path / "questions.json").write_text(json.dumps({"questions": [CAN, SHIR]}))
    with pytest.raises(OSError):
        ai_reader.answer_all(tmp_path, pretend)
    ai_reader.answer_all(tmp_path, pretend)

    assert [(line["id"], line["answer"]) for line in said(tmp_path)] == [(0, 2), (1, 2)]
    assert len(asked) == 3  # The first question once, and the second one again.


def test_another_reader_may_not_finish_the_work(tmp_path: Path):
    ai_reader.sign_in(tmp_path, {"model": "a"})
    ai_reader.sign_in(tmp_path, {"model": "a"})

    with pytest.raises(SystemExit, match="Another reader"):
        ai_reader.sign_in(tmp_path, {"model": "b"})


def test_only_the_reader_that_passed_may_see_the_exam(tmp_path: Path):
    (tmp_path / "exam.json").write_text(json.dumps({"reader": {"model": "a"}}))

    with pytest.raises(SystemExit, match="Nothing was asked"):
        ai_reader.sign_in(tmp_path, {"model": "b"})
    assert not (tmp_path / "reader.json").exists()
    ai_reader.sign_in(tmp_path, {"model": "a"})


def test_the_model_and_the_question_are_part_of_who_reads(tmp_path: Path):
    model, runner = tmp_path / "model.gguf", tmp_path / "runner"
    model.write_text("pretend")
    runner.write_text("#!/bin/sh\necho version 7 >&2\n")
    runner.chmod(0o755)

    reader = ai_reader.who_reads(model, runner)
    assert reader["runner"] == "version 7"
    assert reader["instructions"] == THE_TESTED_QUESTION
    model.write_text("another")
    assert ai_reader.who_reads(model, runner) != reader
