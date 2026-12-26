"""Shows how the AI models do that may read sentences for us one day (RFC-006, RFC-007).

A trial outside the Engine asks the models, and saves each answer at once. We only read those files.
We mark the answers here, because the dashboard never marks anything itself. This is practice: the
exam of RFC-006 has other sentences and more parts, so here nothing can pass.
"""

import json
import re
from datetime import UTC, datetime
from pathlib import Path

from parallex.jsonfile import write_json

FORMAT = 1  # Of readers.json. The format is in contracts/.
NEEDED = {"right": 0.95, "found": 0.8}  # The limits of eval F, and of the exam in RFC-006.

# The start of a file name, and what we know about that model. The size is the download.
MODELS = {
    "gemma-4-26B": {"name": "Gemma 4 26B", "maker": "Google", "gigabytes": 14.4},
    "gemma-4-12B": {"name": "Gemma 4 12B", "maker": "Google", "gigabytes": 7.0},
    "Qwen3.5-9B": {"name": "Qwen3.5 9B", "maker": "Alibaba", "gigabytes": 5.7},
    "Ministral-3-8B": {"name": "Ministral 3 8B", "maker": "Mistral", "gigabytes": 5.2},
}
QUESTIONS = {"grammar": "grammar.json", "new": "grammar2.json"}
WAYS = {
    ("grammar", "plain"): "one word",
    ("grammar", "examples"): "examples first",
    ("grammar", "explains"): "it explains first",
    ("grammar", "thinks"): "it thinks first",
    ("new", "short"): "examples and a rule",
    ("new", "thinks"): "a rule, and it thinks",
}
NAME = re.compile(r"(?P<model>.+)-(?P<questions>grammar|new)-(?P<way>\w+)")


class Readers:
    """Keeps readers.json up to date. It looks at the files, and only works when one changed."""

    def __init__(self, data: Path):
        self.data, self.seen = data, None

    def refresh(self) -> None:
        files = sorted(self.data.glob("ai-reader-trial*/answers/*.jsonl"))
        files = [file for file in files if NAME.fullmatch(file.stem)]
        seen = [(file, file.stat().st_mtime_ns, file.stat().st_size) for file in files]
        if files and seen != self.seen:
            tests = [test for file in files if (test := read_test(file))]
            content = {"format": FORMAT, "needed": NEEDED, "tests": in_order(tests)}
            write_json(self.data / "readers.json", content)
            self.seen = seen


def in_order(tests: list[dict]) -> list[dict]:
    """From old to new, but each kind of sentences apart, and in it each model together."""
    first: dict = {}
    for test in tests:
        for group in groups_of(test):
            first[group] = min(first.get(group, test["updated"]), test["updated"])

    def when(test: dict) -> tuple:
        # With the name, two models that finished in the same second don't get mixed.
        dates = [first[group] for group in groups_of(test)]
        return (*dates, test["model"]["name"], test["updated"])

    return sorted(tests, key=when)


def groups_of(test: dict) -> list[tuple]:
    return [(test["sentences"],), (test["sentences"], test["model"]["name"])]


def read_test(file: Path) -> dict | None:
    """One model, asked in one way. None: we don't have its questions."""
    model, questions, way = NAME.fullmatch(file.stem).group("model", "questions", "way")
    trial = file.parent.parent
    asked_file = trial / QUESTIONS[questions]
    if not asked_file.exists():
        return None
    asked = json.loads(asked_file.read_text(encoding="utf-8"))
    answers = [mark(asked[line["i"]], line) for line in read_lines(file)]
    known = next((about for start, about in MODELS.items() if model.startswith(start)), None)
    yes = [answer for answer in answers if answer["said"] == "yes"]
    real = [answer for answer in answers if answer["correct"] == "yes"]
    both = sum(answer["correct"] == "yes" for answer in yes)
    seconds = [answer["seconds"] for answer in answers if answer["seconds"] is not None]
    right, found = score(both, len(yes), "right"), score(both, len(real), "found")
    result = "not finished"
    if len(answers) == len(asked):
        result = "reached" if right["enough"] and found["enough"] else "not reached"
    updated = datetime.fromtimestamp(file.stat().st_mtime, UTC)
    return {
        "id": f"{trial.name}.{file.stem}",
        "model": known or {"name": model, "maker": None, "gigabytes": None},
        "way": WAYS.get((questions, way), way),
        "sentences": "new" if questions == "new" else "first",
        "updated": updated.isoformat(timespec="seconds"),
        "done": len(answers),
        "total": len(asked),
        "seconds": round(sum(seconds) / len(seconds), 1) if seconds else None,
        "result": result,
        "right": right,
        "found": found,
        "answers": answers,
    }


def read_lines(file: Path) -> list[dict]:
    """The answers so far. The last line can be half written, because the trial still runs."""
    lines = []
    for line in file.read_bytes().splitlines():
        try:
            lines.append(json.loads(line))
        except ValueError:
            break
    return lines


def mark(asked: dict, answer: dict) -> dict:
    """The same rule as in the trial: the first yes or no, after "ANSWER:" if that is there."""
    *before, last = answer["a"].split("ANSWER:")
    words = re.findall(r"\b(yes|no)\b", last.lower())
    said = words[0] if words else None
    return {
        **{name: asked[name] for name in ("text", "noun", "verb")},
        "correct": asked["gold"],
        "said": said,
        "why": "ANSWER:".join(before).strip() or None,
        "mark": "no answer" if said is None else "right" if said == asked["gold"] else "wrong",
        "seconds": answer.get("sec"),
    }


def score(count: int, of: int, name: str) -> dict:
    share = count / of if of else None
    enough = share is not None and share >= NEEDED[name]
    return {"count": count, "of": of, "share": share, "enough": enough}
