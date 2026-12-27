"""Finds the meanings on a page, and says which of them are one meaning for us."""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from parallex.corpus import find_words
from parallex.dictionary.pages import Page
from parallex.dictionary.wiki_text import plain_text, split

ONE_MEANING = re.compile(r"#\s*[^#:*\s]")  # A line with ## is a part of the meaning above it.
LABEL = re.compile(r"\{\{(?:lb|lbl|label|tlb)\|[^{}]*\}\}")
LINK = re.compile(r"\[\[([^\]|#]+)")
# The same as a link: a word in English, or the name of a place in English.
ALSO_A_LINK = re.compile(r"\{\{(?:l|link|m|mention|ll)\|en\|([^{}|]+)|\{\{tcl\|fa\|([^{}|]+)")

# English pages have a table of translations for each meaning. The last kind has doubtful ones.
TABLE = re.compile(r"\{\{(trans-top|trans-top-see|trans-top-also|checktrans-top|ttbc-top)\s*[|}]")
TABLE_ENDS = "{{trans-bottom"
DOUBTFUL = "to be checked"
IN_PERSIAN = re.compile(r"\{\{tt?\+?\|fa(?:-ira|-cls)?\|([^|{}]+)")  # Also Iranian and classical
OWN_PAGE = "/translations"  # A long page can have its tables on a page of their own.

NOT_A_WORD = re.compile(r"^-|-$|[\d+#&/@.*:]")


@dataclass(frozen=True)
class Found:
    """One meaning on a page, before we know the other meanings of the word."""

    language: str
    word: str
    page: str  # So we can name the source of each meaning.
    text: str
    leads_to: frozenset[str]  # Words in the other language


@dataclass(frozen=True)
class Meaning:
    text: str
    page: str
    leads_to: frozenset[str]
    group: int  # Meanings with the same number are one meaning for us.


def find_meanings(page: Page) -> list[Found]:
    title = page.title.removesuffix(OWN_PAGE)
    english = page.text if page.title.endswith(OWN_PAGE) else section(page.text, "English")
    found = []
    for language, meanings in (
        ("fa", list(persian_meanings(section(page.text, "Persian")))),
        ("en", list(english_meanings(english))),
    ):
        # Most pages have nothing for us, so we look at the title last. That saves much time.
        if meanings and (word := word_of(title, language)):
            found += [Found(language, word, page.title, *meaning) for meaning in meanings]
    return found


def section(text: str, language: str) -> str:
    """The part of a page about one language. The page of "man" is about many of them."""
    found = re.search(rf"^==\s*{language}\s*==\s*$(.*?)(?=^==[^=]|\Z)", text, re.M | re.S)
    return found[1] if found else ""


def word_of(title: str, language: str) -> str:
    """The word as we count it. Nothing for a part of a word (un-), or if we would lose a sign.

    Otherwise C++ would become the letter C.
    """
    word = in_one_spelling(title, language)
    letters = sum(sign.isalpha() for sign in title) == sum(sign.isalpha() for sign in word)
    return word if letters and not NOT_A_WORD.search(title) else ""


def persian_meanings(text: str) -> Iterable[tuple[str, frozenset[str]]]:
    """Persian words are explained in English, and the explanation has links to English words."""
    for line in text.splitlines():
        if ONE_MEANING.match(line) and (explained := plain_text(line[1:])):
            line = LABEL.sub("", line)  # A label such as "poetic" is not a meaning.
            links = LINK.findall(line) + [a or b for a, b in ALSO_A_LINK.findall(line)]
            yield explained, words(links, "en")


def english_meanings(text: str) -> Iterable[tuple[str, frozenset[str]]]:
    meaning, translations = None, []
    for line in [*text.splitlines(), TABLE_ENDS]:
        start = TABLE.search(line)
        if (start or TABLE_ENDS in line) and meaning:
            yield meaning, words(translations, "fa")
            meaning = None
        if start:
            meaning, translations = name_of_table(line[start.start() :], start[1]), []
        translations += IN_PERSIAN.findall(line)


def name_of_table(line: str, kind: str) -> str | None:
    """The short text that says which meaning a table is about."""
    if kind in ("checktrans-top", "ttbc-top"):
        return None
    depth = 0
    for place in range(len(line)):  # The name can have templates inside.
        depth += (line.startswith("{{", place)) - (line.startswith("}}", place))
        if line.startswith("}}", place) and line[place + 2 : place + 3] != "}" and depth <= 0:
            line = line[2:place]
            break
    details = [detail for detail in split(line)[1:] if not re.match(r"\s*\w+=", detail)]
    name = plain_text(details[0]) if details else ""
    return name if name and DOUBTFUL not in name.lower() else None


def words(found: Iterable[str], language: str) -> frozenset[str]:
    spelled = (in_one_spelling(plain_text(text), language) for text in found)
    return frozenset(word for word in spelled if word)


def in_one_spelling(text: str, language: str) -> str:
    """As in the texts that we count, so we find our words here."""
    return " ".join(word for word, _, _ in find_words(text, language))


def join(meanings: list[Found]) -> list[Meaning]:
    """Dictionaries split finely. Two meanings are one for us when they lead to the same word.

    The rule is the same for every word. Nobody joins meanings by hand (RFC-012).
    """
    groups = list(range(len(meanings)))
    for later, meaning in enumerate(meanings):
        for earlier in range(later):
            if meaning.leads_to & meanings[earlier].leads_to:
                new, old = sorted((groups[later], groups[earlier]))
                groups = [new if group == old else group for group in groups]
    return [
        Meaning(meaning.text, meaning.page, meaning.leads_to, group)
        for meaning, group in zip(meanings, groups, strict=True)
    ]


def normal_meaning(meanings: list[Meaning], word: str) -> int | None:
    """The group of the meaning that leads to our word in the other language. None: can't tell.

    It is never two groups, because meanings that lead to the same word are one.
    """
    return next((meaning.group for meaning in meanings if word in meaning.leads_to), None)
