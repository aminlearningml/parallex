"""Turns a text into plain words, so that every word has one spelling (ADR-002).

This version is only for counting. We always keep the original text next to it.
"""

import re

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
