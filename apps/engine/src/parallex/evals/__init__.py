"""The examiner: checks if the Engine finds answers we already know.

It stands outside, and uses the other parts only through their front door.
"""

from parallex.evals.practice import mark, refuse_real_run, write_answer_sheet

__all__ = ["mark", "refuse_real_run", "write_answer_sheet"]
