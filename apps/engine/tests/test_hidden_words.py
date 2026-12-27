"""Do we join two real words by chance, and hide them so well that nothing gives them away?"""

from pathlib import Path

import numpy as np
import pytest
from test_evidence import corpus  # noqa: F401  A fixture: the tests ask for it by its name.
from test_exam import make_world

from parallex import cli
from parallex.comparison import BothWays, Ideas
from parallex.corpus import find_words
from parallex.dictionary import Meaning
from parallex.evals import (
    Choices,
    Common,
    MadeUp,
    find_choices,
    hide,
    is_for_the_exam,
    make_pairs,
    words_to_count,
)
from parallex.evidence import Sentence
from parallex.learning import count_common

COMMON = Common(word=20, translation=10, most=1000)
NOTHING = {"en": set(), "fa": set()}


def means(*translations: set[str]) -> list[Meaning]:
    """One meaning for each, with its words in the other language, and all of them apart."""
    return [Meaning(f"meaning {n}", "", frozenset(to), n) for n, to in enumerate(translations)]


DICTIONARY = {
    ("en", "bread"): means({"نان"}),
    ("fa", "نان"): means({"bread"}, {"livelihood"}),
    ("en", "door"): means({"در"}, set(), set()),
    ("fa", "در"): means({"door"}, {"in"}),
    ("en", "wall"): means({"دیوار"}, set()),  # Two meanings: not one, and too few to hide.
    ("fa", "دیوار"): means({"wall"}),
}
USES = {
    "en": {"bread": 50, "door": 200, "wall": 90},
    "fa": {"نان": 60, "در": 900, "دیوار": 80},
}


def english(dictionary=DICTIONARY, uses=USES, left_out=NOTHING) -> Choices:
    return find_choices(dictionary, uses, left_out, COMMON)[0]


# Which words can be used


def test_we_keep_a_word_with_one_meaning_and_hide_one_with_several():
    assert english() == Choices("en", {"bread": "نان"}, ["door"])
    assert words_to_count([english()]) == {"en": ["bread", "door"], "fa": ["نان"]}


def test_the_dictionary_must_connect_two_words_from_both_sides():
    assert english(DICTIONARY | {("fa", "نان"): means({"livelihood"})}).kept == {}


@pytest.mark.parametrize("uses", [19, 1001])
def test_words_that_are_too_rare_or_too_common_are_not_used(uses: int):
    changed = USES | {"en": {"bread": uses, "door": uses}}

    assert english(uses=changed) == Choices("en", {}, [])


def test_a_word_that_somebody_has_seen_is_not_used():
    seen = {"en": {"door"}, "fa": {"نان"}}

    assert english(left_out=seen) == Choices("en", {}, [])


# Which pairs we make


def join(
    folder: Path, known: tuple[int, ...] = (12, 14), hidden: list[str] | None = None, most: int = 9
):
    """en6x stands near a12, and en7x near a14. In Persian, only the word for en6x is there."""
    make_world(folder)
    dictionary = {
        (language, f"{language}-a{n}"): means({f"{other}-a{n}"})
        for n in known
        for language, other in (("en", "fa"), ("fa", "en"))
    }
    choices = Choices("en", {"en6x": "fa6"}, hidden or ["en7x"])
    ideas = BothWays(Ideas(folder, seed=1))
    how = {"size": 2.0, "draws": 20, "tries": 5, "bridges": 3, "most": most}
    return list(make_pairs(ideas, choices, dictionary, **how, chance=np.random.default_rng(1)))


def test_the_hidden_word_makes_a_gap_near_its_own_bridge_word(tmp_path: Path):
    near_kept, near_hidden = [("en-a12", "fa-a12")], [("en-a14", "fa-a14")]

    assert join(tmp_path) == [MadeUp("en", "en6x", "en7x", "fa6", near_kept, near_hidden)]


@pytest.mark.parametrize("known", [(12,), (14,)])
def test_both_bridge_words_need_a_normal_meaning(tmp_path: Path, known: tuple[int, ...]):
    assert join(tmp_path, known) == []


def test_a_word_without_a_big_gap_is_not_joined(tmp_path: Path):
    # en6x itself has no other bridge word than the word that we keep.
    assert join(tmp_path, hidden=["en6y"]) == []


def test_we_stop_when_there_are_enough_pairs(tmp_path: Path):
    assert join(tmp_path, most=0) == []


# How we hide them


def sentence(text: str, word: str = "door", bridge: str = "handle") -> Sentence:
    places = (text.index(word), text.index(word) + len(word))
    near = (text.index(bridge), text.index(bridge) + len(bridge))
    about = ("id", "a.com", "https://a.com", "ODC-By 1.0", "1")
    start = 100  # A sentence is a part of a text, so its places don't start at 0.
    moved = [start + place for place in (0, len(text), *places, *near)]
    return Sentence(word, text, "before", "after", *moved, *about)


@pytest.mark.parametrize(
    ("text", "hidden"),
    [
        ("The door has a handle.", "The blint has a handle."),
        ("A handle, a door, bread and a door.", "A handle, a blint, blint and a blint."),
    ],
)
def test_the_made_up_word_stands_in_place_of_both_words(text: str, hidden: str):
    one = hide(sentence(text), "en", {"door", "bread"})

    assert one.sentence == hidden
    assert one.sentence[one.word_start : one.word_end] == one.word == "blint"
    assert one.sentence[one.bridge_start : one.bridge_end] == "handle"
    assert (one.before, one.after) == ("", "")  # They could give the word away.


def test_a_persian_sentence():
    one = hide(sentence("دستگیره این خانه مثل نان است", "خانه", "دستگیره"), "fa", {"خانه", "نان"})

    assert one.sentence == "دستگیره این زمفور مثل زمفور است"
    assert one.sentence[one.bridge_start : one.bridge_end] == "دستگیره"


def test_a_sentence_that_gives_the_word_away_is_not_used():
    assert hide(sentence("The door and other doors have a handle."), "en", {"door"}) is None


def test_the_made_up_words_are_one_word_for_the_engine():
    for language, word in (("en", "blint"), ("fa", "زمفور")):
        assert [found for found, _, _ in find_words(word, language)] == [word]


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
    folder = tmp_path / "ai-reader/pairs"
    folder.mkdir(parents=True)
    (folder / "report.json").write_text("{}")

    with pytest.raises(SystemExit, match="put aside already"):
        cli.main(["--data", str(tmp_path), "ai-words"])
