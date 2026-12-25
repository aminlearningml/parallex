"""Finds real sentences that show why a big gap is there (RFC-005).

This file is the front door. Other parts of the Engine use only these names.
"""

from parallex.evidence.check import write_sentences
from parallex.evidence.page import Gap, write_page, write_test_page
from parallex.evidence.pick import Found, Pair, Sentence, pick_sentences
from parallex.evidence.reading import Limits, Reading, read_sentences

__all__ = [
    "Found",
    "Gap",
    "Limits",
    "Pair",
    "Reading",
    "Sentence",
    "pick_sentences",
    "read_sentences",
    "write_page",
    "write_sentences",
    "write_test_page",
]
