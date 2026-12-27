"""Finds real sentences that show why a big gap is there (RFC-005, RFC-012).

This file is the front door. Other parts of the Engine use only these names.
"""

from parallex.evidence.check import write_sentences
from parallex.evidence.page import Gap, write_page, write_test_page
from parallex.evidence.pick import Found, Pair, Sentence, pick_sentences
from parallex.evidence.picks import (
    ANOTHER_MEANING,
    CANDIDATE,
    NOT_CLEAR,
    Known,
    Rule,
    ask_meanings,
    conclude,
    look_up,
    read_picks,
)
from parallex.evidence.reading import KINDS, Limits, Reading, conclusion, read_sentences

__all__ = [
    "ANOTHER_MEANING",
    "CANDIDATE",
    "Known",
    "NOT_CLEAR",
    "Found",
    "Gap",
    "KINDS",
    "Limits",
    "Pair",
    "Reading",
    "Rule",
    "Sentence",
    "ask_meanings",
    "conclude",
    "conclusion",
    "look_up",
    "pick_sentences",
    "read_picks",
    "read_sentences",
    "write_page",
    "write_sentences",
    "write_test_page",
]
