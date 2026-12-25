"""Remembers what a person wrote about each gap, and guards the order (RFC-005).

First the reason, then the 10 new sentences, then the counting. Nobody can go back and change the
reason after seeing the new sentences. Otherwise a reason would always fit.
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


class Reading:
    """The gaps of one idea, and what we know about each. Every change is saved at once."""

    def __init__(self, folder: Path):
        self.folder = folder
        self.about = json.loads((folder / FILE).read_text(encoding="utf-8"))

    @classmethod
    def start(cls, folder: Path, about: dict, gaps: list[dict]) -> "Reading":
        """`about` says what the sentences depend on, such as the words of the idea."""
        folder.mkdir(parents=True, exist_ok=True)
        nothing = {"reason": None, "written": None, "counts": []}
        text = json.dumps(about | {"gaps": [gap | nothing for gap in gaps]})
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
        if not 0 <= right <= limits.test:
            raise SystemExit(f"There are {limits.test} new sentences, so {right} can't be right.")
        if not 0 <= bad <= read + limits.test - right:
            raise SystemExit(f"{right} right ones and {bad} bad ones are more than we read.")
        gap["counts"].append({"right": right, "bad": bad, "answer": answer(right, bad, limits)})
        self.save()
        return gap["counts"][-1]["answer"]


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
