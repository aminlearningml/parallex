#!/usr/bin/env python3
"""Runs after a long conversation was shortened (the SessionStart hook, "compact").

Shortening can drop what Claude read in the glossary, so this gives the agreed meanings back.
"""

import json
import sys

from glossary import confusing_words, repo_root


def main():
    event = json.load(sys.stdin)
    words = confusing_words(repo_root(event["cwd"]))
    if words:  # Plain text printed here is added to what Claude reads.
        print("Agreed meanings from docs/glossary.md. Read that file again before you change an ADR, an RFC or the roadmap.")
        print("\n".join(f"- {word}: {meaning}" for word, meaning in words.items()))


if __name__ == "__main__":
    main()
