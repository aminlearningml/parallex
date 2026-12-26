"""The examiner: checks if the Engine finds answers we already know.

It stands outside, and uses the other parts only through their front door.
"""

from parallex.evals.ai_exam import (
    READ,
    Puzzle,
    make_questions,
    mark_reader,
    words_of_reasons,
)
from parallex.evals.answers import (
    exam_answers,
    old_answers,
    practice_answers,
    read_first,
    real_answers,
)
from parallex.evals.big_gaps import judge_big_gaps, ordinary, table_of_big_gaps, try_big_gaps
from parallex.evals.exam import mark_exam, refuse_findings, refuse_seen_words, write_exam_sheet
from parallex.evals.known_reasons import KnownReason, find_known_reasons, pick_known_reasons
from parallex.evals.made_up import (
    judge_made_up_words,
    table_of_made_up_words,
    try_made_up_words,
)
from parallex.evals.practice import (
    SELF_MATCH,
    TOP,
    mark,
    mark_pair,
    refuse_real_run,
    write_answer_sheet,
)
from parallex.evals.real import (
    ALSO_REPORTED,
    mark_real,
    refuse_second_look,
    refuse_without_practice,
    write_real_sheet,
)
from parallex.evals.second_source import table_of_second_source, try_second_source

__all__ = [
    "READ",
    "SELF_MATCH",
    "TOP",
    "ALSO_REPORTED",
    "KnownReason",
    "Puzzle",
    "exam_answers",
    "find_known_reasons",
    "judge_big_gaps",
    "judge_made_up_words",
    "make_questions",
    "words_of_reasons",
    "mark",
    "mark_exam",
    "mark_pair",
    "mark_reader",
    "mark_real",
    "pick_known_reasons",
    "old_answers",
    "ordinary",
    "practice_answers",
    "read_first",
    "real_answers",
    "refuse_findings",
    "refuse_real_run",
    "refuse_second_look",
    "refuse_seen_words",
    "refuse_without_practice",
    "table_of_big_gaps",
    "table_of_made_up_words",
    "table_of_second_source",
    "try_big_gaps",
    "try_made_up_words",
    "try_second_source",
    "write_answer_sheet",
    "write_exam_sheet",
    "write_real_sheet",
]
