"""Step 1: gets texts, cleans them, and keeps their source and license.

This file is the front door. Other parts of the Engine use only these names.
"""

from parallex.corpus.build import build_corpus
from parallex.corpus.clean import clean
from parallex.corpus.fetch import Source, read_blocks

__all__ = ["Source", "build_corpus", "clean", "read_blocks"]
