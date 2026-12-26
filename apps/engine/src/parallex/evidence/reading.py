"""Remembers what a person wrote about each gap, and guards the order (RFC-005).

First the reason, then the 10 new sentences, then the counting. Nobody can go back and change the
reason after seeing the new sentences. Otherwise a reason would always fit.

Then the question: can the other language say it with another word? Those words are written down
before we count again. Only a clear reason that survives this can become a difference.
"""

import json
from dataclasses import dataclass, fields
from datetime import UTC, datetime
from pathlib import Path

import pyarrow.parquet as pq

from parallex.evidence.pick import Found, Pair, Sentence

FILE = "reading.json"


@dataclass(frozen=True)
class Limits:
    test: int  # New sentences to test the reason on
    right: int  # So many of them must show the reason
    bad: int  # With so many bad ones in everything we read, we claim nothing


# What a clear reason can be, and what we say about it.
KINDS = {
    "use": "a difference, in these texts",
    "expression": "a name or fixed expression, so not a difference",
    "meaning": "another meaning of the word, so not a difference about this idea",
}


class Reading:
    """The gaps of one idea, and what we know about each. Every change is saved at once."""

    def __init__(self, folder: Path):
        self.folder = folder
        self.about = json.loads((folder / FILE).read_text(encoding="utf-8"))

    @classmethod
    def start(cls, folder: Path, about: dict, gaps: list[dict]) -> "Reading":
        """`about` says what the sentences depend on, such as the words of the idea."""
        folder.mkdir(parents=True, exist_ok=True)
        nothing = {
            "reason": None,
            "written": None,
            "counts": [],
            "other words": None,  # An empty list means: a person said that there are none.
            "counted again": None,
            "kind": None,
        }
        text = json.dumps(about | {"new words": {}, "gaps": [gap | nothing for gap in gaps]})
        (folder / FILE).write_text(text, encoding="utf-8")
        reading = cls(folder)
        reading.save()
        return reading

    def save(self) -> None:
        text = json.dumps(self.about, indent=2, ensure_ascii=False)
        (self.folder / FILE).write_text(text, encoding="utf-8")

    def gap(self, number: int) -> dict:
        """The gap with this number on the page, from 1."""
        gaps = self.about["gaps"]
        if not 1 <= number <= len(gaps):
            raise SystemExit(f"There is no gap {number}. The page has 1 to {len(gaps)}.")
        gap = gaps[number - 1]
        if not gap["enough sentences"]:
            raise SystemExit(f"Gap {number} has not enough sentences, so we claim nothing.")
        return gap

    def write_reason(self, number: int, reason: str) -> None:
        gap = self.gap(number)
        if not reason.strip():
            raise SystemExit("Write the reason in one line first.")
        if gap["reason"]:
            raise SystemExit(
                f"Gap {number} already has a reason: {gap['reason']}\n"
                "It can't change, because the new sentences are open now."
            )
        gap["reason"] = reason.strip()
        gap["written"] = datetime.now(UTC).isoformat(timespec="seconds")
        self.save()

    def count(self, number: int, right: int, bad: int, read: int, limits: Limits) -> str:
        """Saves the counts and says what they mean. `read` is how many we read before the reason.

        A person can make a typing mistake, so counting again is allowed. All counts stay saved.
        """
        gap = self.gap(number)
        if not gap["reason"]:
            raise SystemExit(f"Gap {number} has no reason yet. Write it down before you count.")
        if gap["other words"] is not None:
            raise SystemExit(f"Gap {number} is already past this step, so the count can't change.")
        if not 0 <= right <= limits.test:
            raise SystemExit(f"There are {limits.test} new sentences, so {right} can't be right.")
        if not 0 <= bad <= read + limits.test - right:
            raise SystemExit(f"{right} right ones and {bad} bad ones are more than we read.")
        gap["counts"].append({"right": right, "bad": bad, "answer": answer(right, bad, limits)})
        self.save()
        return gap["counts"][-1]["answer"]

    def clear_gap(self, number: int) -> dict:
        gap = self.gap(number)
        if not gap["counts"] or gap["counts"][-1]["answer"] != "clear reason":
            raise SystemExit(f"Gap {number} has no clear reason, so there is nothing more to ask.")
        return gap

    def write_other_words(self, number: int, words: list[str]) -> list[str]:
        """Saves how else the other language can say it. Returns the words to check now."""
        gap = self.clear_gap(number)
        if gap["other words"] is not None:
            said = ", ".join(gap["other words"]) or "none"
            raise SystemExit(f"Gap {number} already has an answer: {said}")
        lacks = "fa" if gap["has"] == "en" else "en"
        if known := set(words) & set(self.about["words"][lacks]):
            raise SystemExit(f"Already a word of this idea: {', '.join(sorted(known))}")
        gap["other words"] = list(dict.fromkeys(words))
        new = self.about["new words"]
        unchecked = [word for word in gap["other words"] if word not in new]
        new |= {word: {"language": lacks, "right": None, "belongs": None} for word in unchecked}
        self.save()
        return unchecked

    def judge_word(self, word: str, right: int, of: int, needed: int) -> bool:
        """Does the word mean the idea often enough? The rule of the exam words (RFC-003)."""
        if word not in self.about["new words"]:
            raise SystemExit(f"Nobody named {word} yet. Name it first: parallex words")
        new = self.about["new words"][word]
        if not 0 <= right <= of:
            raise SystemExit(f"There are {of} sentences, so {right} can't be right.")
        if any(gap["counted again"] for gap in self.about["gaps"]) and new["belongs"] is not None:
            # Otherwise we could drop a word because we don't like the new number.
            raise SystemExit(f"We counted again with this answer for {word}, so it can't change.")
        new |= {"right": right, "belongs": right >= needed}
        self.save()
        return new["belongs"]

    def new_words(self, language: str) -> list[str]:
        """The new words that belong to the idea."""
        return [
            word
            for word, new in self.about["new words"].items()
            if new["language"] == language and new["belongs"]
        ]

    def ready_to_count(self) -> list[dict]:
        """The gaps with an answer about other words. The others must not see a new number yet.

        Nothing is ready while a word is not checked.
        """
        if any(new["belongs"] is None for new in self.about["new words"].values()):
            return []
        return [gap for gap in self.about["gaps"] if gap["other words"] is not None]

    def choose_kind(self, number: int, kind: str) -> str:
        """Saves what kind of reason it is, and says what we may claim."""
        gap = self.clear_gap(number)
        if gap["other words"] is None:
            raise SystemExit("First: can the other language say it with another word?")
        if gap["counted again"] is None:
            raise SystemExit("First check the new words, so that we can count again.")
        if gap.get("second source") and gap["kind"] != kind:
            # Otherwise we could choose the kind that fits what Wikipedia says (RFC-010).
            raise SystemExit(f"We looked in Wikipedia already, so the kind stays: {gap['kind']}")
        gap["kind"] = kind
        self.save()
        return conclusion(gap)

    def look_again(self, number: int, found: dict) -> None:
        """Saves what the second source says. Only after the kind is chosen."""
        gap = self.clear_gap(number)
        if not gap["kind"]:
            raise SystemExit("First choose the kind of the reason.")
        gap["second source"] = found
        self.save()


def conclusion(gap: dict) -> str:
    """What we may say about a gap with a clear reason."""
    if again := gap["counted again"]:
        if again["big"] is None:
            return "we can't tell anymore, so we claim nothing"
        if not again["big"]:
            return "we had missed a word, so not a difference"
    return KINDS[gap["kind"]] if gap["kind"] else "not decided yet"


def answer(right: int, bad: int, limits: Limits) -> str:
    if bad >= limits.bad:
        return "too many bad sentences"
    return "clear reason" if right >= limits.right else "no clear reason"


def read_sentences(file: Path, pair: Pair) -> Found:
    """The sentences that `write_sentences` saved for this pair, in their random order."""
    names = [field.name for field in fields(Sentence)]
    rows = [
        row
        for row in pq.read_table(file).to_pylist()
        if (tuple(row["words"]), row["bridge"]) == (pair.words, pair.bridge)
    ]
    rows.sort(key=lambda row: row["place"])
    return Found(sentences=[Sentence(**{name: row[name] for name in names}) for row in rows])
