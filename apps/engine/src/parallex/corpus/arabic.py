"""Finds the Arabic passages in a Persian text, such as a verse or a prayer.

The two languages share an alphabet and thousands of words, so one word proves little: «کتاب» is
both. But «فی» or «الذی» is almost never Persian, and «است» is never Arabic. So we look for a row
of Arabic words with no Persian between them.
"""

import re
from collections.abc import Callable
from functools import cache

from parallex.corpus.clean import ONE_FORM

# How much one word says. Three Arabic words are enough, also with two words between them that
# could be both, such as «رب» in «الحمد لله رب العالمین».
ARABIC, PERSIAN, BOTH = 4, -8, -1
ENOUGH = 3 * ARABIC + 2 * BOTH

# Arabic phrases that people use in the middle of a Persian sentence, like any Persian word.
EVERYDAY = {"ان شاء الله", "کان لم یکن"}

MARKS = "\u064b-\u065f\u0670\u06d6-\u06ed"  # Vowel signs, and the reading signs of the Quran.
WORD = re.compile(f"[ءآأؤإئابةتثجحخدذرزسشصضطظعغـفقكلمنهوىيٱپچژکگۀی\u200c{MARKS}]+")
NOT_A_LETTER = re.compile(f"[{MARKS}]")
VOWELS = re.compile("[\u064b-\u0650]")
PERSIAN_LETTER = re.compile("[پچژگ]")
THE = re.compile("[وف]?(ال|لل)..+")  # «ال» is Arabic for "the": الکتاب, والکتاب, للکتاب


def arabic_finder(arabic: set[str], persian: set[str]) -> Callable[[str], list[tuple[int, int]]]:
    """Makes a function that says where the Arabic passages of a text start and end."""

    @cache  # Most words come back again and again.
    def weigh(written: str) -> int:
        word = one_form(written)
        if word in persian or PERSIAN_LETTER.search(word):
            return PERSIAN
        # Persian leaves out the vowel signs, or writes one to help the reader. The Quran has all.
        if word in arabic or THE.fullmatch(word) or len(VOWELS.findall(written)) > 1:
            return ARABIC
        return BOTH

    def find(text: str) -> list[tuple[int, int]]:
        words = list(WORD.finditer(text))
        weights = [weigh(word[0]) for word in words]
        passages = []
        for first, last in rows(weights):
            phrase = " ".join(one_form(word[0]) for word in words[first : last + 1])
            if phrase not in EVERYDAY:
                passages.append((words[first].start(), words[last].end()))
        return passages

    return find


def one_form(word: str) -> str:
    return NOT_A_LETTER.sub("", word.replace("ٱ", "ا").translate(ONE_FORM))


def rows(weights: list[int]) -> list[tuple[int, int]]:
    """The first and last place of each row of words that is Arabic enough."""
    found = []
    first = 0
    while first < len(weights):
        total = best = last = 0
        if weights[first] == ARABIC:
            for place in range(first, len(weights)):
                total += weights[place]
                if total > best:
                    best, last = total, place
                if total <= 0 or total <= best - ENOUGH:  # Too much that isn't Arabic.
                    break
        if best >= ENOUGH:
            found.append((first, last))
            first = last
        first += 1
    return found
