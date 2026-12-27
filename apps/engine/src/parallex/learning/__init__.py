"""Step 2: learns which words stand near each other in one language.

This file is the front door. Other parts of the Engine use only these names.
"""

from parallex.learning.count import WINDOW, count_common, count_neighbors
from parallex.learning.places import find_places, quote

__all__ = ["WINDOW", "count_common", "count_neighbors", "find_places", "quote"]
