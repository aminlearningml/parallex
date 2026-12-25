"""Marks a practice run. The limits were agreed before the first run (RFC-001)."""

from pathlib import Path

import pyarrow.parquet as pq

SELF_MATCH = 0.4  # Under this, the answer is "not enough text".
TOP = 5  # An answer is right when the correct word is in the top 5.
ENOUGH_RIGHT = 0.80
TOO_MANY_WRONG = 0.10

Pair = tuple[str, str]


def refuse_real_run(origins: dict[str, str]) -> None:
    """The words of the real test may only meet texts that are checked for translations."""
    for language, origin in origins.items():
        if origin != "native":
            raise SystemExit(
                f"No real run: the origin of the {language} texts is '{origin}', not 'native'. "
                "They must be checked for translations first (ADR-001)."
            )


def mark(scores: Path, pairs: list[Pair]) -> dict:
    """Gives every pair a mark, and the whole run a result."""
    rows = {(row["en_word"], row["fa_word"]): row for row in pq.read_table(scores).to_pylist()}
    answers = [mark_pair(rows, pair) for pair in pairs]
    clear = [answer for answer in answers if answer["clear"]]
    unclear = [answer for answer in answers if not answer["clear"]]
    share, share_unclear = share_right(clear), share_right(unclear)

    # The control: we give each word the answer of another word, in every possible way.
    # If these come out as "right" too, then our marking is broken.
    mixed_up = [
        mark_pair(rows, (one["en"], other["fa"]))
        for one in clear
        for other in clear
        if one != other
    ]
    share_mixed_up = share_right(mixed_up)

    return {
        "answers": answers,
        "limits": {"self-match": SELF_MATCH, "right in the top": TOP},
        "pairs": len(pairs),
        "clear pairs": len(clear),
        "right": count_right(clear),
        "share right": share,
        "unclear pairs": len(unclear),
        "right but unclear": count_right(unclear),
        "share right, mixed up": share_mixed_up,
        "tests": {
            "Practice pairs: at least 80% right": share is not None and share >= ENOUGH_RIGHT,
            "Mixed-up pairs: at most 10% right": share_mixed_up is not None
            and share_mixed_up <= TOO_MANY_WRONG,
            # With no unclear pairs there is nothing to compare, so we can't say it passed.
            "Clear pairs are right more often than unclear ones": None
            if share is None or share_unclear is None
            else share > share_unclear,
        },
    }


def mark_pair(rows: dict[Pair, dict], pair: Pair) -> dict:
    row = rows[pair]
    seen = min(row["self_match_en"], row["self_match_fa"])
    return {
        "en": pair[0],
        "fa": pair[1],
        "place": row["rank"],
        "score": row["score"],
        "self_match": seen,
        "clear": seen >= SELF_MATCH,
        "right": row["rank"] <= TOP,
    }


def count_right(answers: list[dict]) -> int:
    return sum(answer["right"] for answer in answers)


def share_right(answers: list[dict]) -> float | None:
    return count_right(answers) / len(answers) if answers else None


def write_answer_sheet(
    result: dict, origins: dict[str, str], file: Path, more: list[str] | None = None
) -> None:
    said = {True: "passed", False: "FAILED", None: "can't tell"}
    texts = ", ".join(f"{language}: {origin}" for language, origin in origins.items())
    lines = [
        "# Answer Sheet: Practice Run",
        "",
        f"> **Practice run. Not a result, and not for publishing.** Origin of the texts: {texts}.",
        "",
        "| Test | Result |",
        "| :--- | :--- |",
        *(f"| {test} | {said[passed]} |" for test, passed in result["tests"].items()),
        "",
        f"- **Clear pairs:** {result['right']} of {result['clear pairs']} right",
        f"- **Not enough text:** {result['unclear pairs']} pairs "
        f"({result['right but unclear']} of them were right)",
        "",
        *table(result["answers"]),
    ]
    if more:
        lines += ["", *more]
    file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def table(answers: list[dict]) -> list[str]:
    """Mistakes first, because we learn most from them."""
    lines = [
        "| English | Persian | Place | Score | Self-match | Mark |",
        "| :--- | :--- | ---: | ---: | ---: | :--- |",
    ]
    for answer in sorted(answers, key=lambda a: (not a["clear"], a["right"], a["en"])):
        verdict = "right" if answer["right"] else "WRONG"
        lines.append(
            f"| {answer['en']} | {answer['fa']} | {answer['place']} | {answer['score']:.2f} "
            f"| {answer['self_match']:.2f} | {verdict if answer['clear'] else 'not enough text'} |"
        )
    return lines
