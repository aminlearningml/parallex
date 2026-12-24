#!/usr/bin/env python3
"""Runs when the Owner sends a message, before Claude reads it (the UserPromptSubmit hook).

If the message uses a word that had two meanings, Claude gets the agreed meaning with it.
It never blocks or changes the message.
"""

import json
import re
import sys

from glossary import confusing_words, repo_root


def main():
    event = json.load(sys.stdin)
    notes = [
        f"- {word}: {meaning}"
        for word, meaning in confusing_words(repo_root(event["cwd"])).items()
        if re.search(rf"\b{re.escape(word)}s?\b", event["prompt"], re.IGNORECASE)
    ]
    if notes:  # Plain text printed here is added to what Claude reads.
        print("Agreed meanings from docs/glossary.md for words in this message:\n" + "\n".join(notes))


if __name__ == "__main__":
    main()
