"""What does a word mean in the sentences of a gap? An AI picks, and we count (RFC-012).

A dictionary lists the meanings, and the reader picks a number from the list. It is blind: it sees
one sentence and one marked word. It never sees the idea, the gap or the other word.

The first sentences only suggest what is behind the gap. The new ones test it. The reader doesn't
know which are which, and no person and no AI chooses what to test. So we can ask them all at once.
"""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

from parallex.dictionary import Meaning, normal_meaning
from parallex.evidence.page import first_words, last_words
from parallex.evidence.pick import Sentence

NORMAL = "the normal meaning"  # The one that leads to our word in the other language
NONE = "none of these"
UNTRANSLATED = "a meaning that the dictionary doesn't translate"
UNKNOWN = "not in the dictionary"  # Or no normal meaning there. Then we don't ask.
STRANGE = "no answer"  # Not a number from the list. It agrees with nothing.

LONGEST_MEANING = 220  # Signs. The question is the same as in the small test, so this is too.

ANOTHER_MEANING = "this gap comes from another meaning, so not from our idea"
CANDIDATE = "candidate: these texts really bring the two words together"
NOT_LISTED = "not in the dictionary, so we claim nothing"
NOT_TRANSLATED = "the dictionary doesn't say if this is another meaning, so we claim nothing"
NOT_CLEAR = "no clear reason, so we claim nothing"
CANT_TELL = "can't tell"

NO_CLAIM = {NONE: NOT_LISTED, UNTRANSLATED: NOT_TRANSLATED}


@dataclass(frozen=True)
class Rule:
    read: int  # The first sentences, which only suggest
    test: int  # The new ones
    right: int  # So many of the new ones must show the same


@dataclass(frozen=True)
class Known:
    """What the dictionary says about a word."""

    meanings: list[Meaning]
    normal: frozenset[int]  # The groups that lead to our words in the other language


def look_up(
    dictionary: dict[tuple[str, str], list[Meaning]], language: str, word: str, others: list[str]
) -> Known | None:
    """Nothing when we can't tell: the word is not there, or no meaning leads to our words."""
    meanings = dictionary.get((language, word), [])
    normal = {normal_meaning(meanings, other) for other in others} - {None}
    return Known(meanings, frozenset(normal)) if normal else None


def ask_meanings(
    sentences: list[Sentence],
    language: str,
    words: dict[str, Known | None],
    bridges: list[Known | None],
    longest: int,
    chance: np.random.Generator,
) -> tuple[list[dict], list[dict]]:
    """The questions for the reader, and the key for us. Both have the same ids.

    `words` has every word of the idea in this language, and `bridges` the bridge word of each
    sentence. A gap has one, but a page that we mixed for a test has two. For each sentence we ask
    about both words.
    """
    asked = []
    for number, (one, bridge) in enumerate(zip(sentences, bridges, strict=True)):
        places = {
            "idea": (words[one.word], one.word_start, one.word_end),
            "bridge": (bridge, one.bridge_start, one.bridge_end),
        }
        for role, (known, start, end) in places.items():
            about = {"sentence": number, "role": role}
            if known is None:
                asked.append((None, about | {"shows": None}))
                continue
            order = chance.permutation(len(known.meanings))
            shown = [known.meanings[place] for place in order]
            question = {
                "language": language,
                **cut_around(one.sentence, start - one.start, end - one.start, longest),
                "meanings": [meaning.text[:LONGEST_MEANING] for meaning in shown],
            }
            # What it means for us when the reader picks 0, 1, 2 and so on.
            shows = [NONE, *(name_of(meaning, known) for meaning in shown)]
            asked.append((question, about | {"shows": shows}))
    asked = [asked[place] for place in chance.permutation(len(asked))]
    questions = [{"id": n, **question} for n, (question, _) in enumerate(asked) if question]
    return questions, [{"id": n, **key} for n, (_, key) in enumerate(asked)]


def name_of(meaning: Meaning, known: Known) -> str:
    """Meanings that are one for us get one name: the text of the first.

    A dictionary can split one meaning in two. Only a translation shows that a meaning is really
    another one. Without that we could reject a real gap.
    """
    if meaning.group in known.normal:
        return NORMAL
    same = [one for one in known.meanings if one.group == meaning.group]
    return same[0].text if any(one.leads_to for one in same) else UNTRANSLATED


def cut_around(sentence: str, start: int, end: int, longest: int) -> dict:
    """The word as it is written, and where. Of a long sentence, only the part around it."""
    before, word, after = sentence[:start], sentence[start:end], sentence[end:]
    if len(sentence.split()) > longest:
        before, after = last_words(before, longest // 2), first_words(after, longest // 2)
    return {"word": word, "sentence": before + word + after, "place": len(before)}


def read_picks(key: list[dict], said: Iterable[dict]) -> dict[int, int | None]:
    """What the reader picked for each question. An answer can't change, and none may be missing."""
    asked = {one["id"] for one in key if one["shows"]}
    picks: dict[int, int | None] = {}
    for line in said:
        if line["id"] in picks:
            raise SystemExit(f"Question {line['id']} has two answers, and only one can count.")
        picks[line["id"]] = line["answer"]
    if unknown := set(picks) - asked:
        raise SystemExit(f"These answers belong to no question: {sorted(unknown)[:5]}")
    if missing := asked - set(picks):
        raise SystemExit(f"The reader is not done: {len(missing)} questions to go.")
    return picks


def conclude(key: list[dict], picks: dict[int, int | None], rule: Rule) -> dict:
    """What we may say about the gap, and how we got there."""
    shown: dict[int, dict[str, str]] = {}
    for one in key:
        shown.setdefault(one["sentence"], {})[one["role"]] = meaning_of(one, picks)
    sentences = [shown[number] for number in sorted(shown)]
    first, new = sentences[: rule.read], sentences[rule.read : rule.read + rule.test]
    result = {"suggested": None, "shown": None, "of": rule.test, "sentences": sentences}

    # With more of these, the new sentences could never agree. That says nothing about the gap.
    most = rule.test - rule.right
    unknown = [sum(UNKNOWN in one.values() for one in part) for part in (first, new)]
    if len(new) < rule.test or max(unknown) > most:
        return {"answer": CANT_TELL} | result

    suggested = suggest(first)
    if suggested is None:
        return {"answer": NOT_CLEAR} | result
    count = sum(agrees(one, suggested) for one in new)
    result |= {"suggested": suggested, "shown": count}
    if count < rule.right:
        return {"answer": NOT_CLEAR} | result
    for shows in suggested.values():
        if shows in NO_CLAIM:
            return {"answer": NO_CLAIM[shows]} | result
    both_normal = set(suggested.values()) == {NORMAL}
    return {"answer": CANDIDATE if both_normal else ANOTHER_MEANING} | result


def meaning_of(one: dict, picks: dict[int, int | None]) -> str:
    if one["shows"] is None:
        return UNKNOWN
    pick = picks[one["id"]]
    return one["shows"][pick] if pick in range(len(one["shows"])) else STRANGE


def suggest(first: list[dict[str, str]]) -> dict[str, str] | None:
    """What more than half of the first sentences show.

    Another meaning of one word is enough to explain a gap. So we look for that first. We name the
    one that we see most, but all of them count: a dictionary can have the same meaning twice.
    """
    found = []
    for role in ("idea", "bridge"):
        shown = Counter(one[role] for one in first)
        others = Counter({shows: count for shows, count in shown.items() if is_another(shows)})
        no_claim = Counter({shows: count for shows, count in shown.items() if shows in NO_CLAIM})
        for explains, some in ((True, others), (False, no_claim)):
            if some.total() > len(first) / 2:
                found.append((explains, some.total(), {role: some.most_common(1)[0][0]}))
    if found:
        return max(found, key=lambda one: one[:2])[2]  # The first one, when two are the same.
    normal = {"idea": NORMAL, "bridge": NORMAL}
    return normal if sum(agrees(one, normal) for one in first) > len(first) / 2 else None


def is_another(shows: str) -> bool:
    return shows not in (NORMAL, STRANGE, UNKNOWN, *NO_CLAIM)


def agrees(one: dict[str, str], suggested: dict[str, str]) -> bool:
    return all(kind_of(one[role]) == kind_of(shows) for role, shows in suggested.items())


def kind_of(shows: str) -> str:
    """All other meanings count as one, and so do both reasons to claim nothing."""
    if is_another(shows):
        return ANOTHER_MEANING
    return NONE if shows in NO_CLAIM else shows
