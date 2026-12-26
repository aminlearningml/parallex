"""Waits for requests of the dashboard, and does them one by one (RFC-007).

It is a very small message queue: the dashboard leaves a file, and we pick it up. A request can ask
for a practice run, for a mark on a sample that looks odd, or to turn us on or off or stop a run. An
exam opens once, so a person types that command.
"""

import json
import subprocess
import tempfile
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

FORMAT = 1  # Of the request, of progress.json and of marks.json. The formats are in contracts/.
OLDEST = 60  # Seconds. An older request came when nobody was waiting, so it must not start now.
LONGEST_REASON = 300
REMEMBER = 10  # How many answers to requests we keep in progress.json.

# What a request must say, next to its format, its kind and when it was made.
FIELDS = {
    "practice": {"reason"},
    "mark": {"run", "answer", "odd"},
    "on": set(),
    "off": set(),
    "stop": {"request"},
}

DONE, REFUSED, BROKE, STOPPED = "done", "refused", "broke", "stopped"


def write_json(file: Path, content: dict) -> None:
    """Writes a whole file or nothing, so the dashboard never reads half of one."""
    half = file.with_suffix(".half")
    half.write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")
    half.replace(file)


class Steps:
    """Where a run is. It tells the waiting Engine, if there is one."""

    def __init__(self, file: Path | None, run: str):
        self.file, self.run = file, run

    def tell(
        self,
        step: str,
        word: str | None = None,
        done: int | None = None,
        total: int | None = None,
        right: int | None = None,
    ) -> None:
        if self.file:
            at = {"step": step, "word": word, "done": done, "total": total, "right": right}
            write_json(self.file, {"run": self.run} | at)


NOWHERE_YET = {"run": None, "step": None, "word": None, "done": None, "total": None, "right": None}


class Progress:
    """The file progress.json. Its time is our sign of life."""

    def __init__(self, file: Path):
        self.file = file
        self.on = True  # Off: we are still here, but we only listen for "on".
        self.answered: list[dict] = []  # The newest first.

    def show(self, running: dict | None = None) -> None:
        content = {
            "format": FORMAT,
            "state": "running" if running else "waiting" if self.on else "off",
            "seen": now().isoformat(timespec="milliseconds"),
            "running": running,
            "answered": self.answered,
        }
        write_json(self.file, content)

    def answer(
        self,
        request: str,
        status: str,
        why: str | None = None,
        run: str | None = None,
        step: str | None = None,
    ) -> None:
        date = now().isoformat(timespec="seconds")
        found = {"request": request, "status": status, "date": date}
        self.answered.insert(0, found | {"why": why, "run": run, "step": step})
        del self.answered[REMEMBER:]
        about = f": {why}" if why else ""
        print(f"{request}: {status}{about}", flush=True)


def wait(
    data: Path, command: list[str], every: float = 1.0, going_on: Callable[[], bool] = lambda: True
) -> None:
    """Looks for requests until somebody stops it. `command` is how a practice run starts."""
    requests = data / "requests"
    requests.mkdir(parents=True, exist_ok=True)
    progress = Progress(data / "progress.json")
    try:
        while going_on():
            progress.show()
            for file in sorted(requests.glob("*.json")):
                do_request(file, command, progress, every)
                progress.show()
            time.sleep(every)
    finally:
        # Without this file, the dashboard knows at once that nobody is waiting.
        progress.file.unlink(missing_ok=True)


def do_request(file: Path, command: list[str], progress: Progress, every: float) -> None:
    try:
        text = file.read_bytes()
        # We take it away before we start. So if we break, the same run doesn't start again.
        file.unlink()
    except FileNotFoundError:
        return  # Another waiting Engine was faster.
    asked = read_request(text)
    if why := refusal(asked, now()):
        progress.answer(file.stem, REFUSED, why)
    elif asked["kind"] in ("on", "off"):
        progress.on = asked["kind"] == "on"
        progress.answer(file.stem, DONE)
    elif asked["kind"] == "stop":  # A run looks for this itself, so here it comes too late.
        progress.answer(file.stem, REFUSED, "That run is not going any more.")
    elif not progress.on:
        progress.answer(file.stem, REFUSED, "The Engine is off.")
    elif asked["kind"] == "mark":
        if why := save_mark(progress.file.parent / "runs", asked):
            progress.answer(file.stem, REFUSED, why)
        else:
            progress.answer(file.stem, DONE, run=asked["run"])
    else:
        start_run(file.stem, " ".join(asked["reason"].split()), command, progress, every)


def read_request(text: bytes) -> object:
    try:
        return json.loads(text)
    except ValueError:  # Not JSON, or not even text.
        return None


def refusal(asked: object, at: datetime) -> str | None:
    """Why we don't do this. None: we do it."""
    if not isinstance(asked, dict) or asked.get("format") != FORMAT:
        return "This is not a request that the Engine knows."
    if asked.get("kind") not in tuple(FIELDS):  # A tuple, because a kind can be anything.
        return "Only a practice run can start this way. An exam is opened by typing the command."
    if set(asked) != {"format", "kind", "asked"} | FIELDS[asked["kind"]]:
        return "The request asks for something that the Engine doesn't know."
    if asked["kind"] == "mark":
        # A mark starts nothing, so it may also be old: we made it wait, during a run.
        kinds = {"run": str, "answer": int, "odd": bool}
        fits = all(type(asked[name]) is kind for name, kind in kinds.items())
        return None if fits else "The mark is not complete."
    if asked["kind"] == "stop" and not isinstance(asked["request"], str):
        return "The request doesn't say which run to stop."
    if asked["kind"] == "practice":
        reason = asked["reason"]
        if not isinstance(reason, str) or not reason.strip():
            return "Every run needs a reason: what is it for?"
        if len(reason) > LONGEST_REASON:
            return f"The reason is too long: at most {LONGEST_REASON} characters."
    try:
        age = (at - datetime.fromisoformat(asked["asked"])).total_seconds()
    except (TypeError, ValueError):  # Not a date, or one without a time zone.
        return "The request doesn't say when it was made."
    if abs(age) > OLDEST:
        return "The request is too old: the Engine was off or busy. Please ask again."
    return None


def save_mark(runs: Path, asked: dict) -> str | None:
    """Saves in marks.json that a sample looks odd, or takes that back. Says why if it can't."""
    # The name comes from outside. So we only accept a folder that is really there.
    folder = next((run for run in runs.glob("*/") if run.name == asked["run"]), None)
    if folder is None or not (folder / "answers.json").exists():
        return "There is no such run, or it has no answers."
    answers = json.loads((folder / "answers.json").read_text(encoding="utf-8"))["answers"]
    number = asked["answer"]
    if not 0 <= number < len(answers):
        return "There is no such sample in this run."
    file = folder / "marks.json"
    before = json.loads(file.read_text(encoding="utf-8"))["marks"] if file.exists() else []
    marks = [mark for mark in before if mark["answer"] != number]
    if asked["odd"]:
        words = {name: answers[number][name] for name in ("asked", "correct")}
        date = now().isoformat(timespec="seconds")
        marks.append({"answer": number} | words | {"date": date})
    write_json(file, {"format": FORMAT, "marks": marks})
    return None


def start_run(
    request: str, reason: str, command: list[str], progress: Progress, every: float
) -> None:
    """Does a practice run in its own process: the same command as when you type it.

    So it always uses the newest code, and if it breaks, we are still here.
    """
    started = now().isoformat(timespec="seconds")
    data, stop = progress.file.parent, None
    with tempfile.TemporaryDirectory() as folder:
        at, errors = Path(folder) / "at.json", Path(folder) / "errors"
        with errors.open("wb") as said:
            # One word with "=", so a reason that looks like an option stays a reason.
            run = subprocess.Popen([*command, f"--tell={at}", f"--reason={reason}"], stderr=said)
            try:
                while run.poll() is None:
                    where = read_where(at)
                    progress.show(
                        {"request": request, "reason": reason, "started": started} | where
                    )
                    if stop is None and (stop := take_stop(data / "requests", request)):
                        run.terminate()
                    time.sleep(min(every, 0.25))
            finally:
                if run.poll() is None:  # Somebody stops us.
                    run.terminate()
                    run.wait()
        where = read_where(at)
        if run.returncode == 0:
            progress.answer(request, DONE, run=where["run"])
        elif stop:
            save_stopped(data / "runs", where["run"])
            progress.answer(request, STOPPED, run=where["run"], step=where["step"])
        else:
            say_broken(request, run.returncode, errors, where, progress)
        if stop:
            progress.answer(stop, DONE)


def say_broken(request: str, code: int, errors: Path, where: dict, progress: Progress) -> None:
    lines = errors.read_text(encoding="utf-8", errors="replace").strip().splitlines()
    print("\n".join(lines), flush=True)
    why = lines[-1] if lines else f"It stopped with code {code}."
    progress.answer(request, BROKE, why, run=where["run"], step=where["step"])


def take_stop(requests: Path, request: str) -> str | None:
    """Looks if somebody asks to stop this run, and takes that request away. All others wait."""
    for file in sorted(requests.glob("*.json")):
        asked = read_request(file.read_bytes())
        if refusal(asked, now()) is None and asked["kind"] == "stop":
            if asked["request"] == request:
                file.unlink()
                return file.stem
    return None


def save_stopped(runs: Path, run: str | None) -> None:
    """Writes in run.json that a person stopped it. Otherwise it looks like a run that broke."""
    if run is None or not (file := runs / run / "run.json").exists():
        return  # It was stopped before it wrote anything.
    record = json.loads(file.read_text(encoding="utf-8"))
    write_json(file, record | {"stopped": now().isoformat(timespec="seconds")})


def read_where(at: Path) -> dict:
    return json.loads(at.read_text(encoding="utf-8")) if at.exists() else NOWHERE_YET


def now() -> datetime:
    return datetime.now(UTC)
