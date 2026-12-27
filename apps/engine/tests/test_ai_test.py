"""Does a practice test the whole chain of the AI reader? A pretend AI answers here.

The word that we keep stands near *stone*, and the hidden word near *sun*.
"""

import json
import tomllib
from pathlib import Path

import numpy as np
import pytest
from test_ai_reader import THE_TESTED_QUESTION, ai_reader

from parallex import cli
from parallex.dictionary import Meaning
from parallex.evals import (
    Choices,
    Joined,
    MadeUp,
    Material,
    draw_pairs,
    is_for_the_exam,
    prepare,
)
from parallex.evals.ai_test import HIDDEN, MIXED, NORMAL_PAGE, Needed, mark_test
from parallex.evidence import Rule, Sentence

PAGE = 20
STONE, SUN = ("stone", "سنگ"), ("sun", "خورشید")


def joined(language: str, number: int) -> Joined:
    kept, hidden = f"{language}kept{number}", f"{language}hidden{number}"
    return Joined(language, kept, hidden, f"{kept}-there", STONE, SUN)


def sentences(
    language: str, bridge: tuple[str, str], count: int = 30, word: str = "word"
) -> list[Sentence]:
    return [sentence(language, bridge, number, word=word) for number in range(count)]


def sentence(
    language: str,
    bridge: tuple[str, str],
    number: int,
    site: str | None = None,
    word: str = "word",
) -> Sentence:
    near = bridge[language == "fa"]
    text = f"{word} {near} {number}"
    site = site or f"{near}{number}.com"
    places = (0, len(text), 0, len(word), len(word) + 1, len(word) + 1 + len(near))
    return Sentence(word, text, "", "", *places, "id", site, f"https://{site}", "ODC-By 1.0", "1")


# The sentences of one pair


def test_the_mixed_page_has_half_of_each_word_and_only_new_sentences():
    kept, hidden = sentences("en", STONE), sentences("en", SUN)

    ready = prepare(joined("en", 1), kept, hidden, PAGE)

    assert (ready.kept, ready.hidden) == (kept[:20], hidden[:20])
    assert ready.mixed == [(one, True) for one in hidden[20:]] + [(one, False) for one in kept[20:]]


def test_a_mixed_page_never_has_a_website_twice():
    hidden = sentences("en", SUN)
    kept = [*sentences("en", STONE, 29), sentence("en", STONE, 99, site=hidden[25].site)]

    assert prepare(joined("en", 1), kept, hidden, PAGE) is None  # Only 9 are left.


def test_the_pairs_come_by_chance_and_with_too_few_we_stop():
    ready = [Material(joined("en", number), [], [], []) for number in range(30)]

    chosen, again, other = (draw_pairs(ready, 5, np.random.default_rng(seed)) for seed in (1, 1, 2))

    assert chosen == again != other
    assert len({one.pair.kept for one in chosen}) == 5
    with pytest.raises(SystemExit, match="Too few words"):
        draw_pairs(ready[:4], 5, np.random.default_rng(1))


# The commands


@pytest.fixture
def data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    pairs = [joined(language, number) for language in ("en", "fa") for number in range(16)]
    dictionary = {}
    for one in pairs:
        dictionary[one.language, one.kept] = [
            Meaning(f"{one.kept} as a stone", "", frozenset({one.translation}), 0)
        ]
        # The dictionary has the first meaning twice, and the reader takes one of them.
        dictionary[one.language, one.hidden] = [
            Meaning(f"{one.hidden} as a sun", "", frozenset({"there"}), 0),
            Meaning(f"{one.hidden} as a sun, again", "", frozenset({"over there"}), 1),
            Meaning(f"{one.hidden} as a moon", "", frozenset({"elsewhere"}), 2),
        ]
    for english, persian in (STONE, SUN):
        dictionary["en", english] = [Meaning(english, "", frozenset({persian}), 0)]
        dictionary["fa", persian] = [Meaning(persian, "", frozenset({english}), 0)]
    monkeypatch.setattr(cli, "read_dictionary", lambda folder: dictionary)

    def prepare_pairs(options, settings, new) -> list[Material]:
        return [
            prepare(
                Joined(one.language, one.kept, one.hidden, one.translation, STONE, SUN),
                sentences(one.language, STONE, word=one.kept),
                sentences(one.language, SUN, word=one.hidden),
                PAGE,
            )
            for one in new
        ]

    monkeypatch.setattr(cli, "prepare_pairs", prepare_pairs)
    folder = tmp_path / "ai-reader/pairs"
    folder.mkdir(parents=True)
    saved = {"pairs": [vars(one) for one in pairs]}
    for name in ("practice-words", "exam-words-never-open"):
        (folder / f"{name}.json").write_text(json.dumps(saved), encoding="utf-8")
    return tmp_path


def run(data: Path, *step: str) -> None:
    cli.main(["--data", str(data), *step])


def good_reader(question: str) -> str:
    """Near *sun* it sees the sun, and near *stone* the stone."""
    head, meanings = question.split("Meanings:\n")
    seen = "sun" if "sun" in head or "خورشید" in head else "stone"
    lines = [line for line in meanings.split("\n") if not line.startswith("0.")]
    line = next((line for line in lines if f"as a {seen}" in line), lines[0])
    return f"ANSWER: {line.split('.')[0]}"


def answer(folder: Path, reader=good_reader, **changed: str) -> None:
    wanted = json.loads((folder / "wanted-reader.json").read_text("utf-8"))
    ai_reader.sign_in(folder, {"model": "gemma"} | wanted)
    ai_reader.answer_all(folder, reader)
    who = json.loads((folder / "reader.json").read_text("utf-8")) | changed
    (folder / "reader.json").write_text(json.dumps(who), encoding="utf-8")


def test_a_good_reader_passes_and_then_there_is_no_other_practice(data: Path):
    run(data, "ai-practice")
    folder = data / "ai-reader/practice-1"
    answer(folder)
    run(data, "ai-mark", str(folder))

    marks = json.loads((folder / "marks.json").read_text("utf-8"))
    assert marks["passed"]
    assert marks["parts"] == {
        HIDDEN: {"right": 10, "of": 10, "needed": 8},
        MIXED: {"right": 4, "of": 4, "needed": 4},
        NORMAL_PAGE: {"right": 4, "of": 4, "needed": 3},
    }
    with pytest.raises(SystemExit, match="passed already"):
        run(data, "ai-practice")
    with pytest.raises(SystemExit, match="never changes"):
        run(data, "ai-mark", str(folder))


def test_the_reader_never_sees_what_we_hid(data: Path):
    run(data, "ai-practice")
    folder = data / "ai-reader/practice-1"

    questions = json.loads((folder / "questions.json").read_text("utf-8"))["questions"]

    assert len(questions) == 18 * PAGE * 2
    assert [one["id"] for one in questions] == list(range(720))
    assert {name for one in questions for name in one} == {
        *("id", "language", "word", "sentence", "place", "meanings")
    }


def test_the_reader_sees_the_real_word_and_the_meanings_of_both(data: Path):
    """A made-up word in its place made the reader say "none of these" (RFC-012)."""
    run(data, "ai-practice")
    folder = data / "ai-reader/practice-1"
    questions = json.loads((folder / "questions.json").read_text("utf-8"))["questions"]
    pages = json.loads((folder / "answers-open-later.json").read_text("utf-8"))["pages"]

    page = next(page for page in pages if page["kind"] == HIDDEN)
    kept, hidden = page["words"]
    ids = {one["id"] for one in page["key"] if one["role"] == "idea"}
    asked = [one for one in questions if one["id"] in ids]

    assert {one["word"] for one in asked} == {hidden}
    assert all(one["sentence"][one["place"] :].startswith(hidden) for one in asked)
    assert all(f"{kept} as a stone" in one["meanings"] for one in asked)
    assert all(len(one["meanings"]) == 4 for one in asked)


def test_after_three_failed_practices_we_stop_and_each_has_new_words(data: Path):
    words = []
    for number in (1, 2, 3):
        run(data, "ai-practice")
        folder = data / f"ai-reader/practice-{number}"
        with pytest.raises(SystemExit, match="not marked yet"):
            run(data, "ai-practice")
        answer(folder, lambda question: "ANSWER: 0")  # It never finds a meaning.
        run(data, "ai-mark", str(folder))
        pages = json.loads((folder / "answers-open-later.json").read_text("utf-8"))["pages"]
        words += {(page["language"], word) for page in pages for word in page["words"]}

    assert len(words) == len(set(words)) == 60
    with pytest.raises(SystemExit, match="3 practices failed"):
        run(data, "ai-practice")


def test_a_reader_that_explains_a_normal_page_away_fails(data: Path):
    """The four gaps that wait could be lost like this."""

    def careless(question: str) -> str:
        page = question.split("Meanings:")[0]
        lines = question.split("\n")
        other = next((line for line in lines if "as a moon" in line), "")
        if other and ("stone" in page or "سنگ" in page):
            return f"ANSWER: {other.split('.')[0]}"
        return good_reader(question)

    run(data, "ai-practice")
    folder = data / "ai-reader/practice-1"
    answer(folder, careless)
    run(data, "ai-mark", str(folder))

    marks = json.loads((folder / "marks.json").read_text("utf-8"))
    assert not marks["passed"]
    assert marks["parts"][NORMAL_PAGE]["right"] == 0
    assert marks["explained away"]["pages"] == 4


# The exam


def open_exam(data: Path) -> Path:
    run(data, "ai-practice")
    answer(data / "ai-reader/practice-1")
    run(data, "ai-mark", str(data / "ai-reader/practice-1"))
    run(data, "ai-exam")
    return data / "ai-reader/exam"


def test_the_exam_stays_closed_without_a_passed_practice(data: Path):
    with pytest.raises(SystemExit, match="stays closed"):
        run(data, "ai-exam")
    run(data, "ai-practice")
    folder = data / "ai-reader/practice-1"
    answer(folder, lambda question: "ANSWER: 0")
    run(data, "ai-mark", str(folder))

    with pytest.raises(SystemExit, match="stays closed"):
        run(data, "ai-exam")
    assert not (data / "ai-reader/exam").exists()


def test_the_exam_opens_once_shows_no_words_and_has_its_own_limits(
    data: Path, capsys: pytest.CaptureFixture
):
    folder = open_exam(data)
    said = capsys.readouterr().out
    assert "kept" not in said and "hidden1" not in said
    with pytest.raises(SystemExit, match="only once"):
        run(data, "ai-exam")
    answer(folder)
    run(data, "ai-mark", str(folder))

    marks = json.loads((folder / "marks.json").read_text("utf-8"))
    assert marks["passed"]
    assert marks["parts"] == {
        HIDDEN: {"right": 30, "of": 30, "needed": 24},
        MIXED: {"right": 10, "of": 10, "needed": 9},
        NORMAL_PAGE: {"right": 10, "of": 10, "needed": 7},
    }
    assert marks["explained away"] == {"pages": 0, "at most": 1}


@pytest.mark.parametrize(("persian", "passes"), [(11, True), (10, False)])
def test_the_exam_needs_enough_hidden_words_in_each_language(persian: int, passes: bool):
    """With 15 of 15 in English, 24 of 30 would be enough with only 9 in Persian."""
    right = [("en", True)] * 15 + [("fa", n < persian) for n in range(15)]
    pages = []
    for number, (language, good) in enumerate(right):
        shows = ["none of these", "a sun"]
        key = [
            {
                "id": number * 40 + place * 20 + n,
                "sentence": n,
                "role": role,
                "shows": shows if good else None,
            }
            for place, role in enumerate(("idea", "bridge"))
            for n in range(20)
        ]
        about = {"kind": HIDDEN, "language": language, "words": ["a", "b"]}
        pages.append(about | {"right meanings": ["a sun"], "key": key})
    picks = {one["id"]: 1 for page in pages for one in page["key"] if one["shows"]}

    marks = mark_test(pages, picks, Rule(10, 10, 8), Needed(24, 0, 0, 1, 11))

    assert marks["hidden words in each language"]["right"] == {"en": 15, "fa": persian}
    assert marks["passed"] == passes


def test_the_command_shows_only_numbers(
    data: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
):
    """The slow steps are pretend here. They have their own tests."""
    (data / "ai-reader/pairs/practice-words.json").unlink()
    choices = [
        Choices(
            language,
            {f"{language}kept{n}": "there" for n in range(80)},
            [f"{language}hidden{n}" for n in range(80)],
        )
        for language in ("en", "fa")
    ]

    def make_pairs(ideas, half: Choices, *rest, **how):
        for kept, hidden in zip(half.kept, half.hidden, strict=False):
            yield MadeUp(half.language, kept, hidden, "there", [STONE], [SUN])

    for name in ("need_texts", "need_origins", "count_common", "count_both_ways", "Ideas"):
        monkeypatch.setattr(cli, name, lambda *all: None)
    monkeypatch.setattr(cli, "BothWays", lambda *all: None)
    monkeypatch.setattr(cli, "find_choices", lambda *all: choices)
    monkeypatch.setattr(cli, "make_pairs", make_pairs)

    run(data, "ai-words")

    said = capsys.readouterr().out
    assert "kept" not in said and "hidden" not in said
    for name, closed in (("practice-words", False), ("exam-words-never-open", True)):
        file = data / f"ai-reader/pairs/{name}.json"
        pairs = json.loads(file.read_text("utf-8"))["pairs"]
        assert len(pairs) > 40
        for one in pairs:
            for word in (one["kept"], one["hidden"]):
                assert is_for_the_exam(one["language"], word, seed=20261227) == closed


def test_another_reader_does_not_count(data: Path):
    run(data, "ai-practice")
    folder = data / "ai-reader/practice-1"
    answer(folder, **{"model file": "another"})

    with pytest.raises(SystemExit, match="can't count"):
        run(data, "ai-mark", str(folder))


def test_the_reader_in_the_settings_asks_the_tested_question():
    file = Path(__file__).parent.parent / "settings.toml"
    settings = tomllib.loads(file.read_text(encoding="utf-8"))

    assert cli.tested_reader(settings)["instructions"] == THE_TESTED_QUESTION
