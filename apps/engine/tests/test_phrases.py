"""Does the finder take the phrases on our cards, and nothing else (RFC-008)?"""

import csv
from dataclasses import replace
from pathlib import Path

import pytest

from parallex.corpus import clean, find_phrases, find_words, read_cards

LISTS = Path(__file__).parent.parent / "word-lists"
CARDS = {language: read_cards(LISTS, language) for language in ("fa", "en")}


def find(text: str, language: str = "fa") -> list[tuple[str, str, bool]]:
    """Each phrase with the words it covers, and if it counts."""
    words = [word for word, *_ in find_words(text, language)]
    return [
        (one.phrase, " ".join(words[one.place : one.place + one.length]), one.counts)
        for one in find_phrases(text, language, CARDS[language])
    ]


@pytest.mark.parametrize(
    ("text", "covers"),
    [
        ("من تو را دوست دارم", "دوست دارم"),
        ("مادرم را خیلی دوست داشتم", "دوست داشتم"),
        ("خیلی دوستش دارم", "دوستش دارم"),
        ("تو را دوست می\u200cدارم", "دوست میدارم"),
        ("او را دوست می دارد", "دوست می دارد"),  # Without the half-space, as on many web pages
        ("تو را همیشه دوست خواهم داشت", "دوست خواهم داشت"),
        ("آنها یکدیگر را دوست ندارند", "دوست ندارند"),
        ("این فیلم رو دوست داره", "دوست داره"),  # Spoken Persian
    ],
)
def test_to_love_someone_or_something_counts(text: str, covers: str):
    assert find(text) == [("دوست داشتن", covers, True)]


@pytest.mark.parametrize(
    "text", ["دوست دارم بیایم", "اگر دوست دارید بدانید", "خانه را دید. دوست دارم بروم"]
)
def test_to_want_something_is_found_but_does_not_count(text: str):
    assert [(phrase, counts) for phrase, _, counts in find(text)] == [("دوست داشتن", False)]


@pytest.mark.parametrize(
    "text",
    [
        "من دوست زیاد دارم",  # I have many friends
        "دوستم موبایل دارد",
        "او یک دوست است. دارم می\u200cروم",  # A full stop in between
        "یک دوست\nدارم می\u200cروم",  # Two lines
        "یک شخصیت دوست داشتنی",  # Lovable
        "دوست من",
    ],
)
def test_a_friend_is_not_love(text: str):
    assert find(text) == []


@pytest.mark.parametrize(
    "text", ["دو دقیقه صبر کن", "باید صبر می کردیم", "صبر خواهیم کرد", "کمی صبر کنید تا خنک شود"]
)
def test_to_wait_is_taken_out(text: str):
    assert [(phrase, counts) for phrase, _, counts in find(text)] == [("صبر کردن", False)]


@pytest.mark.parametrize("text", ["با صبر و حوصله کار کرد", "صبر ایوب", "صبر او را دیدم"])
def test_patience_stays(text: str):
    assert find(text) == []


@pytest.mark.parametrize(
    "text", ["دلم گرفته", "دلم خیلی گرفته است", "دلم از همه گرفته", "باز دلش می\u200cگیرد"]
)
def test_a_heart_that_is_sad(text: str):
    assert [(phrase, counts) for phrase, _, counts in find(text)] == [("دلم گرفته", True)]


@pytest.mark.parametrize(
    "text",
    [
        "دلم بهانه می\u200cگیرد",
        "کینه او را به دلش گرفت",  # To hold a grudge
        "دلم بوی یار می گیرد",
        "دل گرفت",
        "دلم از",
    ],
)
def test_other_things_a_heart_does(text: str):
    assert find(text) == []


@pytest.mark.parametrize(
    ("text", "phrase"),
    [
        ("او خیلی خوش شانس بود", "خوش شانس"),
        ("او خیلی خوش\u200cشانس بود", "خوش شانس"),  # One word after `clean`
        ("از بدشانسی ما", "بد شانس"),
    ],
)
def test_lucky_and_unlucky(text: str, phrase: str):
    assert [(name, counts) for name, _, counts in find(text)] == [(phrase, True)]


def test_a_verb_is_never_one_word():
    """«بازی» + «کن» would be «بازیکن», a player. The linguists' labels showed us this mistake."""
    to_wait = next(card for card in CARDS["fa"] if card.phrase == "صبر کردن")
    to_play = replace(to_wait, phrase="بازی کردن", first=frozenset({"بازی"}))

    assert find_phrases("یک بازیکن خوب", "fa", [to_play]) == []
    assert len(find_phrases("کمی بازی کن", "fa", [to_play])) == 1


def test_a_chance_is_not_luck():
    assert find("شانس موفقیت او کم است") == []


def test_english_uses_the_same_cards():
    assert find("I'm afraid of the dark. Don't be afraid to try.", "en") == [
        ("afraid of", "afraid of", True)
    ]


def test_the_place_is_the_number_of_the_word_in_the_clean_text():
    text = "سلام! ۲۰ نفر، تو را دوست دارند."
    (found,) = find_phrases(text, "fa", CARDS["fa"])
    words = clean(text, "fa").split(" ")

    assert words[found.place : found.place + found.length] == ["دوست", "دارند"]


def test_a_passage_we_leave_out_ends_a_phrase():
    text = "تو را دوست xx دارم"
    place = text.index("xx")

    assert find_phrases(text, "fa", CARDS["fa"], [(place, place + 2)]) == []


def test_the_lists_are_in_the_spelling_we_count():
    with open(LISTS / "phrase-forms.csv", encoding="utf-8", newline="") as file:
        rows = [(row["language"], row["word"], row["form"]) for row in csv.DictReader(file)]

    assert len(set(rows)) == len(rows)
    for language, _, form in rows:
        assert clean(form, language) == form
    for language, cards in CARDS.items():
        for card in cards:
            assert card.first and card.second
            assert card.job in ("count", "take out")
            for word in card.first | card.second | card.between | card.not_after | card.about:
                assert clean(word, language) == word
