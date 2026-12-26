"""Step 3: compares how two languages use their words.

This file is the front door. Other parts of the Engine use only these names.
"""

from parallex.comparison.both_ways import SIMPLE, BothWays, write_gaps
from parallex.comparison.followed import follow
from parallex.comparison.ideas import METHOD, Idea, Ideas
from parallex.comparison.scores import compare
from parallex.comparison.second_source import BOTH, NOT_TESTED, WEB_ONLY, came_back

__all__ = [
    "BOTH",
    "METHOD",
    "NOT_TESTED",
    "SIMPLE",
    "WEB_ONLY",
    "BothWays",
    "Idea",
    "Ideas",
    "came_back",
    "compare",
    "follow",
    "write_gaps",
]
