"""Does the Engine read a gap from the picks of a blind reader? A pretend AI picks here.

The gap: *bank* stands near *water*. Half of our sentences could be about money.
"""

import json
from pathlib import Path

import numpy as np
import pytest
from test_ai_reader import ai_reader

from parallex.dictionary import Meaning
from parallex.evidence import Rule, Sentence, ask_meanings, conclude, look_up, read_picks
from parallex.evidence.picks import (
    ANOTHER_MEANING,
    CANDIDATE,
    CANT_TELL,
    NONE,
    NORMAL,
    NOT_CLEAR,
    NOT_LISTED,
    NOT_TRANSLATED,
    UNTRANSLATED,
    name_of,
)

RULE = Rule(read=10, test=10, right=8)
DICTIONARY = {
    ("en", "bank"): [
        Meaning("place for money", "bank", frozenset({"بانک"}), 0),
        Meaning("side of a river", "bank", frozenset({"ساحل"}), 1),
        Meaning("the shore", "bank", frozenset({"ساحل"}), 1),
        Meaning("office of a bank", "bank", frozenset({"بانک"}), 0),
        Meaning("any place for money", "bank", frozenset(), 2),
    ],
    ("en", "water"): [
        Meaning("the liquid", "water", frozenset({"آب"}), 0),
        Meaning("to give to plants", "water", frozenset({"آب دادن"}), 1),
    ],
}
BANK = look_up(DICTIONARY, "en", "bank", ["بانک"])
WATER = look_up(DICTIONARY, "en", "water", ["آب"])
MONEY, RIVER, OFFICE, ANY_PLACE, LIQUID, PLANTS = (
    "place for money",
    "side of a river",
    "office of a bank",
    "any place for money",
    "the liquid",
    "to give to plants",
)


def sentence(number: int, text: str = "The bank has water here.") -> Sentence:
    word, bridge = text.index("bank"), text.index("water")
    return Sentence(
        word="bank",
        sentence=text,
        before="",
        after="",
        start=100,  # The sentence is a part of a text, so its places don't start at 0.
        end=100 + len(text),
        word_start=100 + word,
        word_end=104 + word,
        bridge_start=100 + bridge,
        bridge_end=105 + bridge,
        text_id=str(number),
        site=f"site{number}.com",
        url=f"https://site{number}.com",
        license="ODC-By 1.0",
        corpus_version="1",
    )


def ask(sentences: list[Sentence], bank=BANK, water=WATER, seed: int = 1):
    chance = np.random.default_rng(seed)
    return ask_meanings(sentences, "en", {"bank": bank}, [water] * len(sentences), 60, chance)


def read(bank: list[str | None], water: list[str | None]) -> dict:
    """What we say when the reader sees these meanings in the 20 sentences, in their order."""
    questions, key = ask([sentence(number) for number in range(len(bank))])
    said = []
    for question in questions:
        where = key[question["id"]]
        wanted = (bank if where["role"] == "idea" else water)[where["sentence"]]
        meanings = [NONE, *question["meanings"]]
        said.append({"id": question["id"], "answer": meanings.index(wanted) if wanted else None})
    return conclude(key, read_picks(key, said), RULE)


# What we may say


@pytest.mark.parametrize(
    ("bank", "water", "answer"),
    [
        ([RIVER] * 20, [LIQUID] * 20, ANOTHER_MEANING),
        ([RIVER] * 18 + [MONEY] * 2, [LIQUID] * 20, ANOTHER_MEANING),  # 8 of the 10 new ones
        ([RIVER] * 17 + [MONEY] * 3, [LIQUID] * 20, NOT_CLEAR),  # Only 7
        ([RIVER] * 10 + [MONEY] * 10, [LIQUID] * 20, NOT_CLEAR),  # The new ones say no.
        ([MONEY] * 10 + [RIVER] * 10, [LIQUID] * 20, NOT_CLEAR),  # New ones can't suggest.
        ([MONEY] * 20, [PLANTS] * 20, ANOTHER_MEANING),  # The other word can explain it too.
        ([MONEY] * 20, [LIQUID] * 20, CANDIDATE),
        ([MONEY, OFFICE] * 10, [LIQUID] * 20, CANDIDATE),  # Two texts, but one meaning for us
        ([NONE] * 20, [LIQUID] * 20, NOT_LISTED),
        ([NONE] * 20, [PLANTS] * 20, ANOTHER_MEANING),  # One explanation is enough.
        ([MONEY, RIVER] * 10, [LIQUID] * 20, NOT_CLEAR),
        # The dictionary has no translation of this one, so it can't reject the gap.
        ([ANY_PLACE] * 20, [LIQUID] * 20, NOT_TRANSLATED),
        ([ANY_PLACE] * 20, [PLANTS] * 20, ANOTHER_MEANING),
        ([RIVER] * 17 + [ANY_PLACE] * 3, [LIQUID] * 20, NOT_CLEAR),  # Only 7 of the new ones
        ([ANY_PLACE, NONE] * 10, [LIQUID] * 20, NOT_TRANSLATED),  # Both claim nothing.
        ([ANY_PLACE, MONEY] * 10, [LIQUID] * 20, NOT_CLEAR),
        ([None] * 20, [LIQUID] * 20, NOT_CLEAR),  # A strange answer agrees with nothing.
        ([MONEY] * 9 + [RIVER], [LIQUID] * 9 + [PLANTS], CANT_TELL),  # Not enough sentences
    ],
)
def test_the_answer_follows_from_the_picks(bank: list, water: list, answer: str):
    assert read(bank, water)["answer"] == answer


def test_both_words_must_be_normal_in_the_same_sentences():
    """Each word is normal in 8 new sentences, but both together only in 6."""
    bank = [MONEY] * 10 + [RIVER] * 2 + [MONEY] * 8
    water = [LIQUID] * 18 + [PLANTS] * 2

    result = read(bank, water)
    assert (result["answer"], result["shown"]) == (NOT_CLEAR, 6)


def test_we_save_what_the_first_sentences_suggest_and_every_pick():
    result = read([RIVER] * 19 + [MONEY], [LIQUID] * 20)

    assert result["suggested"] == {"idea": RIVER}
    assert (result["shown"], result["of"]) == (9, 10)
    assert result["sentences"][19] == {"idea": NORMAL, "bridge": NORMAL}
    assert len(result["sentences"]) == 20


def test_one_translation_is_enough_for_a_meaning_that_is_there_twice():
    twice = [
        Meaning("place for money", "bank", frozenset({"بانک"}), 0),
        Meaning("side of a river", "bank", frozenset(), 1),
        Meaning("the shore", "bank", frozenset({"ساحل"}), 1),
        Meaning("any place for money", "bank", frozenset(), 2),
    ]
    known = look_up({("en", "bank"): twice}, "en", "bank", ["بانک"])

    assert [name_of(one, known) for one in twice] == [NORMAL, RIVER, RIVER, UNTRANSLATED]


# When we can't tell


def test_a_word_without_a_normal_meaning_gives_nothing_to_ask():
    assert look_up(DICTIONARY, "en", "river", ["رود"]) is None  # Not in the dictionary
    assert look_up(DICTIONARY, "en", "bank", ["نیمکت"]) is None  # No meaning leads there

    questions, key = ask([sentence(number) for number in range(20)], bank=None)
    assert len(questions) == 20  # Only about the other word
    picks = {question["id"]: 1 for question in questions}
    assert conclude(key, picks, RULE)["answer"] == CANT_TELL


@pytest.mark.parametrize(("unknown", "answer"), [(2, CANDIDATE), (3, CANT_TELL)])
def test_a_few_sentences_with_an_unknown_word_are_allowed(unknown: int, answer: str):
    """An idea can have several words, and the dictionary may miss a rare one."""
    normal = {"role": "idea", "shows": [NONE, NORMAL]}
    key = [{"id": n, "sentence": n, **normal} for n in range(20)]
    key += [
        {"id": 20 + n, "sentence": n, "role": "bridge", "shows": [NONE, NORMAL]} for n in range(20)
    ]
    for one in key[10 : 10 + unknown]:
        one["shows"] = None
    picks = {one["id"]: 1 for one in key if one["shows"]}

    assert conclude(key, picks, RULE)["answer"] == answer


def test_several_words_of_the_other_language_can_all_be_normal():
    known = look_up(DICTIONARY, "en", "bank", ["بانک", "ساحل", "نیمکت"])

    assert known.normal == {0, 1}


# The reader is blind


def test_the_reader_never_sees_the_gap_or_which_word_is_ours():
    questions, _ = ask([sentence(number) for number in range(20)])

    assert {frozenset(question) for question in questions} == {
        frozenset({"id", "language", "word", "sentence", "place", "meanings"})
    }
    assert [question["id"] for question in questions] == list(range(40))
    words = [question["word"] for question in questions]
    assert words != sorted(words) and words[::2] != ["bank"] * 20  # Mixed, so no order to see


def test_the_list_is_in_a_random_order_and_the_same_for_the_same_seed():
    sentences = [sentence(number) for number in range(20)]
    questions, key = ask(sentences)

    orders = {tuple(one["meanings"]) for one in questions if one["word"] == "bank"}
    assert len(orders) > 5
    assert ask(sentences) == (questions, key)
    assert ask(sentences, seed=2) != (questions, key)


def test_of_a_long_sentence_we_show_the_part_around_the_word():
    text = "far " * 100 + "the bank near water " + "away " * 100
    questions, _ = ask([sentence(0, text)])

    for question in questions:
        start = question["place"]
        assert question["sentence"][start:].startswith(question["word"])
        assert 55 < len(question["sentence"].split()) < 70
        assert question["sentence"].startswith("… ") and question["sentence"].endswith(" …")


# The picks


def test_an_answer_can_not_change_and_none_may_be_missing():
    _, key = ask([sentence(0)])
    said = [{"id": 0, "answer": 1}, {"id": 1, "answer": 1}]

    assert read_picks(key, said) == {0: 1, 1: 1}
    with pytest.raises(SystemExit, match="two answers"):
        read_picks(key, [*said, {"id": 0, "answer": 2}])
    with pytest.raises(SystemExit, match="1 questions to go"):
        read_picks(key, said[:1])
    with pytest.raises(SystemExit, match="belong to no question"):
        read_picks(key, [*said, {"id": 7, "answer": 1}])


def test_one_whole_gap_from_the_sentences_to_the_answer(tmp_path: Path):
    """Through the same files as with a real model. The pretend AI thinks of rivers."""
    texts = ["The bank of the river has water.", "The bank has our money, and water too."]
    sentences = [sentence(n, texts[n in (3, 15)]) for n in range(20)]
    questions, key = ask(sentences)
    (tmp_path / "questions.json").write_text(json.dumps({"questions": questions}))

    def pretend(question: str) -> str:
        asks_bank = "«« bank »»" in question
        wanted = (RIVER if "river" in question.split("\n")[1] else MONEY) if asks_bank else LIQUID
        line = next(line for line in question.split("\n") if line.endswith(wanted))
        return f"CLUES: river\nANSWER: {line.split('.')[0]}"

    ai_reader.answer_all(tmp_path, pretend)
    lines = (tmp_path / "said.jsonl").read_text(encoding="utf-8").splitlines()
    result = conclude(key, read_picks(key, map(json.loads, lines)), RULE)

    assert result["answer"] == ANOTHER_MEANING
    assert result["suggested"] == {"idea": RIVER}
    assert result["shown"] == 9
