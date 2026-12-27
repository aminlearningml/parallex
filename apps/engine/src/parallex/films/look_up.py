"""Looks up one word or phrase in film talk: picks lines to read, and says what the answers mean.

A person writes the meaning first, and only then sees the lines. The answer is "seen", "not seen"
or "too few lines to say". It changes no result (ADR-005).
"""

import json
import random
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pyarrow.parquet as pq

from parallex.corpus import Card, find_phrases, find_words
from parallex.evidence import Sentence, write_test_page

PAGE, RECORD = "read-this.html", "look-up.json"
COMMAND = "docker compose -f apps/engine/compose.yaml run --rm engine parallex films"
ANSWER = re.compile(r"(\d+)\s*([yn?])")
SEEN = "seen"
NOT_SEEN = "not seen"
TOO_FEW = "too few lines to say"
MEANS = {
    SEEN: "People in Iranian films also say it this way.",
    NOT_SEEN: "We didn't see it in these lines from films. That doesn't mean people don't say it.",
    TOO_FEW: "We couldn't tell.",
}


@dataclass(frozen=True)
class Asked:
    word: str
    meaning: str  # In the words of the Owner, before they see a line
    forms: frozenset[str] = frozenset()  # Every spelling that counts as the word
    card: Card | None = None  # For a phrase, instead of the forms


class LookUps:
    """Everything that somebody looked up. A word opens once, unless there is a new reason."""

    def __init__(self, films: Path):
        self.films = films
        self.folder = films / "look-ups"

    def of(self, word: str) -> list[Path]:
        """The look-ups of this word, the oldest first."""
        records = [(json.loads(file.read_text("utf-8")), file) for file in self.records()]
        return [file.parent for record, file in records if record["word"] == word]

    def records(self) -> list[Path]:
        return sorted(self.folder.glob(f"*/{RECORD}"))

    def start(self, asked: Asked, again: str | None, lines: int, seed: int, longest: int) -> Path:
        """Picks the lines and makes the page to read. Returns the folder."""
        earlier = self.of(asked.word)
        if earlier and not (again or "").strip():
            raise SystemExit(
                f"You looked up {asked.word} before: {earlier[-1]}\n"
                'To look again, say why: --again "why"'
            )
        # Another try gets other lines, but the same try always gets the same ones.
        chance = random.Random(f"{seed} {asked.word} {len(earlier)}")
        picked, videos = pick_lines(self.films / "lines.parquet", asked, lines, chance)
        record = {
            "word": asked.word,
            "meaning": asked.meaning,
            "forms": sorted(asked.forms),
            "why again": again if earlier else None,
            "asked": datetime.now(UTC).isoformat(timespec="seconds"),
            "videos with the word": videos,
            "lines to read": len(picked),
            "answers": [],
        }
        folder = self.folder / f"{len(self.records()) + 1:03}"
        folder.mkdir(parents=True)
        write_test_page(
            f"{asked.word} in films",
            f"Does the marked word mean this: {asked.meaning}? Choose yes, no or unclear for each "
            "line. If the word is only a part of a combined word, such as شیر in شیر برنج (rice "
            "pudding), choose no. At the end, the page shows the command that saves your answers.",
            picked,
            "fa",
            longest,
            folder / PAGE,
            command=f'{COMMAND} "{asked.word}" --answers "ANSWERS"',
        )
        save(folder, record)
        return folder

    def answer(self, word: str, typed: str, lines: int, needed: int) -> str:
        """Saves the answers and says what they mean.

        A person can make a typing mistake, so answering again is allowed. All answers stay saved.
        """
        if not (earlier := self.of(word)):
            raise SystemExit(f"You didn't look up {word} yet.")
        folder = earlier[-1]
        record = json.loads((folder / RECORD).read_text("utf-8"))
        answers = read_answers(typed, record["lines to read"])
        yes = sum(answer == "y" for answer in answers)
        result = judge(yes, len(answers), lines, needed)
        record["answers"].append({"typed": " ".join(answers), "yes": yes, "result": result})
        save(folder, record)
        return result


def save(folder: Path, record: dict) -> None:
    text = json.dumps(record, indent=2, ensure_ascii=False)
    (folder / RECORD).write_text(text, encoding="utf-8")


def judge(yes: int, read: int, lines: int, needed: int) -> str:
    if yes >= needed:
        return SEEN
    return NOT_SEEN if read >= lines else TOO_FEW


def read_answers(typed: str, lines: int) -> list[str]:
    """Reads "1y 2n 3?". Every line needs one answer, so nobody skips a hard one by accident."""
    found = ANSWER.findall(typed.lower())
    if ANSWER.sub("", typed.lower()).strip(" ,\n"):
        raise SystemExit("Write the answers like this: 1y 2n 3?")
    if sorted(int(number) for number, _ in found) != list(range(1, lines + 1)):
        raise SystemExit(f"The page has {lines} lines. Give each one exactly one answer.")
    return [answer for _, answer in sorted(found, key=lambda one: int(one[0]))]


def pick_lines(
    file: Path, asked: Asked, most: int, chance: random.Random
) -> tuple[list[Sentence], int]:
    """Random lines with the word, each from another video, and how many videos have it."""
    videos = defaultdict(list)
    for row in pq.read_table(file, columns=["video", "text"]).to_pylist():
        videos[row["video"]].append(row["text"])  # They are in order, so we can look around one.
    uses = {}
    for video, said in videos.items():
        if found := [(n, *place) for n, line in enumerate(said) for place in places(line, asked)]:
            uses[video] = found
    picked = chance.sample(sorted(uses), min(most, len(uses)))
    return [show(video, videos[video], *chance.choice(uses[video])) for video in picked], len(uses)


def places(line: str, asked: Asked) -> list[tuple[int, int]]:
    """Where the word stands in a line: its first letter, and the one after its last."""
    words = find_words(line, "fa")
    if asked.card:
        found = find_phrases(line, "fa", [asked.card])
        return [(words[one.place][1], words[one.place + one.length - 1][2]) for one in found]
    return [(start, end) for word, start, end in words if word in asked.forms]


def show(video: str, said: list[str], number: int, start: int, end: int) -> Sentence:
    line = said[number]
    return Sentence(
        word=line[start:end],
        sentence=line,
        before=said[number - 1] if number else "",
        after=said[number + 1] if number + 1 < len(said) else "",
        start=0,
        end=len(line),
        word_start=start,
        word_end=end,
        bridge_start=start,
        bridge_end=end,
        text_id=video,
        site=f"video {video}",
        url="",
        license="",
        corpus_version="",
    )
