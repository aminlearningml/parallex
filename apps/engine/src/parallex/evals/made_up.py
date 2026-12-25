"""The made-up words: does the rule for several words work, when we know the answer? (RFC-003)

We glue two English practice words into one, such as dog + road. We know its Persian words:
سگ and جاده. So most gaps we find there are false. The name to look up is "pseudoword".

Then we plant a real difference: we glue on a third English word, and leave out its Persian word.
"""

import numpy as np

from parallex.comparison import Idea, Ideas
from parallex.evals.practice import Pair

MADE_UP = 300
SIZES = (0.5, 1.0, 1.5)  # How big a gap must be. We have not chosen one yet, so we try three.
STILL_FOUND = 0.8  # The rule may cost at most 1 in 5 of the planted links that one word finds.

# A link is planted when the third pair has it in both languages, and the others hardly do.
STRONG, WEAK = 1.5, 0.5


def try_made_up_words(ideas: Ideas, pairs: list[Pair], seed: int) -> dict:
    """`pairs` are practice pairs that the Engine gets right. Only there we know the answer."""
    if len(pairs) < 3:
        return {"made-up words": 0, "sizes": {}}
    chance = np.random.default_rng(seed)
    names = ("en, one word", "en, the rule", "fa, one word", "fa, the rule")
    left = {(name, size): [] for name in names for size in SIZES}
    found = {(name, size): [] for name in names for size in SIZES}

    for _ in range(MADE_UP):
        one, two, third = (pairs[n] for n in chance.choice(len(pairs), 3, replace=False))
        idea = Idea([[one[0], two[0]]], [[one[1]], [two[1]]])
        alone = [Idea(idea.en, [word]) for word in idea.fa]
        best = max(alone, key=lambda idea: ideas.score(idea, idea.en[0], idea.fa[0]))
        # We hide the same anchors for all of them, so the numbers can be compared.
        use = ideas.usable(idea)
        gaps = {
            "en, one word": [ideas.gaps(best, "en")],
            "en, the rule": [ideas.gaps(idea, "en")],
            "fa, one word": [ideas.gaps(word, "fa") for word in alone],
            "fa, the rule": [ideas.gaps(idea, "fa")],
        }
        # The same, with something extra on one side.
        more_en = [[one[0], two[0], third[0]]]
        extra_en, extra_best = Idea(more_en, idea.fa), Idea(more_en, best.fa)
        extra_fa, extra_alone = Idea(idea.en, [*idea.fa, [third[1]]]), Idea(idea.en, [[third[1]]])
        extra = {
            "en, one word": ideas.gaps(extra_best, "en"),
            "en, the rule": ideas.gaps(extra_en, "en"),
            "fa, one word": ideas.gaps(extra_alone, "fa"),
            "fa, the rule": ideas.gaps(extra_fa, "fa"),
        }
        others = [ideas.strength("en", [w]) for w in idea.en[0]]
        others += [ideas.strength("fa", w) for w in idea.fa]
        planted = ideas.usable(Idea(more_en, extra_fa.fa)) & (np.max(others, axis=0) < WEAK)
        planted &= ideas.strength("en", [third[0]]) > STRONG
        planted &= ideas.strength("fa", [third[1]]) > STRONG

        for size in SIZES:
            for name in names:
                left[name, size].append(np.mean([(gap[use] > size).sum() for gap in gaps[name]]))
                if planted.any():
                    found[name, size].append((extra[name][planted] > size).mean())

    return {
        "made-up words": MADE_UP,
        "sizes": {
            str(size): {
                name: {
                    "false gaps": float(np.mean(left[name, size])),
                    "planted links found": float(np.mean(found[name, size]))
                    if found[name, size]
                    else None,
                }
                for name in names
            }
            for size in SIZES
        },
    }


def judge_made_up_words(result: dict) -> dict[str, bool | None]:
    """The limits of RFC-003. None means: we could not test it."""
    sizes = list(result["sizes"].values())
    fewer = all(
        size[f"{side}, the rule"]["false gaps"] < size[f"{side}, one word"]["false gaps"]
        for size in sizes
        for side in ("en", "fa")
    )
    planted = [
        (size["en, the rule"]["planted links found"], size["en, one word"]["planted links found"])
        for size in sizes
    ]
    can_tell = bool(planted) and all(None not in both for both in planted)
    return {
        "Made-up words: fewer false gaps than with one word": fewer if sizes else None,
        "Made-up words: still finds at least 80% of the planted links": all(
            rule >= STILL_FOUND * one for rule, one in planted
        )
        if can_tell
        else None,
    }


def table_of_made_up_words(result: dict) -> list[str]:
    lines = [
        "## Made-Up Words",
        "",
        f"{result['made-up words']} made-up words, such as dog + road (RFC-003). "
        '"en" means: English has it, and Persian doesn\'t.',
        "",
        "| A gap is at least | Who has it, and how we looked | False gaps per word "
        "| Planted links found |",
        "| ---: | :--- | ---: | ---: |",
    ]
    for size, ways in result["sizes"].items():
        for name, numbers in ways.items():
            found = numbers["planted links found"]
            share = "can't tell" if found is None else f"{found:.0%}"
            lines.append(f"| {size} | {name} | {numbers['false gaps']:.1f} | {share} |")
    return lines
