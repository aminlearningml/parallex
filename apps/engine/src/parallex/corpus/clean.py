"""Turns a text into plain words, so that every word has one spelling (ADR-002).

This version is only for counting. We always keep the original text next to it.
"""

import re
from collections.abc import Iterable
from functools import cache

# Letters that look the same to a reader, but not to a computer.
ONE_FORM = str.maketrans(
    {
        "ي": "ی",  # Arabic yeh
        "ى": "ی",  # Arabic alef maksura
        "ك": "ک",  # Arabic kaf
        "ة": "ه",
        "ۀ": "ه",
        "أ": "ا",
        "إ": "ا",
        "ؤ": "و",
        "\u200c": None,  # The half-space: می‌کند becomes میکند
        "ـ": None,  # The line that only makes a word longer: ســلام
    }
)
VOWEL_SIGNS = re.compile("[\u064b-\u0652]")  # The small signs above and below: گَرم
WORD = {
    "fa": re.compile("[آابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهیءئ]+"),
    "en": re.compile("[a-z]+"),
}
LONGEST = 20_000  # Letters we use of one text, so a whole book can't count as one page.


def clean(text: str, language: str) -> str:
    """The words of a text with one space between them. Numbers and signs are gone."""
    if language == "fa":
        text = VOWEL_SIGNS.sub("", text.translate(ONE_FORM))
    else:
        text = text.lower()
    return " ".join(WORD[language].findall(text[:LONGEST]))


def find_words(
    text: str, language: str, left_out: Iterable[tuple[int, int]] = ()
) -> list[tuple[str, int, int]]:
    """The same words as `clean`, each with the place in the original where it starts and ends.

    `left_out` are the passages that we don't count, such as Arabic in a Persian text.
    """
    letters, places = [], []

    def add(start: int, end: int) -> None:
        for place in range(start, end):
            # One letter can become nothing (the half-space), or two (a Turkish İ in small letters).
            for letter in one_form(text[place], language):
                letters.append(letter)
                places.append(place)

    after = 0
    for start, end in left_out:
        add(after, start)
        letters.append("\n")  # As in `leave_out`: words on both sides stay apart.
        places.append(start)
        after = end
    add(after, len(text))
    words = WORD[language].finditer("".join(letters[:LONGEST]))
    return [(word[0], places[word.start()], places[word.end() - 1] + 1) for word in words]


@cache  # A language has few letters, and they come back all the time.
def one_form(letter: str, language: str) -> str:
    if language == "fa":
        return VOWEL_SIGNS.sub("", letter.translate(ONE_FORM))
    return letter.lower()
