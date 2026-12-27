"""Do the word lists follow our rules? The reasons are in word-lists/README.md."""

import csv
import re
from pathlib import Path

import pytest

from parallex.corpus import clean

LISTS = Path(__file__).parent.parent / "word-lists"

# The words of the first 10 ideas (docs/research/first-ten-ideas.md).
IDEAS_EN = "three mother mom water bread night love fear sadness sad patience luck".split()
EASY_FA = "سه مادر مامان آب نان شب".split()
HARD_FA = "عشق ترس غم ناراحت غمگین صبر تحمل شکیبایی بردباری شانس بخت اقبال".split()


def read(name: str) -> list[dict[str, str]]:
    with open(LISTS / f"{name}.csv", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def pairs(name: str) -> set[tuple[str, str]]:
    return {(row["en"], row["fa"]) for row in read(name)}


def test_the_lists_have_the_agreed_size():
    sizes = {
        name: len(read(name)) for name in ["anchors", "choices", "practice", "everyday", "easy"]
    }

    assert sizes == {"anchors": 173, "choices": 246, "practice": 126, "everyday": 59, "easy": 5}


def test_a_word_is_an_anchor_only_once():
    anchors = read("anchors")

    assert len({row["en"] for row in anchors}) == len(anchors)
    assert len({row["fa"] for row in anchors}) == len(anchors)


def test_an_idea_is_not_a_bridge_to_itself():
    for row in read("anchors"):
        assert row["en"] not in IDEAS_EN
        assert row["fa"] not in EASY_FA + HARD_FA


def test_the_engine_cannot_show_us_a_hard_idea_yet():
    words = {row["fa"] for row in read("choices")}

    assert words.isdisjoint(HARD_FA)


def test_we_never_practice_with_the_words_of_the_real_test():
    assert pairs("practice").isdisjoint(pairs("everyday") | pairs("easy"))


@pytest.mark.parametrize("name", ["practice", "everyday", "easy"])
def test_the_right_answer_is_always_one_of_the_choices(name: str):
    choices = {row["fa"] for row in read("choices")}

    assert {fa for _, fa in pairs(name)} <= choices


@pytest.mark.parametrize("name", ["anchors", "choices", "practice", "everyday", "easy"])
def test_every_word_is_spelled_the_way_we_count(name: str):
    """One form of ی and ک, no half-space, no capital letters. See ADR-002."""
    for row in read(name):
        assert re.fullmatch("[آابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهیئ]+", row["fa"]), row
        assert re.fullmatch("[a-z]+", row.get("en", "x")), row


def test_a_form_belongs_to_one_word_on_our_lists():
    forms = read("forms")
    ours = {row["en"] for name in ["anchors", "practice", "everyday", "easy"] for row in read(name)}

    assert {row["en"] for row in forms} <= ours
    assert ours.isdisjoint(row["form"] for row in forms)  # Such as «children»
    assert len({row["form"] for row in forms}) == len(forms)
    assert {"en": "year", "form": "years"} in forms
    assert {"en": "color", "form": "colours"} in forms  # British spelling


def exam_words() -> list[dict[str, str]]:
    return [row for row in read("ideas") if row["use"] != "finding"]


def test_the_hard_ideas_that_are_open():
    ideas: dict[str, list[str]] = {}
    for row in read("ideas"):
        if row["use"] == "finding":
            ideas.setdefault(row["idea"], []).append(row["word"])

    assert ideas == {
        "fear": ["fear", "scared", "afraid of", "ترس", "وحشت", "هراس"],
        "worry": ["worry", "worried", "نگرانی", "نگران"],
        "luck": ["luck", "lucky", "unlucky", "خوش شانس", "بد شانس"],
        "patience": ["patience", "صبر", "شکیبایی", "بردباری", "حوصله"],
        "love": ["love", "loved", "عشق", "عاشق", "دوست داشتن"],
        "sadness": ["sad", "sadness", "grief", "sorrow", "غمگین", "غم", "اندوه"],
    }


def test_a_form_of_an_idea_belongs_to_one_word():
    ideas = {(row["language"], row["word"]) for row in read("ideas") if row["use"] == "finding"}
    others = {value for row in read("forms") for value in row.values()}
    for name in ["anchors", "choices", "practice", "everyday", "easy"]:
        others |= {value for row in read(name) for value in row.values()}
    rows = read("idea-forms")
    forms = {row["form"] for row in rows}

    assert {(row["language"], row["word"]) for row in rows} <= ideas
    assert len(forms) == len(rows)
    assert forms.isdisjoint(others | {row["word"] for row in read("ideas")})
    assert "میترسم" in forms  # می‌ترسم, without its half-space
    assert "ترسیم" not in forms  # It looks like "we fear", but it means "drawing".


def test_an_exam_idea_is_one_word_with_two_jobs():
    ideas: dict[str, dict[str, list[str]]] = {}
    uses: dict[str, str] = {}
    for row in exam_words():
        ideas.setdefault(row["idea"], {"en": [], "fa": []})[row["language"]].append(row["word"])
        uses[row["idea"]] = row["use"]

    assert list(uses.values()).count("used") == 11 + 12  # Two exams: 10 ideas each, and the spares
    for words in ideas.values():
        assert sorted(len(words[language]) for language in ("en", "fa")) == [1, 2]


def test_we_have_never_seen_the_words_of_the_next_exam():
    seen = set(IDEAS_EN + EASY_FA + HARD_FA)
    for name in ["anchors", "choices", "practice", "everyday", "easy"]:
        for row in read(name):
            seen |= {row.get("en"), row["fa"]}
    words = [row["word"] for row in exam_words()]

    assert seen.isdisjoint(words)
    assert len(set(words)) == len(words)


def test_an_exam_word_is_counted_in_the_spelling_we_read():
    """We read 20 uses of «state», not of «stated». Other forms can have another meaning."""
    words = {row["word"] for row in exam_words()}
    forms = read("forms") + read("idea-forms")

    assert words.isdisjoint(value for row in forms for value in row.values())


def test_the_words_of_an_idea_are_spelled_the_way_we_count():
    letters = {"en": "[a-z]+", "fa": "[آابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهیئ]+"}
    # A phrase of an idea needs a card that passed its tests, or nothing would count it.
    phrases = {(row["language"], row["phrase"]) for row in read("phrases") if row["job"] == "count"}
    for row in read("ideas"):
        is_phrase = (row["language"], row["word"]) in phrases
        assert is_phrase or re.fullmatch(letters[row["language"]], row["word"]), row
    for row in read("idea-forms"):
        assert re.fullmatch(letters[row["language"]], row["form"]), row


def test_a_word_of_a_left_out_topic_is_never_a_word_we_count():
    # Otherwise we would throw away exactly the texts that show how the word is used.
    counted = set(IDEAS_EN + EASY_FA + HARD_FA)
    for name in ["anchors", "choices", "practice", "everyday", "easy", "forms", "idea-forms"]:
        for row in read(name):
            counted |= set(row.values())
    counted |= {row["word"] for row in read("ideas")}

    assert not counted & {row["word"] for row in read("left-out-topics")}


def test_a_word_that_makes_a_text_personal_is_never_a_word_we_count():
    # We pick texts because they have these words. So they are common there because of us, and a
    # gap about one of them would say nothing about the language.
    counted = set(IDEAS_EN + EASY_FA + HARD_FA)
    for name in ["anchors", "choices", "practice", "everyday", "easy", "forms", "idea-forms"]:
        for row in read(name):
            counted |= set(row.values())
    counted |= {row["word"] for row in read("ideas")}

    assert not counted & {row["word"] for row in read("personal-words")}
    assert not counted & {row["word"] for row in read("personal-stories")}


def test_the_words_that_make_a_text_personal_have_the_spelling_we_count():
    for row in read("personal-words") + read("personal-stories"):
        assert clean(row["word"], row["language"]) == row["word"]


def test_a_personal_website_is_on_the_list_once_and_without_www():
    sites = [(row["language"], row["site"]) for row in read("personal-sites")]

    assert len(set(sites)) == len(sites)
    for _, site in sites:
        assert re.fullmatch(r"(?!www\.)[a-z0-9]+(\.[a-z]+)+", site), site


def test_no_foreign_publisher_is_a_personal_website():
    # So the step for personal texts doesn't have to look for foreign publishers.
    foreign = {row["site"] for row in read("foreign-publishers")}

    assert not foreign & {row["site"] for row in read("personal-sites")}


def test_the_solved_puzzles_are_words_of_past_exams():
    past = {(row["idea"], row["word"]) for row in read("ideas") if row["use"] == "used"}
    solved = [(row["idea"], row["gone"]) for row in read("solved-puzzles")]
    assert len(set(solved)) == len(solved) == 10
    assert set(solved) <= past
    assert {row["idea"] for row in read("close-meanings")} <= {idea for idea, _ in past}
    assert {(row["idea"], row["word"]) for row in read("third-meanings")} <= past


def test_a_form_in_films_belongs_to_one_word_and_has_the_spelling_we_look_for():
    rows = read("film-forms")

    assert len({row["form"] for row in rows}) == len(rows)
    assert all(clean(row["form"], "fa") == row["form"] for row in rows)
    assert {row["word"] for row in rows} <= {row["form"] for row in rows}
