"""The meanings of a word, from one fixed copy of a dictionary (RFC-012, ADR-009).

It only lists meanings. It is not a corpus: we never count its words or show them as proof.

This file is the front door. Other parts of the Engine use only these names.
"""

from parallex.dictionary.build import build_dictionary, read_dictionary
from parallex.dictionary.copying import Copy, download
from parallex.dictionary.meanings import Meaning, normal_meaning

__all__ = [
    "Copy",
    "Meaning",
    "build_dictionary",
    "download",
    "normal_meaning",
    "read_dictionary",
]
