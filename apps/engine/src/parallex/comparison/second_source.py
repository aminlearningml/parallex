"""Does a big gap from the web texts come back in Wikipedia?

The rule is in docs/research/validation-and-claims.md, part B.

We don't search here. We only look again at a gap that we already found, so its size may be smaller
than on the web. "Came back" means that the gap is real in two kinds of texts. It doesn't mean that
the gap is special: everyday words have gaps that come back too.
"""

from parallex.comparison.ideas import Idea, Ideas

BOTH = "seen in both sources"
WEB_ONLY = "seen only in web texts"
NOT_TESTED = "couldn't test"


def came_back(
    ideas: Ideas,
    idea: Idea,
    has: str,
    anchor: tuple[str, str],
    size: float,
    draws: int,
    self_match: float,
) -> dict:
    """`ideas` are the counts of Wikipedia. `has` is the language that has more of it on the web.

    A gap in the other direction is below 0 here, so it never comes back.
    """
    if ideas.unclear(idea, has, self_match):
        return {"label": NOT_TESTED, "size": None}
    place = ideas.anchors.index(anchor)
    back = ideas.big_gaps(idea, has, size, draws)[place]
    return {
        "label": BOTH if back else WEB_ONLY,
        "size": float(ideas.gaps(idea, has)[place]),
    }
