"""Every answer of a run in one file, for the dashboard (RFC-007).

Here nothing is marked again: we only write down what the marking decided. So there is one judge.
The format is in contracts/answers.schema.json.
"""

import re
from pathlib import Path

import pyarrow.parquet as pq

from parallex.evals.exam import NEEDED, WORDS
from parallex.evals.practice import ENOUGH_RIGHT, TOP
from parallex.evals.real import EASY_RIGHT, MAIN_PAIRS, MAIN_RIGHT, NOT_FINISHED, PASSED

FORMAT = 1  # Goes up when a change would break the dashboard.
RIGHT, WRONG, NOT_ENOUGH = "right", "wrong", "not enough text"
SAID = {True: "passed", False: "failed", None: "can't tell"}

First = dict[str, list[str]]  # For each English word: the Persian words that came first.


def read_first(scores: Path) -> tuple[First, int]:
    """The best 5 answers for each word, and how many words it could choose from."""
    rows = pq.read_table(scores, columns=["en_word", "fa_word", "score", "rank"]).to_pylist()
    first: dict[str, list[dict]] = {}
    for row in rows:
        first.setdefault(row["en_word"], []).append(row)
    choices = max(len(answers) for answers in first.values())
    # With a tie, words share a place. So we sort by score too.
    best = {
        word: [row["fa_word"] for row in sorted(answers, key=lambda r: (r["rank"], -r["score"]))]
        for word, answers in first.items()
    }
    return {word: answers[:TOP] for word, answers in best.items()}, choices


def practice_answers(result: dict, first: First | None, choices: int | None) -> dict:
    return {
        "format": FORMAT,
        "kind": "practice",
        "result": SAID[False not in result["tests"].values()],
        "expected": {"share": ENOUGH_RIGHT, "right": None},
        "right": result["right"],
        "counted": result["clear pairs"],
        "tests": [
            {"name": name, "result": SAID[passed]} for name, passed in result["tests"].items()
        ],
        "answers": [
            pair_answer(answer, "practice", answer["clear"], first, choices)
            for answer in result["answers"]
        ],
    }


def real_answers(result: dict, first: First | None, choices: int | None) -> dict:
    parts = result["answers"]
    return {
        "format": FORMAT,
        "kind": "real",
        "result": in_words(result["result"]),
        "expected": {"share": MAIN_RIGHT / MAIN_PAIRS, "right": MAIN_RIGHT},
        "right": result["everyday pairs right"],
        "counted": result["everyday pairs that count"],
        "tests": [
            {
                "name": f"Everyday words: at least {MAIN_RIGHT} of {MAIN_PAIRS} right",
                "result": in_words(result["everyday words"]),
            },
            {
                "name": f"Easy ideas: at least {EASY_RIGHT} of {len(parts['easy'])} right",
                "result": in_words(result["easy ideas"]),
            },
        ],
        # The page shows the pair of "also" nowhere: it was tested with one choice more.
        "answers": [
            pair_answer(answer, part, part == "everyday", first, choices)
            for part in ("everyday", "easy", "not used")
            for answer in parts[part]
        ],
    }


def exam_answers(result: dict) -> dict:
    counted = [answer for answer in result["answers"] if not answer["unclear words"]][:WORDS]
    return {
        "format": FORMAT,
        "kind": "exam",
        "result": in_words(result["result"]),
        "expected": {"share": NEEDED / WORDS, "right": NEEDED},
        "right": result["words that earn their place"],
        "counted": result["words that count"],
        "tests": [
            {
                "name": f"At least {NEEDED} of {WORDS} words earn their place",
                "result": in_words(result["result"]),
            }
        ],
        "answers": [
            {
                "part": "several words",
                "asked": answer["one word"],
                "kept": answer["kept"],
                "correct": answer["word"],
                "place": answer["place"],
                "choices": answer["other words"] + 1,
                "needed_place": answer["limit"],
                "first": answer["came first"],
                "mark": mark_of(not answer["unclear words"], answer["right"]),
                "counts": answer in counted,
            }
            for answer in result["answers"]
        ],
    }


def pair_answer(
    answer: dict, part: str, counts: bool, first: First | None, choices: int | None
) -> dict:
    return {
        "part": part,
        "asked": answer["en"],
        "kept": None,
        "correct": answer["fa"],
        "place": answer["place"],
        "choices": choices,
        "needed_place": TOP,
        "first": first[answer["en"]] if first else None,
        "mark": mark_of(answer["clear"], answer["right"]),
        "counts": counts,
    }


def mark_of(clear: bool, right: bool) -> str:
    if not clear:
        return NOT_ENOUGH
    return RIGHT if right else WRONG


def in_words(result: str) -> str:
    if result == NOT_FINISHED:
        return "not finished"
    return "passed" if result == PASSED else "failed"


# --- Runs from before this file existed ---------------------------------------------------------

SHEET_MARKS = {"right": True, "WRONG": False}
PARTS = {
    "Answer Sheet: Practice Run": "practice",
    "Everyday Words": "everyday",
    "Easy Ideas": "easy",
    "Everyday Words That Don't Count (Spare, or Not Enough Text)": "not used",
    "The Words That Count": "exam",
    "Spare Words": "exam",
    "Not Enough Text": "exam",
}


def old_answers(record: dict, sheet: str, scores: Path) -> dict:
    """The same file for an old run. The marks come from its answer sheet, as they were given."""
    parts = read_sheet(sheet)
    result = dict(record["result"])
    if record["kind"] == "exam":
        found = exam_answers(result | {"answers": parts.get("exam", [])})
    else:
        first, choices = read_first(scores) if scores.exists() else (None, None)
        if record["kind"] == "real":
            answers = {part: parts.get(part, []) for part in ("everyday", "easy", "not used")}
            found = real_answers(result | {"answers": answers}, first, choices)
        else:
            answers = parts.get("practice", [])
            found = practice_answers(result | {"answers": answers}, first, choices)
    check_sums(found)
    return found


def check_sums(found: dict) -> None:
    counted = [answer for answer in found["answers"] if answer["counts"]]
    right = sum(answer["mark"] == RIGHT for answer in counted)
    if (right, len(counted)) != (found["right"], found["counted"]):
        raise ValueError(
            f"The answers say {right} of {len(counted)} right, "
            f"but the run says {found['right']} of {found['counted']}."
        )


def read_sheet(sheet: str) -> dict[str, list[dict]]:
    """The rows of an answer sheet, for each part. Every other line is skipped."""
    parts: dict[str, list[dict]] = {}
    title = ""
    for line in sheet.splitlines():
        if line.startswith("#"):
            title = line.strip("# ")
        cells = [
            cell.strip() for cell in line.strip().removeprefix("|").removesuffix("|").split("|")
        ]
        if title not in PARTS or not line.startswith("|"):
            continue
        if row := read_pair_row(cells) or read_exam_row(cells):
            parts.setdefault(PARTS[title], []).append(row)
    return parts


def read_pair_row(cells: list[str]) -> dict | None:
    if len(cells) != 6 or not cells[2].isdecimal():
        return None
    en, fa, place, _, _, mark = cells
    return {
        "en": en,
        "fa": fa,
        "place": int(place),
        "clear": mark in SHEET_MARKS,
        "right": SHEET_MARKS.get(mark, False),
    }


def read_exam_row(cells: list[str]) -> dict | None:
    if len(cells) != 7 or not (place := re.fullmatch(r"(\d+) of (\d+)", cells[3])):
        return None
    one, kept, word, _, limit, first, mark = cells
    return {
        "one word": one,
        "kept": kept,
        "word": word,
        "place": int(place[1]),
        "other words": int(place[2]) - 1,
        "limit": int(limit),
        "came first": [other.strip() for other in first.split(",") if other.strip()],
        "unclear words": [] if mark in SHEET_MARKS else [mark],
        "right": SHEET_MARKS.get(mark, False),
    }
