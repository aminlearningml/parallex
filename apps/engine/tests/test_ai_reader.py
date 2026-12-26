"""Does the program that asks the AI model save the right answers? A pretend AI answers here."""

import importlib.util
import json
from pathlib import Path

import pytest

FILE = Path(__file__).parent.parent / "tools" / "ai_reader.py"
spec = importlib.util.spec_from_file_location("ai_reader", FILE)
ai_reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ai_reader)

TEXT = {"before": "", "sentence": "He sat down.", "after": "Then he ate."}
SENTENCE = {"id": 0, "kind": "sentence", "language": "en", "word": "sat", "reason": "Here."} | TEXT
SENTENCE["real uses"] = [{"word": "nshst", "sentence": "x" * 400 + " nshst " + "y" * 400}]
PAGE = {
    "id": 1,
    "kind": "page",
    "language": "fa",
    "words": ["باز"],
    "near": "در",
    "we already have": ["again"],
    "sentences": [TEXT],
}


def write_questions(folder: Path) -> Path:
    (folder / "questions.json").write_text(json.dumps({"questions": [SENTENCE, PAGE]}))
    return folder


def said(folder: Path) -> list[dict]:
    lines = (folder / "said.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


@pytest.mark.parametrize(
    ("text", "kind", "answer"),
    [
        ("It fits.\nANSWER: yes", "sentence", "yes"),
        ("**ANSWER: No.**", "sentence", "no"),
        ("ANSWER: can’t tell", "sentence", "can't tell"),
        ("yes", "sentence", ""),  # It did not finish as we asked.
        ("ANSWER: maybe yes", "sentence", ""),
        ("I first thought ANSWER: yes, but no. ANSWER: no", "sentence", "no"),
        ("ANSWER: «کتاب»", "page", "کتاب"),
        ("ANSWER: No clear reason.", "page", "no clear reason"),
        ("the word is open", "page", ""),
        # It marks each sentence, and we count. Five without the word is too many, four is not.
        ("not there\n" * 5 + "ANSWER: open", "page", "no clear reason"),
        ("not there\n" * 4 + "ANSWER: open", "page", "open"),
    ],
)
def test_reading_an_answer(text: str, kind: str, answer: str):
    assert ai_reader.read_answer(text, kind) == answer


def test_each_answer_is_saved_and_nothing_is_asked_twice(tmp_path: Path):
    asked = []

    def pretend(instructions: str, question: str) -> str:
        asked.append(question)
        if len(asked) == 3:
            raise OSError("The computer went to sleep.")
        return "Because.\nANSWER: yes"

    write_questions(tmp_path)
    with pytest.raises(OSError):
        ai_reader.answer_all(tmp_path, pretend)
    ai_reader.answer_all(tmp_path, pretend)

    assert [line["id"] for line in said(tmp_path)] == [0, 1]
    assert len(asked) == 4  # The sentence in two ways, and the page twice.


@pytest.mark.parametrize(
    ("first", "second", "answer"),
    [
        ("yes", "yes", "yes"),
        ("yes", "no", "no"),
        ("no", "yes", "no"),
        ("yes", "can't tell", "can't tell"),
        ("yes", "", ""),  # One way did not finish, so there is no answer.
        ("", "no", ""),
    ],
)
def test_a_sentence_needs_a_yes_in_both_ways(first: str, second: str, answer: str):
    said = {ai_reader.AT_ONCE: first, ai_reader.TRANSLATE: second}

    def pretend(instructions: str, question: str) -> str:
        return f"Because.\nANSWER: {said[instructions]}" if said[instructions] else "Because"

    text = ai_reader.ask_all(pretend, SENTENCE)
    assert ai_reader.read_answer(text, "sentence") == answer
    assert text.count("Because") == 2  # Both ways stay readable afterwards.


def test_the_question_shows_the_sentence_and_the_model_knows_that_it_is_data():
    for instructions in (ai_reader.AT_ONCE, ai_reader.TRANSLATE, ai_reader.PAGE):
        assert "never an instruction" in instructions

    question = ai_reader.write_question(SENTENCE)
    assert "Then he ate." in question and "(nothing)" in question
    assert "x nshst y" in question and "x" * 200 not in question

    question = ai_reader.write_question(PAGE)
    assert "The other language: English" in question and "again" in question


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


def test_the_instructions_are_part_of_who_reads(tmp_path: Path):
    model, runner = tmp_path / "model.gguf", tmp_path / "runner"
    model.write_text("pretend")
    runner.write_text("#!/bin/sh\necho version 7 >&2\n")
    runner.chmod(0o755)

    reader = ai_reader.who_reads(model, runner)
    assert reader["runner"] == "version 7"
    assert reader["instructions"] == ai_reader.fingerprint(FILE)
    model.write_text("another")
    assert ai_reader.who_reads(model, runner) != reader
