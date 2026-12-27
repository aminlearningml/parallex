"""Do we find words with a meaning that we can hide, and put half of them aside by chance?"""

import json
from argparse import Namespace
from pathlib import Path

import pytest
from test_evidence import corpus  # noqa: F401  A fixture: the tests ask for it by its name.
from test_exam import make_world

from parallex import cli
from parallex.comparison import BothWays, Ideas
from parallex.dictionary import Meaning
from parallex.evals import (
    Common,
    choose_gaps,
    find_candidates,
    find_hidden,
    is_for_the_exam,
    words_to_count,
)
from parallex.evals.hidden_meanings import Candidate, Hidden
from parallex.learning import count_common

COMMON = Common(word=20, translation=10, most=1000)
NOTHING = {"en": set(), "fa": set()}


def means(*meanings: tuple[str, set[str]]) -> list[Meaning]:
    """Each meaning with its words in the other language, and all of them apart."""
    return [Meaning(text, "", frozenset(to), n) for n, (text, to) in enumerate(meanings)]


LIGHT = {
    ("en", "light"): means(("from a lamp", {"چراغ", "نور"}), ("not heavy", {"سبک"})),
    ("fa", "چراغ"): means(("lamp, light", {"lamp", "light"})),
    ("fa", "نور"): means(("light", {"light"})),
    ("fa", "سبک"): means(("light", {"light"}), ("style", {"style"})),
}
USES = {"en": {"light": 200, "lamp": 30}, "fa": {"چراغ": 40, "نور": 90, "سبک": 70}}


def candidates(dictionary=LIGHT, uses=USES, left_out=NOTHING) -> list[Candidate]:
    return find_candidates(dictionary, uses, left_out, COMMON)


# Which words we try


def test_a_word_needs_two_meanings_and_we_take_the_most_common_translation_of_each():
    assert candidates() == [Candidate("en", "light", ("نور", "سبک"))]
    assert words_to_count(candidates()) == {"en": ["light"], "fa": ["سبک", "نور"]}


def test_the_dictionary_must_connect_two_words_from_both_sides():
    one_side = LIGHT | {("fa", "سبک"): means(("style", {"style"}))}

    assert candidates(one_side) == []


@pytest.mark.parametrize(
    ("word", "uses"), [("light", 19), ("light", 1001), ("سبک", 9), ("سبک", 1001)]
)
def test_words_that_are_too_rare_or_too_common_are_not_used(word: str, uses: int):
    changed = {
        language: some | ({word: uses} if word in some else {}) for language, some in USES.items()
    }

    assert candidates(uses=changed) == []


@pytest.mark.parametrize("seen", [{"en": {"light"}, "fa": set()}, {"en": set(), "fa": {"سبک"}}])
def test_a_word_that_somebody_has_seen_is_not_used(seen: dict):
    assert candidates(left_out=seen) == []


# Which gaps we make


def make_hidden(tmp_path: Path, dictionary: dict, alike: float = 0.2) -> list[Hidden]:
    make_world(tmp_path)
    words = [Candidate("en", "en0", ("fa0x", "fa0y")), Candidate("fa", "fa6", ("en6x", "en6y"))]
    ideas = BothWays(Ideas(tmp_path, seed=1))
    return list(find_hidden(ideas, words, dictionary, alike, size=2.0, draws=20))


def anchors(*jobs: int) -> dict:
    """A dictionary that knows these bridge words."""
    return {
        (language, f"{language}-a{job}"): means(("this", {f"{other}-a{job}"}))
        for job in jobs
        for language, other in (("en", "fa"), ("fa", "en"))
    }


def test_the_meaning_we_take_away_makes_a_gap_near_its_bridge_word(tmp_path: Path):
    assert make_hidden(tmp_path, anchors(0, 1, 12, 13)) == [
        Hidden("en", "en0", kept="fa0y", gone="fa0x", bridge=("en-a0", "fa-a0")),
        Hidden("en", "en0", kept="fa0x", gone="fa0y", bridge=("en-a1", "fa-a1")),
        Hidden("fa", "fa6", kept="en6y", gone="en6x", bridge=("en-a12", "fa-a12")),
        Hidden("fa", "fa6", kept="en6x", gone="en6y", bridge=("en-a13", "fa-a13")),
    ]


def test_the_bridge_word_needs_a_normal_meaning_too(tmp_path: Path):
    found = make_hidden(tmp_path, anchors(1))

    assert [one.near() for one in found] == [(("en0",), "en-a1")]


def test_two_words_that_are_used_alike_are_too_close(tmp_path: Path):
    assert make_hidden(tmp_path, anchors(0, 1, 12, 13), alike=-1.0) == []


def gap(word: str, gone: str, near: str = "a", big: bool = True) -> Hidden:
    return Hidden("en", word, "kept", gone, (near, "b"), big)


def test_a_gap_that_is_not_big_is_only_good_for_a_mixed_page():
    small, big = gap("one", "x", big=False), gap("one", "y", "c")

    [chosen] = choose_gaps([big, small], [30, 30], page=20, half=10)

    assert (chosen.hidden, chosen.mix_with) == (big, small)
    assert choose_gaps([small], [30], page=20, half=10) == []


def test_smaller_gaps_come_last(tmp_path: Path):
    make_world(tmp_path)
    ideas = BothWays(Ideas(tmp_path, seed=1))
    words = [Candidate("en", "en0", ("fa0x", "fa0y"))]

    # No gap is this big, so all are smaller ones.
    found = list(find_hidden(ideas, words, anchors(0, 1), 0.2, size=99, draws=20))

    assert {one.gone for one in found} == {"fa0x", "fa0y"}
    assert not any(one.big for one in found)


def test_of_each_word_we_take_the_biggest_gap_with_enough_sentences():
    gaps = [gap("one", "x"), gap("one", "x", "c"), gap("two", "x"), gap("one", "x", "d")]

    chosen = choose_gaps(gaps, [19, 20, 5, 30], page=20, half=10)

    assert [one.hidden for one in chosen] == [gaps[1]]


@pytest.mark.parametrize(
    ("other", "sentences", "can_mix"),
    [
        ("y", [30, 10], True),
        ("x", [30, 30], False),  # The same meaning is no mix.
        ("y", [29, 10], False),  # The mixed page needs new sentences.
        ("y", [30, 9], False),
    ],
)
def test_a_mixed_page_needs_new_sentences_of_both_meanings(
    other: str, sentences: list[int], can_mix: bool
):
    gaps = [gap("one", "x"), gap("one", other, "c")]

    [chosen] = choose_gaps(gaps, sentences, page=20, half=10)

    assert chosen.mix_with == (gaps[1] if can_mix else None)


# What is put aside


def test_half_of_the_words_are_for_the_exam_and_this_never_changes():
    words = [f"word{number}" for number in range(1000)]
    closed = [is_for_the_exam("en", word, seed=1) for word in words]

    assert 450 < sum(closed) < 550
    assert closed == [is_for_the_exam("en", word, seed=1) for word in words]
    assert closed != [is_for_the_exam("en", word, seed=2) for word in words]


def test_how_common_a_word_is_counts_only_native_texts(corpus):  # noqa: F811
    files = corpus(("a.com", "sun sun moon sky"), ("b.com", "moon moon", "translated"))
    files.pop("language")

    assert count_common(**files, words=["sun", "moon", "fog"], part=1) == {
        "sun": 500_000,
        "moon": 250_000,
    }


def test_the_words_are_put_aside_only_once(tmp_path: Path):
    folder = tmp_path / "ai-reader/words"
    folder.mkdir(parents=True)
    (folder / "report.json").write_text("{}")

    with pytest.raises(SystemExit, match="put aside already"):
        cli.main(["--data", str(tmp_path), "ai-words"])


def test_the_command_shows_only_numbers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
):
    """The slow steps are pretend here. They have their own tests."""
    hidden = [
        Hidden(language, f"{language}word{number}", "kept", "gone", ("sun", "خورشید"))
        for language in ("en", "fa")
        for number in range(40)
    ]
    enough = Namespace(sentences=[None] * 20)
    monkeypatch.setattr(cli, "read_dictionary", lambda folder: {})
    monkeypatch.setattr(cli, "need_texts", lambda options, language: tmp_path)
    monkeypatch.setattr(cli, "need_origins", lambda options, language: tmp_path)
    monkeypatch.setattr(cli, "how_we_counted", lambda *all: {})
    monkeypatch.setattr(cli, "count_common", lambda *files: {})
    monkeypatch.setattr(cli, "count_both_ways", lambda *all: None)
    monkeypatch.setattr(cli, "Ideas", lambda *all: None)
    monkeypatch.setattr(cli, "BothWays", lambda *all: None)
    monkeypatch.setattr(cli, "find_hidden", lambda *all, **more: hidden)
    monkeypatch.setattr(cli, "pick_sentences", lambda pairs, **more: [enough] * len(pairs))

    cli.main(["--data", str(tmp_path), "ai-words"])

    said = capsys.readouterr().out
    assert "word1" not in said and "kept" not in said
    folder = tmp_path / "ai-reader/words"
    practice, exam = (
        {one["hidden"]["word"] for one in json.loads((folder / name).read_text("utf-8"))["words"]}
        for name in ("practice-words.json", "exam-words-never-open.json")
    )
    assert len(practice | exam) == 80 and not practice & exam
    report = json.loads((folder / "report.json").read_text("utf-8"))
    assert report["exam, en"] + report["exam, fa"] == len(exam)
