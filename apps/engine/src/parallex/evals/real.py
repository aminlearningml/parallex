"""The real test: does the Engine find answers we already know?

The rules were agreed before the first run: docs/research/validation-and-claims.md, part A.
It is like a sealed exam. Once we have seen the answers, it is not a fair test any more.
"""

from pathlib import Path

import pyarrow.parquet as pq

from parallex.evals.practice import Pair, count_right, mark_pair, table

MAIN_PAIRS = 50  # The first 50 clear pairs, in the order of the list. The others are spares.
MAIN_RIGHT = 40
EASY_RIGHT = 3  # Of the 5 easy ideas.

ALSO_REPORTED = ("mom", "مامان")  # We show this pair too, but it doesn't count (RFC-001).
FILTER = (
    "The filter for translated texts was checked on 10 texts, and its last version on none "
    "(docs/research/filter-check.md)."
)

PASSED, FAILED, NOT_FINISHED = "passed", "FAILED", "not finished: not enough text"


def refuse_without_practice(texts: dict, code: str, word_lists: str, records: list[dict]) -> dict:
    """A broken Engine must not open an exam or a hard idea. So the same Engine must pass first.

    Returns the newest practice run that passed."""
    for record in reversed(records):
        same = (record["texts"], record["code"], record["word lists"]) == (texts, code, word_lists)
        # A test can also say None: nothing to compare. That is not a failure.
        if (
            record["kind"] == "practice"
            and same
            and record["result"]  # Without it, the run is still going or it broke.
            and False not in record["result"]["tests"].values()
        ):
            return record
    raise SystemExit(
        "Not yet: this Engine has not passed a practice run on these texts. "
        "Run this first: parallex run"
    )


def refuse_second_look(
    records: list[dict], why_again: str | None, kind: str = "real", command: str = "run --real"
) -> int:
    """Says which real run this is. A second one needs a reason, and the reason is written down."""
    before = sum(record["kind"] == kind for record in records)
    if before and not (why_again or "").strip():
        raise SystemExit(
            f"No real run: the exam was already opened ({before} before this). A second look is "
            f'not a fair test any more. If you still need it: parallex {command} --again "why"'
        )
    return before + 1


def mark_real(scores: Path, also_scores: Path, everyday: list[Pair], easy: list[Pair]) -> dict:
    rows = read_scores(scores)
    everyday_answers = [mark_pair(rows, pair) for pair in everyday]
    easy_answers = [mark_pair(rows, pair) for pair in easy]
    main = [answer for answer in everyday_answers if answer["clear"]][:MAIN_PAIRS]
    clear_easy = [answer for answer in easy_answers if answer["clear"]]

    main_right, easy_right = count_right(main), count_right(clear_easy)
    if len(main) < MAIN_PAIRS:
        main_result = NOT_FINISHED
    else:
        main_result = PASSED if main_right >= MAIN_RIGHT else FAILED
    if easy_right >= EASY_RIGHT:
        easy_result = PASSED
    elif easy_right + len(easy) - len(clear_easy) >= EASY_RIGHT:
        easy_result = NOT_FINISHED  # With more text, the unclear ones could still pass.
    else:
        easy_result = FAILED

    results = (main_result, easy_result)
    if FAILED in results:
        whole = FAILED
    else:
        whole = NOT_FINISHED if NOT_FINISHED in results else PASSED
    return {
        "result": whole,
        "everyday words": main_result,
        "everyday pairs that count": len(main),
        "everyday pairs right": main_right,
        "easy ideas": easy_result,
        "easy ideas we see clearly": len(clear_easy),
        "easy ideas right": easy_right,
        "answers": {
            "everyday": main,
            "not used": [answer for answer in everyday_answers if answer not in main],
            "easy": easy_answers,
            "also": [mark_pair(read_scores(also_scores), ALSO_REPORTED)],
        },
    }


def read_scores(file: Path) -> dict[Pair, dict]:
    return {(row["en_word"], row["fa_word"]): row for row in pq.read_table(file).to_pylist()}


def write_real_sheet(
    result: dict, texts: dict, number: int, why_again: str | None, file: Path
) -> None:
    corpora = "; ".join(
        f"{language}: {report['corpus version']} ({report['license']})"
        for language, report in texts.items()
    )
    answers = result["answers"]
    lines = [
        f"# Answer Sheet: Real Run {number}",
        "",
        f"**Result: {result['result']}**",
        "",
        "| Test | Right | Needed | Result |",
        "| :--- | ---: | ---: | :--- |",
        f"| Everyday words | {result['everyday pairs right']} of "
        f"{result['everyday pairs that count']} | {MAIN_RIGHT} of {MAIN_PAIRS} "
        f"| {result['everyday words']} |",
        f"| Easy ideas | {result['easy ideas right']} of {len(answers['easy'])} "
        f"| {EASY_RIGHT} of {len(answers['easy'])} | {result['easy ideas']} |",
        "",
        "- **What a pass means:** the Engine finds known answers in these texts. It says nothing "
        "about how people think.",
        f"- **Texts:** {corpora}. {FILTER}",
    ]
    if number > 1:
        lines.append(f"- **Not the first look.** Why it was opened again: {why_again}")
    for title, part in [
        ("Everyday Words", "everyday"),
        ("Easy Ideas", "easy"),
        ("Reported Only", "also"),
        ("Everyday Words That Don't Count (Spare, or Not Enough Text)", "not used"),
    ]:
        if answers[part]:
            lines += ["", f"## {title}", *table(answers[part])]
    file.write_text("\n".join(lines) + "\n", encoding="utf-8")
