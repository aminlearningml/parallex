"""Does the Engine show honestly how the AI models do? (RFC-006, RFC-007)"""

import json
import os
from pathlib import Path

import pytest
from contracts import FOLDER, read_checked

from parallex.readers import Readers
from parallex.waiting import wait

LABELS = ["yes", "yes", "no", "no"]


def ask(data: Path, name: str, said: list[str], at: int = 1000, trial: str = "ai-reader-trial"):
    """A made-up trial with four sentences, and what the model said about the first ones."""
    folder = data / trial
    (folder / "answers").mkdir(parents=True, exist_ok=True)
    words = {"noun": "صبر", "verb": "کرد"}
    asked = [{"text": f"جمله {i}", "gold": gold} | words for i, gold in enumerate(LABELS)]
    for questions in ("grammar.json", "grammar2.json"):
        (folder / questions).write_text(json.dumps(asked), encoding="utf-8")
    file = folder / "answers" / f"{name}.jsonl"
    lines = [json.dumps({"i": i, "a": a, "sec": 2.0}) + "\n" for i, a in enumerate(said)]
    file.write_text("".join(lines), encoding="utf-8")
    os.utime(file, (at, at))
    return file


def read(data: Path) -> list[dict]:
    Readers(data).refresh()
    return read_checked(data / "readers.json", "readers")["tests"]


def test_the_example_follows_the_format():
    read_checked(FOLDER / "examples" / "readers.json", "readers")


def test_it_counts_what_was_found_and_what_was_right(tmp_path: Path):
    ask(tmp_path, "gemma-4-26B_q4_0-it-new-thinks", ["yes", "no", "yes", "no"])
    (test,) = read(tmp_path)

    assert test["model"]["name"] == "Gemma 4 26B"
    assert (test["right"]["count"], test["right"]["of"]) == (1, 2)
    assert (test["found"]["count"], test["found"]["of"]) == (1, 2)
    assert test["result"] == "not reached" and test["seconds"] == 2.0
    assert [each["mark"] for each in test["answers"]] == ["right", "wrong", "wrong", "right"]


@pytest.mark.parametrize(
    ("said", "result"),
    [
        (["yes", "yes", "no", "no"], "reached"),
        (["yes", "yes", "no"], "not finished"),
        (
            ["no", "no", "no", "no"],
            "not reached",
        ),  # It never says yes, so it is never right either.
        ([], "not finished"),
    ],
)
def test_it_reaches_the_limits_only_when_it_is_done_and_good_enough(
    tmp_path: Path, said: list, result: str
):
    ask(tmp_path, "a-model-grammar-examples", said)

    assert read(tmp_path)[0]["result"] == result


@pytest.mark.parametrize(
    ("said", "mark", "why"),
    [
        ("Yes.", "right", None),
        ("No, yes would be wrong.\n\nANSWER: yes", "right", "No, yes would be wrong."),
        ("ANSWER: no", "wrong", None),
        ("", "no answer", None),
        ("I know nothing", "no answer", None),
    ],
)
def test_it_reads_the_answer_as_the_trial_does(tmp_path: Path, said: str, mark: str, why):
    ask(tmp_path, "a-model-grammar-explains", [said])
    (answer,) = read(tmp_path)[0]["answers"]

    assert (answer["mark"], answer["why"]) == (mark, why)


def test_a_half_written_answer_waits(tmp_path: Path):
    file = ask(tmp_path, "a-model-new-thinks", ["yes"])
    with file.open("a", encoding="utf-8") as more:
        more.write('{"i": 1, "a": "y')

    assert read(tmp_path)[0]["done"] == 1


def test_the_tests_of_one_model_stay_together(tmp_path: Path):
    ask(tmp_path, "b-grammar-examples", ["yes"], at=1)
    ask(tmp_path, "c-grammar-examples", ["yes"], at=1)
    ask(tmp_path, "a-grammar-examples", ["yes"], at=2)
    ask(tmp_path, "b-grammar-explains", ["yes"], at=3)
    ask(tmp_path, "a-new-short", ["yes"], at=4)
    ask(tmp_path, "a-grammar-plain", ["yes"], at=5, trial="ai-reader-trial-2")

    assert [(test["model"]["name"], test["way"]) for test in read(tmp_path)] == [
        ("b", "examples first"),
        ("b", "it explains first"),
        ("c", "examples first"),
        ("a", "examples first"),
        ("a", "one word"),
        ("a", "examples and a rule"),  # Other sentences, so these stay apart.
    ]


def test_the_waiting_engine_follows_a_trial_and_never_changes_it(tmp_path: Path):
    file = ask(tmp_path, "a-model-new-thinks", ["yes"])
    ask(tmp_path, "a-model-puzzles", ["WORD: heart"])  # A person judges these, so we leave them.
    before, dones = file.read_bytes(), []

    def going_on() -> bool:
        if (tmp_path / "readers.json").exists():
            dones.append(read_checked(tmp_path / "readers.json", "readers")["tests"][0]["done"])
            ask(tmp_path, "a-model-new-thinks", ["yes", "yes"], at=2000)
        return len(dones) < 2

    wait(tmp_path, [], every=0, going_on=going_on)

    assert dones == [1, 2]
    ask(tmp_path, "a-model-new-thinks", ["yes"])
    assert file.read_bytes() == before


def test_without_a_trial_there_is_no_file(tmp_path: Path):
    Readers(tmp_path).refresh()

    assert not (tmp_path / "readers.json").exists()
