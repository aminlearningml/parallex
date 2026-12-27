"""Does a practice test the whole chain of the AI reader? A pretend AI answers here.

Each word has two meanings. Near *sun* it has the one that we hid, and near *stone* the other one.
"""

import json
import tomllib
from pathlib import Path

import numpy as np
import pytest
from test_ai_reader import THE_TESTED_QUESTION, ai_reader

from parallex import cli
from parallex.dictionary import Meaning
from parallex.evals import HIDDEN, MIXED, Hidden, Material, Usable, draw_words, prepare
from parallex.evidence import Sentence

OTHER = {"en": "fa", "fa": "en"}
PAGE = 20


def usable(language: str, number: int, can_mix: bool = True) -> Usable:
    word = f"{language}word{number}"
    gone = Hidden(language, word, f"{word}-kept", f"{word}-gone", ("sun", "خورشید"))
    kept = Hidden(language, word, f"{word}-gone", f"{word}-kept", ("stone", "سنگ"), big=False)
    return Usable(gone, kept if can_mix else None)


def sentence(gap: Hidden, number: int, site: str | None = None) -> Sentence:
    word, bridge = gap.word, gap.near()[1]
    text = f"{word} {bridge} {number}"
    site = site or f"{bridge}{number}.com"
    places = (0, len(word), len(word) + 1, len(word) + 1 + len(bridge))
    about = (f"id-{site}", site, f"https://{site}", "ODC-By 1.0", "1")
    return Sentence(word, text, "", "", 0, len(text), *places, *about)


def sentences(gap: Hidden, count: int) -> list[Sentence]:
    return [sentence(gap, number) for number in range(count)]


# The sentences of one word


def test_the_mixed_page_has_half_of_each_meaning_and_only_new_sentences():
    word = usable("en", 1)
    near, other = sentences(word.hidden, 30), sentences(word.mix_with, 30)

    ready = prepare(word, near, [near[3], *other], PAGE)

    assert ready.hidden == near[:20]
    assert ready.mixed == [(one, "sun") for one in near[20:]] + [
        (one, "stone") for one in other[:10]
    ]


def test_a_mixed_page_never_has_a_website_twice():
    word = usable("en", 1)
    near = sentences(word.hidden, 30)
    other = [sentence(word.mix_with, 99, site=near[25].site), *sentences(word.mix_with, 9)]

    assert prepare(word, near, other, PAGE).mixed == []  # Only 9 are left.


# Which words


def material(count: int, can_mix: int) -> list[Material]:
    return [
        Material(usable("en", n), [], [("a sentence", "sun")] if n < can_mix else [])
        for n in range(count)
    ]


def test_the_words_come_by_chance_and_some_can_make_a_mixed_page():
    ready = material(30, can_mix=8)

    chosen, again, other = (
        draw_words(ready, 5, 2, np.random.default_rng(seed)) for seed in (1, 1, 2)
    )

    assert chosen == again != other
    assert len({one.usable.hidden.word for one in chosen}) == 5
    # Later practices need these words too, so we take no more than we use.
    assert [bool(one.mixed) for one in chosen] == [True, True, False, False, False]


@pytest.mark.parametrize(("count", "can_mix"), [(4, 4), (30, 1)])
def test_with_too_few_words_we_stop(count: int, can_mix: int):
    with pytest.raises(SystemExit, match="Too few words"):
        draw_words(material(count, can_mix), 5, 2, np.random.default_rng(1))


# The commands


@pytest.fixture
def data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    words = [usable(language, number) for language in ("en", "fa") for number in range(16)]
    dictionary = {}
    for one in words:
        gap = one.hidden
        dictionary[gap.language, gap.word] = [
            Meaning(f"{gap.word} as a stone", "", frozenset({gap.kept}), 0),
            Meaning(f"{gap.word} as a sun", "", frozenset({gap.gone}), 1),
            Meaning(f"{gap.word} as a sun, again", "", frozenset({gap.gone}), 1),
        ]
    for english, persian in (("sun", "خورشید"), ("stone", "سنگ")):
        dictionary["en", english] = [Meaning(english, "", frozenset({persian}), 0)]
        dictionary["fa", persian] = [Meaning(persian, "", frozenset({english}), 0)]
    monkeypatch.setattr(cli, "read_dictionary", lambda folder: dictionary)
    monkeypatch.setattr(
        cli,
        "prepare_words",
        lambda options, settings, new: [
            prepare(one, sentences(one.hidden, 30), sentences(one.mix_with, 30), PAGE)
            for one in new
        ],
    )
    folder = tmp_path / "ai-reader/words"
    folder.mkdir(parents=True)
    saved = [{"hidden": vars(one.hidden), "mix_with": vars(one.mix_with)} for one in words]
    (folder / "practice-words.json").write_text(json.dumps({"words": saved}), encoding="utf-8")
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
    }
    with pytest.raises(SystemExit, match="passed already"):
        run(data, "ai-practice")
    with pytest.raises(SystemExit, match="never changes"):
        run(data, "ai-mark", str(folder))


def test_the_reader_never_sees_what_we_hid(data: Path):
    run(data, "ai-practice")
    folder = data / "ai-reader/practice-1"

    questions = json.loads((folder / "questions.json").read_text("utf-8"))["questions"]

    assert len(questions) == 14 * PAGE * 2
    assert [one["id"] for one in questions] == list(range(560))
    assert {name for one in questions for name in one} == {
        *("id", "language", "word", "sentence", "place", "meanings")
    }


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
        words += {(page["language"], page["word"]) for page in pages}

    assert len(words) == len(set(words)) == 30
    with pytest.raises(SystemExit, match="3 practices failed"):
        run(data, "ai-practice")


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
