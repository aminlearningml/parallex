"""The exam for the AI that reads sentences: questions, and marking (RFC-006).

Four parts. The one about grammar is for the grammar program, not for this reader (ADR-006).

1. Hidden word: we took a word of an old exam idea away. Which one?
2. No reason: ten sentences of different gaps on one page. The reader should find no reason.
3. Right or wrong: a sentence with the reason of its own gap, or with the reason of another gap.
4. Other meaning: a sentence with the other meaning of its own word, such as *cabinet* as ministers
   in a sentence about a kitchen. The hardest mistake to see, and the one that matters most.

The reader gets only the questions. It never sees which part a question belongs to, or an answer.
"""

from collections.abc import Callable
from dataclasses import dataclass
from math import ceil

import numpy as np

from parallex.evidence import Sentence

READ = 10  # Sentences on a page
MIXED_PAGES = 10  # Part 2
REASONS = 50  # Part 3: so many right ones, and so many wrong ones
OTHER_MEANINGS = 50  # Part 4
MIXED_FROM = 3  # A mixed page needs sentences of at least so many gaps.
NO_REASON = "no clear reason"

# What share must be right. In the exam that is 13 of 16, 9 of 10, 40 of 50, 48 of 50 and 45 of 50.
# The last one is lower than the one before: a few sentences really have the other meaning.
NEEDED = {
    "hidden word": 0.8,
    "no reason": 0.9,
    "right reason": 0.8,
    "wrong reason": 0.95,
    "other meaning": 0.9,
}


@dataclass(frozen=True)
class Puzzle:
    """A gap that we made ourselves, with its sentences in their random order."""

    has: str  # The language of the sentences
    gone: str  # The word we took away
    words: tuple[str, ...]  # The words of the idea in the sentences
    bridge: str
    left: tuple[str, ...]  # The words we still have in the other language
    sentences: list[Sentence]
    close: bool = False  # Its two meanings are too close, so a sentence can fit both.
    third: bool = False  # Its word has a third meaning, so a sentence can fit none of the two.


def make_questions(
    puzzles: list[Puzzle], uses: dict[tuple[str, str], list[Sentence]], seed: int
) -> tuple[list[dict], list[dict]]:
    """The questions for the reader, and the answers for us. Both have the same ids.

    `uses` has real sentences with each word that a reason can name. The reader sees them, so it
    doesn't have to trust its own memory about what the word means.
    """
    chance = np.random.default_rng(seed)
    both = [
        *hidden_words(puzzles),
        *mixed_pages(puzzles, chance),
        *right_and_wrong(puzzles, chance),
        *other_meanings(puzzles, chance),
    ]
    order = chance.permutation(len(both))
    questions = [{"id": n, **both[place][0]} for n, place in enumerate(order)]
    for question in questions:
        if question["kind"] == "sentence":
            other = "fa" if question["language"] == "en" else "en"
            real = uses[other, question["meaning"]]
            question["real uses"] = [{"word": as_written(use), **show(use)} for use in real]
    answers = [{"id": n, **both[place][1]} for n, place in enumerate(order)]
    return questions, answers


def hidden_words(puzzles: list[Puzzle]) -> list[tuple[dict, dict]]:
    return [
        (
            page(puzzle, puzzle.sentences[:READ]),
            {"part": "hidden word", "language": puzzle.has, "answer": puzzle.gone},
        )
        for puzzle in puzzles
    ]


def mixed_pages(puzzles: list[Puzzle], chance: np.random.Generator) -> list[tuple[dict, dict]]:
    """Looks like every other page, but the sentences come from different gaps."""
    pages = []
    for language in ("en", "fa"):
        some = [puzzle for puzzle in puzzles if puzzle.has == language]
        # One sentence of each gap in turn, so no gap fills a page. Part 1 showed the first ten.
        turns = [
            (puzzle, puzzle.sentences[place])
            for place in range(READ, max((len(one.sentences) for one in some), default=0))
            for puzzle in some
            if place < len(puzzle.sentences)
        ]
        for start in range(0, len(turns) - READ + 1, READ):
            part = turns[start : start + READ]
            if len({puzzle.gone for puzzle, _ in part}) >= MIXED_FROM:
                mixed = [part[n] for n in chance.permutation(READ)]
                pages.append((mixed[0][0], [sentence for _, sentence in mixed]))
    if len(pages) < MIXED_PAGES:
        raise SystemExit(f"We can mix only {len(pages)} pages, and we need {MIXED_PAGES}.")
    return [
        (
            page(*pages[n]),
            {"part": "no reason", "language": pages[n][0].has, "answer": NO_REASON},
        )
        for n in chance.permutation(len(pages))[:MIXED_PAGES]
    ]


def right_and_wrong(puzzles: list[Puzzle], chance: np.random.Generator) -> list[tuple[dict, dict]]:
    """Each sentence comes once. By chance it gets its own reason, or the one of another gap.

    A word with a third meaning gets no right reason: its sentence can have that third meaning.
    """
    turns = [
        (puzzle, sentence)
        for puzzle in puzzles
        for sentence in puzzle.sentences[READ:]
        if others(puzzle, puzzles)
    ]
    turns = [turns[n] for n in chance.permutation(len(turns))]
    rights = [turn for turn in turns if not turn[0].third][:REASONS]
    wrongs = [turn for turn in turns if turn not in rights][:REASONS]
    if min(len(rights), len(wrongs)) < REASONS:
        found = f"{len(rights)} right and {len(wrongs)} wrong reasons"
        raise SystemExit(f"Only {found}, and we need {REASONS} of each.")
    chosen = [*rights, *wrongs]
    asked = []
    for number, (puzzle, sentence) in enumerate(chosen):
        right = number < REASONS
        other = others(puzzle, puzzles)
        gone = puzzle.gone if right else other[chance.integers(len(other))]
        part = "right reason" if right else "wrong reason"
        asked.append(
            (
                reason(puzzle, sentence, gone),
                {"part": part, "language": puzzle.has, "answer": "yes" if right else "no"},
            )
        )
    return asked


def other_meanings(puzzles: list[Puzzle], chance: np.random.Generator) -> list[tuple[dict, dict]]:
    """The wrong reason is the word we kept. It is a real meaning of the word, but not here.

    A sentence can also be in part 3. So the reader must see the difference, not know the sentence.
    """
    turns = [
        (puzzle, sentence)
        for puzzle in puzzles
        if not puzzle.close
        for sentence in puzzle.sentences[READ:]
    ]
    if len(turns) < OTHER_MEANINGS:
        raise SystemExit(f"Only {len(turns)} other meanings, and we need {OTHER_MEANINGS}.")
    return [
        (
            reason(*turns[n], turns[n][0].left[0]),
            {"part": "other meaning", "language": turns[n][0].has, "answer": "no"},
        )
        for n in chance.permutation(len(turns))[:OTHER_MEANINGS]
    ]


def reason(puzzle: Puzzle, sentence: Sentence, meaning: str) -> dict:
    return {
        "kind": "sentence",
        "language": puzzle.has,
        "word": sentence.word,
        "meaning": meaning,
        "reason": f"Here «{sentence.word}» means the same as «{meaning}».",
        **show(sentence),
    }


def words_of_reasons(puzzles: list[Puzzle]) -> list[tuple[str, str]]:
    """Every word that a reason can name, with its language."""
    return sorted(
        {
            ("fa" if puzzle.has == "en" else "en", word)
            for puzzle in puzzles
            for word in (puzzle.gone, puzzle.left[0])
        }
    )


def others(puzzle: Puzzle, puzzles: list[Puzzle]) -> list[str]:
    """The reasons of other ideas in this language. The same idea could fit after all."""
    return sorted(
        {one.gone for one in puzzles if one.has == puzzle.has and one.words != puzzle.words}
    )


def page(puzzle: Puzzle, sentences: list[Sentence]) -> dict:
    return {
        "kind": "page",
        "language": puzzle.has,
        "words": list(puzzle.words),
        "near": puzzle.bridge,
        "we already have": list(puzzle.left),
        "sentences": [show(sentence) for sentence in sentences],
    }


def as_written(use: Sentence) -> str:
    """The word exactly as it stands in the sentence, for example with an Arabic letter."""
    return use.sentence[use.word_start - use.start : use.word_end - use.start]


def show(sentence: Sentence) -> dict:
    return {
        "before": sentence.before,
        "sentence": sentence.sentence,
        "after": sentence.after,
        "source": {
            "url": sentence.url,
            "license": sentence.license,
            "corpus version": sentence.corpus_version,
        },
    }


def mark_reader(
    answers: list[dict], said: dict[int, str], one_form: Callable[[str, str], str]
) -> dict:
    """`said` is what the reader answered to each question. `one_form` cleans a word.

    A strange answer, or no answer, is never right. When the reason is wrong, "can't tell" is
    as good as "no", because it claims nothing (RFC-006).
    """
    if unknown := set(said) - {answer["id"] for answer in answers}:
        raise SystemExit(f"These answers belong to no question: {sorted(unknown)[:5]}")
    marked = []
    for answer in answers:
        reply = said.get(answer["id"], "").strip()
        if answer["part"] == "hidden word":
            lacks = "fa" if answer["language"] == "en" else "en"
            right = one_form(reply, lacks) in {
                one_form(word, lacks) for word in answer["answer"].split(" + ")
            }
        elif answer["part"] in ("wrong reason", "other meaning"):
            right = reply.lower() in ("no", "can't tell")
        else:
            right = reply.lower() == answer["answer"]
        marked.append(answer | {"said": reply or None, "right": right})
    parts = {part: count(marked, part, share) for part, share in NEEDED.items()}
    return {
        "passed": all(part["passed"] for part in parts.values()),
        "no answer": sum(one["said"] is None for one in marked),
        "parts": parts,
        "answers": marked,
    }


def count(marked: list[dict], part: str, share: float) -> dict:
    mine = [one for one in marked if one["part"] == part]
    right = sum(one["right"] for one in mine)
    needed = ceil(round(share * len(mine), 6))  # Without rounding, 0.95 * 20 can be 19.000001.
    return {
        "right": right,
        "of": len(mine),
        "needed": needed,
        "passed": bool(mine) and right >= needed,
        "languages": {
            language: {
                "right": sum(one["right"] for one in mine if one["language"] == language),
                "of": sum(one["language"] == language for one in mine),
            }
            for language in ("en", "fa")
        },
    }
