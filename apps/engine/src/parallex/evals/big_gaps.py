"""Does the rule for big gaps still work? Every practice run looks again. (RFC-004)

- A word against itself: nothing should differ, so there should be almost no big gaps.
- Everyday words: they have big gaps too. We count them, so we know what is ordinary.
- A job we took away: *cabinet* without کابینه. Do we notice that the ministers are missing?

We use only practice words and words from past exams. So a pass shows that the rule still works as
in the trial. It is no proof with new words.
"""

from dataclasses import dataclass

import numpy as np

from parallex.comparison import BothWays, Idea, Ideas
from parallex.evals.made_up import STRONG, WEAK
from parallex.evals.practice import SELF_MATCH, Pair

LANGUAGES = ("en", "fa")
ITSELF = 0.3  # Big gaps per word, when we compare a word with itself. At most this.
EVERYDAY = 1.5  # Big gaps per everyday word, in each direction. At most this.
NOTICED = 24 / 34  # The share of the missing jobs that we must notice.


def try_big_gaps(
    ideas: BothWays, pairs: list[Pair], used: dict[str, Idea], size: float, draws: int
) -> dict:
    """`pairs` are practice pairs that the Engine gets right. `used` are ideas of past exams."""
    everyday_ideas = [Idea([[en]], [[fa]]) for en, fa in pairs]
    # A pair that is unclear with one of the two filters has no answer, so it can't be counted.
    clear = [not ideas.unclear(idea, "en", SELF_MATCH) for idea in everyday_ideas]
    pairs = [pair for pair, is_clear in zip(pairs, clear, strict=True) if is_clear]
    everyday_ideas = [
        idea for idea, is_clear in zip(everyday_ideas, clear, strict=True) if is_clear
    ]
    itself = {
        language: [ideas.big_gaps_with_itself(language, pair[place], size, draws) for pair in pairs]
        for place, language in enumerate(LANGUAGES)
    }
    everyday = count_big_gaps(ideas, everyday_ideas, size, draws)
    one_way = {
        name: count_big_gaps(way, everyday_ideas, size, draws) for name, way in ideas.ways.items()
    }
    jobs = [job for idea in used.values() for job in find_jobs(ideas, idea, size, draws)]
    any_words = len(pairs) > 0
    return {
        "size": size,
        "draws": draws,
        "everyday pairs": len(pairs),
        "a word against itself": {
            language: float(np.mean(counts)) if any_words else None
            for language, counts in itself.items()
        },
        "an everyday pair": {
            has: float(everyday[:, place].mean()) if any_words else None
            for place, has in enumerate(LANGUAGES)
        },
        # Only to show what the second filter changes. No test uses these.
        "an everyday pair, with one filter": {
            name: float(counts.sum(axis=1).mean()) if any_words else None
            for name, counts in one_way.items()
        },
        "everyday pairs with a big gap": float((everyday.sum(axis=1) > 0).mean())
        if any_words
        else None,
        "missing jobs": len(jobs),
        "missing jobs noticed": sum(len(job.noticed) > 0 for job in jobs),
        "ideas": {name: show_idea(ideas, idea, size, draws) for name, idea in used.items()},
    }


def count_big_gaps(
    ideas: BothWays | Ideas, asked: list[Idea], size: float, draws: int
) -> np.ndarray:
    """One row for each idea: how many big gaps English has, and how many Persian has."""
    return np.array(
        [[ideas.big_gaps(idea, has, size, draws).sum() for has in LANGUAGES] for idea in asked]
    ).reshape(-1, 2)


@dataclass(frozen=True)
class Job:
    """What one of the two words does, such as کابینه: the ministers. We took that word away."""

    has: str  # The language that still has this job
    idea: Idea  # Without the word
    gone: str
    noticed: list[int]  # The bridge words of the job with a big gap now, the biggest first
    others: list[int]  # Its other bridge words, in the same order


def find_jobs(ideas: BothWays, idea: Idea, size: float, draws: int) -> list[Job]:
    """We take away one of the two words. Does a bridge word of its job get a big gap?

    Some jobs have no clear bridge word. No limit can notice those, so we leave them out.
    """
    one, two = ("en", "fa") if len(idea.en) == 1 else ("fa", "en")
    if ideas.unclear(idea, one, SELF_MATCH):
        return []
    found = []
    words = idea.words(two)
    for gone, kept in zip(words, reversed(words), strict=True):
        cut = Idea(idea.en, [kept]) if one == "en" else Idea([kept], idea.fa)
        # We hide the word we took away too. Its own anchor would make this too easy.
        job = ideas.usable(idea) & (ideas.strength(two, gone) > STRONG)
        job &= ideas.strength(two, kept) < WEAK
        job &= ideas.strength(one, idea.words(one)[0]) > WEAK
        if job.any():
            gaps = ideas.gaps(cut, one)
            big = ideas.big_gaps(cut, one, size, draws)
            noticed, others = (
                sorted(map(int, np.flatnonzero(places)), key=lambda n: -gaps[n])
                for places in (big & job, ~big & job)
            )
            found.append(Job(one, cut, " + ".join(gone), noticed, others))
    return found


def show_idea(ideas: BothWays, idea: Idea, size: float, draws: int) -> dict:
    """The bridge words with a big gap, the biggest first. None means: we can't tell."""
    shown = {}
    for place, has in enumerate(LANGUAGES):
        if ideas.unclear(idea, has, SELF_MATCH):
            shown[has] = None
            continue
        gaps, big = ideas.gaps(idea, has), ideas.big_gaps(idea, has, size, draws)
        order = sorted(np.flatnonzero(big), key=lambda n: -gaps[n])
        shown[has] = [ideas.anchors[n][place] for n in order]
    return shown


def judge_big_gaps(result: dict) -> dict[str, bool | None]:
    """The limits of RFC-004. None means: we could not test it."""
    jobs = result["missing jobs"]
    return {
        "Big gaps: almost none when a word meets itself": at_most(
            result["a word against itself"], ITSELF
        ),
        "Big gaps: few enough in everyday words": at_most(result["an everyday pair"], EVERYDAY),
        "Big gaps: notices most jobs that we took away": result["missing jobs noticed"]
        >= NOTICED * jobs
        if jobs
        else None,
    }


def at_most(numbers: dict[str, float | None], limit: float) -> bool | None:
    if None in numbers.values():
        return None
    return all(number <= limit for number in numbers.values())


def table_of_big_gaps(result: dict) -> list[str]:
    itself, everyday = result["a word against itself"], result["an everyday pair"]
    one_way = result["an everyday pair, with one filter"]
    lines = [
        "## Big Gaps",
        "",
        f"A gap is big when it is {result['size']} or more, and still there when we draw the "
        f"websites again ({result['draws']} times). Both filters must show it (RFC-002). "
        "**A big gap is a place to look, not a "
        "difference** (RFC-004).",
        "",
        "| Big gaps, on average | English has it | Persian has it |",
        "| :--- | ---: | ---: |",
        f"| An everyday pair ({result['everyday pairs']} pairs) "
        f"| {number(everyday['en'])} | {number(everyday['fa'])} |",
        "",
        f"With only one filter, an everyday pair would have {number(one_way['strict'])} (strict) "
        f"or {number(one_way['simple'])} (simple) big gaps, in both directions together.",
        "",
        "When we compare a word with itself, it is "
        f"{number(itself['en'], 2)} for an English word and "
        f"{number(itself['fa'], 2)} for a Persian word.",
        "",
        f"**Missing jobs noticed:** {result['missing jobs noticed']} of {result['missing jobs']}",
    ]
    if not result["ideas"]:
        return lines
    lines += [
        "",
        "### Ideas From Past Exams",
        "We expect few big gaps here. Some of these words have a third job that no word on our "
        "list covers, and that makes more of them (RFC-003).",
        "",
        "| Idea | Big gaps | English has it | Persian has it |",
        "| :--- | ---: | :--- | :--- |",
        f"| **An everyday pair, for comparison** | **{ordinary(result)}** | | |",
    ]
    for name, shown in result["ideas"].items():
        cells = ["can't tell" if words is None else ", ".join(words) for words in shown.values()]
        count = "can't tell" if None in shown.values() else sum(map(len, shown.values()))
        lines.append(f"| {name} | {count} | {' | '.join(cells)} |")
    return lines


def ordinary(result: dict) -> str:
    """How many big gaps an everyday pair has, in both directions together."""
    everyday = result["an everyday pair"].values()
    return number(None if None in everyday else sum(everyday))


def number(value: float | None, digits: int = 1) -> str:
    return "can't tell" if value is None else f"{value:.{digits}f}"
