"""Does the rule for "came back" still work as in its trial? (RFC-010)

We look up the big gaps of practice pairs in Wikipedia. For the same bridge words, we also ask how
often the gap of another pair is there, just by chance. A person reads the two numbers: there is
no limit, and no pass or fail.
"""

import numpy as np

from parallex.comparison import NOT_TESTED, BothWays, Idea, Ideas, came_back
from parallex.evals.big_gaps import LANGUAGES
from parallex.evals.practice import SELF_MATCH, Pair


def try_second_source(
    web: BothWays,
    wikipedia: Ideas,
    pairs: list[Pair],
    came_back_size: float,
    size: float,
    draws: int,
) -> dict:
    """`size` is for the web texts, and `came_back_size` for Wikipedia."""
    ideas = {pair: Idea([[pair[0]]], [[pair[1]]]) for pair in pairs}
    clear = [pair for pair, idea in ideas.items() if not wikipedia.unclear(idea, "en", SELF_MATCH)]
    found, chance = [], []
    for has in LANGUAGES:
        # One row for each clear pair, and one column for each bridge word.
        back = {pair: wikipedia.big_gaps(ideas[pair], has, came_back_size, draws) for pair in clear}
        for pair, idea in ideas.items():
            if web.unclear(idea, has, SELF_MATCH):
                continue
            for place in np.flatnonzero(web.big_gaps(idea, has, size, draws)):
                anchor = web.anchors[place]
                here = came_back(wikipedia, idea, has, anchor, came_back_size, draws, SELF_MATCH)
                found.append(here["label"])
                if here["label"] != NOT_TESTED:
                    place = wikipedia.anchors.index(anchor)
                    chance += [bool(back[other][place]) for other in clear if other != pair]
    return {
        "size": came_back_size,
        "big gaps on the web": len(found),
        "labels": {label: found.count(label) for label in sorted(set(found))},
        "by chance": float(np.mean(chance)) if chance else None,
    }


def table_of_second_source(result: dict) -> list[str]:
    chance = result["by chance"]
    return [
        "## Back in Wikipedia?",
        "",
        f"The {result['big gaps on the web']} big gaps of the practice pairs, looked up in "
        f"Wikipedia. There, {result['size']} is enough. **Everyday words have gaps that come back "
        "too, so this doesn't mean that a gap is special** (RFC-010).",
        "",
        "| Label | Gaps |",
        "| :--- | ---: |",
        *(f"| {label} | {count} |" for label, count in result["labels"].items()),
        "",
        "**By chance,** the same gap is there for another pair: "
        + ("can't tell" if chance is None else f"{chance:.1%}"),
    ]
