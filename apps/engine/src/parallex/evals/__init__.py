"""The examiner: checks if the Engine finds answers we already know.

It stands outside, and uses the other parts only through their front door.
"""

from parallex.evals.practice import mark, refuse_real_run, write_answer_sheet
from parallex.evals.real import (
    ALSO_REPORTED,
    mark_real,
    refuse_second_look,
    refuse_without_practice,
    write_real_sheet,
)

__all__ = [
    "ALSO_REPORTED",
    "mark",
    "mark_real",
    "refuse_real_run",
    "refuse_second_look",
    "refuse_without_practice",
    "write_answer_sheet",
    "write_real_sheet",
]
