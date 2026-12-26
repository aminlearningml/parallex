"""Step 1: gets texts, cleans them, and keeps their source and license.

This file is the front door. Other parts of the Engine use only these names.
"""

from parallex.corpus.arabic import arabic_finder
from parallex.corpus.build import build_corpus
from parallex.corpus.clean import clean, find_words
from parallex.corpus.fetch import Source, read_all_blocks, read_blocks
from parallex.corpus.looks import mark_native
from parallex.corpus.origin import Sign, find_signs
from parallex.corpus.personal import Personal, pick_personal
from parallex.corpus.phrase_places import mark_phrases
from parallex.corpus.phrases import Card, Found, find_phrases, read_cards
from parallex.corpus.topics import leave_out_topics
from parallex.corpus.wikipedia import mark_articles

__all__ = [
    "Card",
    "Found",
    "Personal",
    "Sign",
    "Source",
    "arabic_finder",
    "build_corpus",
    "clean",
    "find_phrases",
    "find_signs",
    "find_words",
    "leave_out_topics",
    "mark_articles",
    "mark_native",
    "mark_phrases",
    "pick_personal",
    "read_all_blocks",
    "read_blocks",
    "read_cards",
]
