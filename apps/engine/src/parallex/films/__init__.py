"""Film talk, only to look at: do people in films say it this way too? (RFC-011)

It stands apart on purpose. No part that counts, compares or proves may use it: see pyproject.toml.

This file is the front door. Other parts of the Engine use only these names.
"""

from parallex.films.lines import delete_films, keep_lines, read_subtitles
from parallex.films.look_up import MEANS, PAGE, Asked, LookUps

__all__ = [
    "MEANS",
    "PAGE",
    "Asked",
    "LookUps",
    "delete_films",
    "keep_lines",
    "read_subtitles",
]
