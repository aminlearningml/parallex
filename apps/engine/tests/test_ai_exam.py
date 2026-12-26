"""Is the exam for the AI reader fair, and does it catch a bad reader? (RFC-006)

A pretend AI answers here, so the tests are fast and need no model. All words are made up.
"""

import argparse
import csv
import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import create_autospec

import pytest

from parallex import cli
from parallex.corpus import clean
from parallex.evals import KnownReason, Puzzle, make_questions, mark_reader, words_of_reasons
from parallex.evidence import Sentence

NOTHING = "no clear reason"


def sentence(puzzle: int, number: int) -> Sentence:
    text = f"gap {puzzle} sentence {number}"
    places = dict.fromkeys(("word_start", "word_end", "bridge_start", "bridge_end"), 0)
    source = {"text_id": "t", "site": "a.com", "url": "https://a.com", "license": "ODC-By 1.0"}
    return Sentence(
        f"word{puzzle}", text, "", "", 0, len(text), **places, **source, corpus_version="test@1"
    )


def make_puzzles(count: int = 16, sentences: int = 20) -> list[Puzzle]:
    """The first 11 in English, the others in Persian, as in the real exam."""
    return [
        Puzzle(
            has="en" if n < 11 else "fa",
            gone="آب" + "ب" * n if n < 11 else "gone" + "x" * n,
            words=(f"word{n}",),
            bridge=f"bridge{n}",
            left=(f"left{n}",),
            sentences=[sentence(n, place) for place in range(sentences)],
        )
        for n in range(count)
    ]


def ask(puzzles: list[Puzzle], seed: int) -> tuple[list[dict], list[dict]]:
    uses = {word: [sentence(99, n) for n in range(3)] for word in words_of_reasons(puzzles)}
    return make_questions(puzzles, uses, seed)


def mark(answers: list[dict], said: dict[int, str]) -> dict:
    return mark_reader(answers, said, clean)


def perfect(answers: list[dict]) -> dict[int, str]:
    return {answer["id"]: answer["answer"] for answer in answers}


def test_the_exam_has_the_size_and_the_limits_that_we_agreed():
    _, answers = ask(make_puzzles(), seed=1)
    result = mark(answers, perfect(answers))

    assert result["passed"]
    assert {name: (part["needed"], part["of"]) for name, part in result["parts"].items()} == {
        "hidden word": (13, 16),
        "no reason": (9, 10),
        "right reason": (40, 50),
        "wrong reason": (48, 50),
        "other meaning": (45, 50),
    }


@pytest.mark.parametrize(
    ("part", "mistakes"),
    [
        ("hidden word", 3),
        ("no reason", 1),
        ("right reason", 10),
        ("wrong reason", 2),
        ("other meaning", 5),
    ],
)
def test_one_mistake_too_many_in_any_part_fails(part: str, mistakes: int):
    _, answers = ask(make_puzzles(), seed=1)
    ids = [answer["id"] for answer in answers if answer["part"] == part]
    wrong = {"right reason": "no", "wrong reason": "yes", "other meaning": "yes"}
    wrong = wrong.get(part, "something else")

    just_enough = perfect(answers) | dict.fromkeys(ids[:mistakes], wrong)
    too_many = perfect(answers) | dict.fromkeys(ids[: mistakes + 1], wrong)
    assert mark(answers, just_enough)["passed"]
    assert not mark(answers, too_many)["passed"]


@pytest.mark.parametrize("always", ["yes", "no", "can't tell", NOTHING])
def test_a_reader_that_always_says_the_same_fails(always: str):
    questions, answers = ask(make_puzzles(), seed=1)

    assert not mark(answers, {question["id"]: always for question in questions})["passed"]


def test_the_questions_never_show_the_part_or_the_answer():
    questions, answers = ask(make_puzzles(), seed=1)
    key = {answer["id"]: answer for answer in answers}

    for question in questions:
        answer = key[question["id"]]
        assert not {"part", "answer"} & set(question)
        if answer["part"] == "hidden word":
            assert answer["answer"] not in json.dumps(question, ensure_ascii=False)
    pages = [question for question in questions if question["kind"] == "page"]
    assert len({tuple(page) for page in pages}) == 1  # A mixed page looks like the others.
    parts = [key[question["id"]]["part"] for question in questions]
    assert parts != sorted(parts)


def test_a_mixed_page_has_no_gap_that_fills_most_of_it():
    questions, answers = ask(make_puzzles(), seed=1)
    mixed = {answer["id"] for answer in answers if answer["part"] == "no reason"}

    for question in questions:
        if question["id"] in mixed:
            gaps = [one["sentence"].split()[1] for one in question["sentences"]]
            assert len(gaps) == 10
            assert max(gaps.count(gap) for gap in gaps) <= 4


def test_right_reasons_belong_to_the_sentence_and_wrong_ones_do_not():
    puzzles = make_puzzles()
    questions, answers = ask(puzzles, seed=1)
    key = {answer["id"]: answer["answer"] for answer in answers}
    part = {answer["id"]: answer["part"] for answer in answers}
    seen = set()

    for question in questions:
        if part[question["id"]] in ("right reason", "wrong reason"):
            gap = int(question["sentence"].split()[1])
            own = f"«{puzzles[gap].gone}»" in question["reason"]
            assert own == (key[question["id"]] == "yes")
            seen.add(question["sentence"])
    assert len(seen) == 100  # Each sentence comes once.


def test_the_other_meaning_is_the_word_we_kept_and_never_a_close_one():
    puzzles = [replace(one, close=n % 2 == 0) for n, one in enumerate(make_puzzles())]
    questions, answers = ask(puzzles, seed=1)
    part = {answer["id"]: answer["part"] for answer in answers}
    gaps = set()

    for question in questions:
        if part[question["id"]] == "other meaning":
            gap = int(question["sentence"].split()[1])
            assert question["reason"] == f"Here «word{gap}» means the same as «left{gap}»."
            gaps.add(gap)
    assert gaps and all(gap % 2 for gap in gaps)


def test_with_too_many_close_meanings_there_is_no_exam():
    puzzles = [replace(one, close=n > 3) for n, one in enumerate(make_puzzles())]

    with pytest.raises(SystemExit, match="Only 40 other meanings"):
        ask(puzzles, seed=1)


def test_a_word_with_a_third_meaning_gets_no_right_reason():
    puzzles = [replace(one, third=n % 3 == 0) for n, one in enumerate(make_puzzles())]
    questions, answers = ask(puzzles, seed=1)
    part = {answer["id"]: answer["part"] for answer in answers}
    gaps: dict[str, list[int]] = {}

    for question in questions:
        if question["kind"] == "sentence":
            gap = int(question["sentence"].split()[1])
            gaps.setdefault(part[question["id"]], []).append(gap)
    assert len(gaps["right reason"]) == len(gaps["wrong reason"]) == 50
    assert all(gap % 3 for gap in gaps["right reason"])
    # The other parts still use it: there, the answer is right with a third meaning too.
    assert any(gap % 3 == 0 for gap in gaps["wrong reason"])


def test_with_too_many_third_meanings_there_is_no_exam():
    puzzles = [replace(one, third=n > 3) for n, one in enumerate(make_puzzles())]

    with pytest.raises(SystemExit, match="Only 40 right and 50 wrong reasons"):
        ask(puzzles, seed=1)


def test_part_one_shows_the_first_sentences_and_the_others_do_not():
    questions, answers = ask(make_puzzles(), seed=1)
    part = {answer["id"]: answer["part"] for answer in answers}

    for question in questions:
        shown = question.get("sentences", [question])
        first = {int(one["sentence"].split()[3]) < 10 for one in shown}
        assert first == {part[question["id"]] == "hidden word"}


def test_the_same_seed_gives_the_same_exam():
    assert ask(make_puzzles(), seed=1) == ask(make_puzzles(), seed=1)
    assert ask(make_puzzles(), seed=1) != ask(make_puzzles(), seed=2)


@pytest.mark.parametrize(("sentences", "says"), [(10, "mix only 0"), (16, "mix only 9")])
def test_with_too_few_sentences_there_is_no_exam(sentences: int, says: str):
    with pytest.raises(SystemExit, match=says):
        ask(make_puzzles(sentences=sentences), seed=1)


@pytest.mark.parametrize(
    ("said", "right"),
    [("no", True), ("Can't tell", True), ("yes", False), ("yes, because", False), ("", False)],
)
def test_a_strange_answer_to_a_wrong_reason_is_not_right(said: str, right: bool):
    answers = [{"id": 0, "part": "wrong reason", "language": "en", "answer": "no"}]

    assert mark(answers, {0: said})["answers"][0]["right"] == right


def test_no_answer_is_never_right_and_we_say_how_many():
    _, answers = ask(make_puzzles(), seed=1)
    result = mark(answers, {})

    assert result["no answer"] == 176
    assert not any(answer["right"] for answer in result["answers"])


def test_a_hidden_word_may_have_another_spelling_but_not_another_word():
    answers = [{"id": 0, "part": "hidden word", "language": "en", "answer": "کتاب"}]

    assert mark(answers, {0: " «كتاب» "})["answers"][0]["right"]
    assert not mark(answers, {0: "کتاب دفتر"})["answers"][0]["right"]


def test_an_answer_to_no_question_stops_everything():
    with pytest.raises(SystemExit, match="belong to no question"):
        mark([], {7: "yes"})


READER = {"model": "pretend.gguf", "thinks": False}


def write_folder(folder: Path, reader: dict = READER, wrong: int = 0) -> Path:
    """A folder with answers. The first `wrong` ones are missing their point."""
    _, answers = ask(make_puzzles(), seed=1)
    said = perfect(answers) | {n: "something else" for n in range(wrong)}
    folder.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps({"id": n, "answer": word}) for n, word in said.items()]
    (folder / "said.jsonl").write_text("\n".join(lines))
    (folder / "reader.json").write_text(json.dumps(reader))
    (folder / "answers-open-later.json").write_text(json.dumps({"answers": answers}))
    return folder


def test_marking_reads_what_the_reader_wrote(tmp_path: Path, capsys):
    folder = write_folder(tmp_path)
    cli.main(["ai-mark", str(folder)])

    marks = json.loads((folder / "marks.json").read_text())
    assert marks["passed"] and marks["reader"] == READER
    assert "needed 45" in capsys.readouterr().out


def test_marking_needs_one_answer_to_each_question(tmp_path: Path):
    said = write_folder(tmp_path) / "said.jsonl"
    lines = said.read_text().splitlines()

    said.write_text("\n".join([*lines, lines[0]]))
    with pytest.raises(SystemExit, match="two answers"):
        cli.main(["ai-mark", str(tmp_path)])
    said.write_text("\n".join(lines[1:]))
    with pytest.raises(SystemExit, match="not done: 1 questions"):
        cli.main(["ai-mark", str(tmp_path)])
    said.unlink()
    with pytest.raises(SystemExit, match="nothing to mark"):
        cli.main(["ai-mark", str(tmp_path)])


@pytest.fixture
def exam(tmp_path: Path, monkeypatch):
    """Runs the command that opens the exam, on a folder with one marked practice."""
    monkeypatch.setattr(
        cli,
        "make_puzzles",
        lambda _, __, solved, seen, times: make_puzzles() if not solved else 1 / 0,
    )

    monkeypatch.setattr(
        cli, "find_uses", lambda _, __, words: {word: [sentence(99, 0)] for word in words}
    )

    def run(*more: str, wrong: int = 0, reader: dict = READER) -> Path:
        practice = write_folder(tmp_path / "ai-reader" / "1-practice", wrong=wrong)
        cli.main(["ai-mark", str(practice)])
        file = tmp_path / "now.json"
        file.write_text(json.dumps(reader))
        settings = Path(__file__).parent.parent / "settings.toml"
        cli.main(
            ["--data", str(tmp_path), "--settings", str(settings), "ai-exam", str(file), *more]
        )
        return next((tmp_path / "ai-reader").glob("*-exam"))

    return run


def test_the_exam_opens_only_for_the_reader_that_passed(exam):
    with pytest.raises(SystemExit, match="What is this run for"):
        exam()
    with pytest.raises(SystemExit, match="not passed a practice"):
        exam("--reason", "test", wrong=176)
    with pytest.raises(SystemExit, match="not passed a practice"):
        exam("--reason", "test", reader=READER | {"thinks": True})

    folder = exam("--reason", "test")
    assert len(json.loads((folder / "questions.json").read_text())["questions"]) == 176


def test_the_exam_opens_once(exam):
    exam("--reason", "test")

    with pytest.raises(SystemExit, match="already opened"):
        exam("--reason", "test")


def test_another_reader_can_not_take_the_exam(exam):
    folder = exam("--reason", "test")
    write_folder(folder, reader=READER | {"model": "better.gguf"})

    with pytest.raises(SystemExit, match="not the reader that passed"):
        cli.main(["ai-mark", str(folder)])
    write_folder(folder)
    cli.main(["ai-mark", str(folder)])


def test_the_practice_never_uses_a_word_of_the_exam(monkeypatch):
    """The Owner has solved ten words. The practice gets only those, and the exam the others."""
    lists = Path(__file__).parent.parent / "word-lists"
    with open(lists / "ideas.csv", encoding="utf-8", newline="") as file:
        used = [(row["idea"], row["word"]) for row in csv.DictReader(file) if row["use"] == "used"]
    with open(lists / "solved-puzzles.csv", encoding="utf-8", newline="") as file:
        solved = {row["gone"] for row in csv.DictReader(file)}
    known = [KnownReason(idea, "en", gone, ("a",), ("b",), ("c", "d")) for idea, gone in used]
    enough = SimpleNamespace(found=SimpleNamespace(sentences=[sentence(0, n) for n in range(20)]))
    monkeypatch.setattr(cli, "Ideas", lambda *_: "one way")
    monkeypatch.setattr(cli, "BothWays", lambda ideas: ("both ways", ideas))
    asked_with = []

    def find(ideas, *_, **__):
        asked_with.append(ideas)
        return known

    monkeypatch.setattr(cli, "find_known_reasons", find)
    monkeypatch.setattr(cli, "find_sentences", lambda _, __, asked, ___: [enough] * len(asked))
    options = argparse.Namespace(word_lists=lists, data=Path("data"))
    settings = {"seed": 1, "big_gaps": {}}

    practice = {one.gone for one in cli.make_puzzles(options, settings, True, set(), 1)}
    exam = {one.gone for one in cli.make_puzzles(options, settings, False, set(), 1)}
    assert practice == solved
    assert exam == {gone for _, gone in used} - solved
    # A gap must show with both filters for translated texts, as everywhere else (RFC-004).
    assert set(asked_with) == {("both ways", "one way")}

    # One sentence was seen, so 19 are left, and that is too few for a page and its test.
    seen = {enough.found.sentences[0].sentence}
    assert cli.make_puzzles(options, settings, True, seen, 1) == []


def test_a_reason_comes_with_real_uses_of_exactly_its_word():
    puzzles = make_puzzles()
    uses = {
        word: [replace(sentence(99, n), word_end=3)]
        for n, word in enumerate(words_of_reasons(puzzles))
    }
    questions, _ = make_questions(puzzles, uses, seed=1)

    for question in questions:
        if question["kind"] == "sentence":
            other = "fa" if question["language"] == "en" else "en"
            assert f"«{question['meaning']}»" in question["reason"]
            (use,) = question["real uses"]
            assert use["sentence"] == uses[other, question["meaning"]][0].sentence
            assert use["source"]["license"] and use["word"] == "gap"
        else:
            assert "real uses" not in question


def test_real_uses_are_picked_the_way_we_counted(monkeypatch):
    """The pretend functions have the shape of the real ones, so a change there fails here."""
    for name in ("text_files", "how_we_counted"):
        monkeypatch.setattr(cli, name, create_autospec(getattr(cli, name), return_value={}))
    enough = SimpleNamespace(sentences=[sentence(99, n) for n in range(cli.USES)])
    monkeypatch.setattr(cli, "pick_sentences", lambda pairs, most, seed: [enough] * len(pairs))
    asked = [("en", "open"), ("fa", "باز"), ("fa", "جام")]

    uses = cli.find_uses(argparse.Namespace(), {"seed": 1}, asked)

    assert set(uses) == set(asked)
    enough.sentences.pop()
    with pytest.raises(SystemExit, match="fewer than 8"):
        cli.find_uses(argparse.Namespace(), {"seed": 1}, asked)


def test_every_practice_gets_new_sentences(tmp_path: Path, monkeypatch):
    asked = []

    def pretend(options, settings: dict, solved: bool, seen: set[str], times: int) -> list[Puzzle]:
        asked.append((times, len(seen)))
        return make_puzzles()

    monkeypatch.setattr(cli, "make_puzzles", pretend)
    monkeypatch.setattr(
        cli, "find_uses", lambda _, __, words: {word: [sentence(99, 0)] for word in words}
    )
    times = iter([datetime(2026, 1, day, tzinfo=UTC) for day in (1, 2)])
    monkeypatch.setattr(cli, "datetime", SimpleNamespace(now=lambda _: next(times)))
    settings = Path(__file__).parent.parent / "settings.toml"
    for _ in range(2):
        cli.main(["--data", str(tmp_path), "--settings", str(settings), "ai-practice"])

    assert asked[0] == (1, 0)
    assert asked[1][0] == 3 and asked[1][1] > 100
