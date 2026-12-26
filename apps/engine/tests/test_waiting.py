"""Does the waiting Engine do what the dashboard may ask, and nothing else? (RFC-007)"""

import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from contracts import FOLDER, read_checked
from test_answers import only_run
from test_real_run import engine  # noqa: F401  The same made-up Engine.

from parallex import cli
from parallex.waiting import refusal, wait

NOW = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)

# A tiny stand-in for `parallex run`. It writes down how it was started.
STARTED = "import sys, json, pathlib; here = pathlib.Path({here!r}); "
SAVE = "(here / 'started.jsonl').open('a').write(json.dumps(sys.argv[1:]) + '\\n'); "


def request(**other) -> dict:
    return {"format": 1, "kind": "practice", "reason": "to try", "asked": NOW.isoformat()} | other


def mark(run: object, answer: object, odd: object = True) -> dict:
    asked = NOW.isoformat()
    return {
        "format": 1,
        "kind": "mark",
        "run": run,
        "answer": answer,
        "odd": odd,
        "asked": asked,
    }


def turn(kind: str, **more) -> dict:
    return {"format": 1, "kind": kind, "asked": just_now()} | more


def ask(data: Path, name: str, content: dict | str) -> Path:
    file = data / "requests" / f"{name}.json"
    file.parent.mkdir(exist_ok=True)
    file.write_text(content if isinstance(content, str) else json.dumps(content))
    return file


class Watch:
    """Runs the waiting Engine for a few turns, and keeps every progress.json it wrote."""

    def __init__(self, data: Path, monkeypatch: pytest.MonkeyPatch):
        self.data, self.seen = data, []
        replace = Path.replace

        def keep(half: Path, file: Path) -> None:
            replace(half, file)
            if file.name == "progress.json":
                self.seen.append(read_checked(file, "progress"))

        monkeypatch.setattr(Path, "replace", keep)

    def __call__(self, then: str = "", turns: int = 1) -> list[dict]:
        code = STARTED.format(here=str(self.data)) + SAVE + then
        left = iter(range(turns))
        wait(
            self.data,
            [sys.executable, "-c", code],
            every=0.01,
            going_on=lambda: next(left, None) is not None,
        )
        return self.seen[-1]["answered"]

    def started(self) -> list[list[str]]:
        file = self.data / "started.jsonl"
        return [json.loads(line) for line in file.read_text().splitlines()] if file.exists() else []


@pytest.fixture
def watch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Watch:
    return Watch(tmp_path, monkeypatch)


def just_now() -> str:
    return datetime.now(UTC).isoformat()


@pytest.mark.parametrize(
    "name", ["practice.request", "mark.request", "on.request", "stop.request", "progress", "marks"]
)
def test_the_examples_follow_the_formats(name: str):
    read_checked(FOLDER / "examples" / f"{name}.json", name.split(".")[-1])


@pytest.mark.parametrize("kind", ["practice", "mark", "on", "stop"])
def test_the_example_request_is_accepted(kind: str):
    example = json.loads((FOLDER / "examples" / f"{kind}.request.json").read_text())

    assert refusal(example, datetime.fromisoformat(example["asked"])) is None


@pytest.mark.parametrize(
    ("asked", "why"),
    [
        (request(kind="exam"), "Only a practice run"),
        (request(kind="real"), "Only a practice run"),
        (request(kind=["practice"]), "Only a practice run"),
        (request(real=True), "doesn't know"),
        (request(format=2), "not a request"),
        (["practice"], "not a request"),
        (None, "not a request"),
        (request(reason=" \n"), "needs a reason"),
        (request(reason=None), "needs a reason"),
        (request(reason="a" * 301), "too long"),
        (request(asked=(NOW - timedelta(seconds=61)).isoformat()), "too old"),
        (request(asked=(NOW + timedelta(hours=1)).isoformat()), "too old"),
        (request(asked="2026-01-02T03:04:05"), "when it was made"),
        (request(asked="yesterday"), "when it was made"),
        (request(asked=5), "when it was made"),
        (request(kind="mark"), "doesn't know"),
        ({**mark("a-run", 0), "reason": "to try"}, "doesn't know"),
        (mark("a-run", True), "not complete"),
        (mark("a-run", "0"), "not complete"),
        (mark(None, 0), "not complete"),
        (mark("a-run", 0, odd=1), "not complete"),
        ({"format": 1, "kind": "off", "asked": "2026-01-02T03:03:00Z"}, "too old"),
        ({"format": 1, "kind": "on", "asked": NOW.isoformat(), "real": True}, "doesn't know"),
        ({"format": 1, "kind": "stop", "asked": NOW.isoformat()}, "doesn't know"),
        ({"format": 1, "kind": "stop", "request": 1, "asked": NOW.isoformat()}, "which run"),
    ],
)
def test_anything_else_is_refused(asked: object, why: str):
    assert why in refusal(asked, NOW)


def test_a_request_of_a_moment_ago_is_fine():
    assert refusal(request(), NOW + timedelta(seconds=59)) is None


def test_a_request_starts_one_practice_run(tmp_path: Path, watch: Watch):
    file = ask(tmp_path, "one", request(asked=just_now(), reason="does it\n work?"))
    (answer,) = watch(turns=3)

    assert (answer["request"], answer["status"], answer["why"]) == ("one", "done", None)
    assert not file.exists()
    ((tell, reason),) = watch.started()
    assert tell.startswith("--tell=") and reason == "--reason=does it work?"
    # Nobody is waiting any more, and the dashboard can see that.
    assert not (tmp_path / "progress.json").exists()


@pytest.mark.parametrize("content", ["{", "\udcff", request(kind="exam"), request()])
def test_a_refused_request_starts_nothing(tmp_path: Path, watch: Watch, content: dict | str):
    if content == "\udcff":
        ask(tmp_path, "bad", "").write_bytes(b"\xff\xfe\x00")
    else:
        if isinstance(content, dict) and content["kind"] == "exam":
            content = content | {"asked": just_now()}
        ask(tmp_path, "bad", content)
    (answer,) = watch()

    assert answer["status"] == "refused" and answer["why"]
    assert not list((tmp_path / "requests").iterdir())
    assert watch.started() == []


def test_a_reason_can_never_open_the_exam(tmp_path: Path, engine, watch: Watch):  # noqa: F811
    ask(tmp_path, "trick", request(asked=just_now(), reason="--real"))
    watch()
    (words,) = watch.started()

    # As `parallex run` would read them. The folder of the first one is gone by now.
    engine("run", f"--tell={tmp_path / 'at.json'}", *words[1:])
    record = json.loads((only_run(tmp_path, "practice") / "run.json").read_text("utf-8"))
    assert record["kind"] == "practice"
    assert not list(tmp_path.glob("runs/*-real"))


def test_when_a_run_breaks_it_says_why_and_goes_on(tmp_path: Path, watch: Watch):
    ask(tmp_path, "1", request(asked=just_now()))
    ask(tmp_path, "2", request(asked=just_now()))
    at = {"run": "a-run", "step": "a step", "word": None, "done": None, "total": None}
    then = (
        f"pathlib.Path(sys.argv[1][7:]).write_text(json.dumps({at | {'right': None}!r})); "
        "sys.exit('first line\\nthe reason it broke')"
    )
    second, first = watch(then)

    assert (first["request"], second["request"]) == ("1", "2")
    assert first["status"] == "broke" and first["why"] == "the reason it broke"
    assert (first["run"], first["step"]) == ("a-run", "a step")


def test_the_progress_shows_the_run_while_it_is_going(tmp_path: Path, watch: Watch):
    ask(tmp_path, "one", request(asked=just_now()))
    at = {"run": "a-run", "step": "comparing", "word": "dog", "done": 3, "total": 9, "right": 2}
    watch(
        f"pathlib.Path(sys.argv[1][7:]).write_text(json.dumps({at!r})); "
        "import time; time.sleep(0.5)"
    )
    running = [shown["running"] for shown in watch.seen if shown["state"] == "running"]

    assert running[0]["request"] == "one" and running[0]["reason"] == "to try"
    assert at.items() <= running[-1].items()
    assert watch.seen[0]["state"] == watch.seen[-1]["state"] == "waiting"


def test_stopping_the_engine_stops_the_run_too(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from parallex import waiting

    ask(tmp_path, "one", request(asked=just_now()))
    runs, start = [], waiting.subprocess.Popen
    monkeypatch.setattr(
        waiting.subprocess, "Popen", lambda *a, **k: runs.append(start(*a, **k)) or runs[-1]
    )

    def stop(seconds: float) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(waiting.time, "sleep", stop)
    with pytest.raises(KeyboardInterrupt):
        wait(tmp_path, [sys.executable, "-c", "import time; time.sleep(60)"])

    assert runs[0].poll() is not None
    assert not (tmp_path / "progress.json").exists()


# --- On, off and stop ---------------------------------------------------------------------------


def test_when_it_is_off_it_only_listens(tmp_path: Path, watch: Watch):
    make_run(tmp_path)
    ask(tmp_path, "1", turn("off"))
    ask(tmp_path, "2", request(asked=just_now()))
    ask(tmp_path, "3", mark("a-run", 0))
    ask(tmp_path, "4", turn("on"))
    ask(tmp_path, "5", request(asked=just_now()))
    answered = watch()

    assert [each["status"] for each in answered] == ["done", "done", "refused", "refused", "done"]
    assert answered[3]["why"] == "The Engine is off."
    assert len(watch.started()) == 1
    assert "off" in [shown["state"] for shown in watch.seen]
    assert watch.seen[-1]["state"] == "waiting"


def test_a_run_can_be_stopped_and_it_says_so(tmp_path: Path, watch: Watch):
    run = tmp_path / "runs" / "a-run"
    run.mkdir(parents=True)
    example = json.loads((FOLDER / "examples" / "practice.run.json").read_text("utf-8"))
    (run / "run.json").write_text(json.dumps(example | {"result": None, "step": "a step"}))
    ask(tmp_path, "1", request(asked=just_now(), reason="long"))
    ask(tmp_path, "2", request(asked=just_now()))  # This one must still start.
    ask(tmp_path, "3", turn("stop", request="other"))
    ask(tmp_path, "4", turn("stop", request="1"))
    at = {"run": "a-run", "step": "a step", "word": None, "done": None, "total": None}
    answered = watch(
        "import time; "
        f"pathlib.Path(sys.argv[1][7:]).write_text(json.dumps({at | {'right': None}!r})); "
        "time.sleep(20 if 'long' in sys.argv[2] else 0)"
    )
    how = {each["request"]: each["status"] for each in answered}

    # It can be stopped before it wrote anything. Then there is no run to change.
    assert how == {"1": "stopped", "4": "done", "2": "done", "3": "refused"}
    first = next(each for each in answered if each["request"] == "1")
    assert ("stopped" in read_checked(run / "run.json", "run")) == (first["run"] == "a-run")


def test_a_stopped_run_is_not_a_broken_one(tmp_path: Path):
    from parallex.waiting import save_stopped

    run = tmp_path / "a-run"
    run.mkdir()
    example = json.loads((FOLDER / "examples" / "practice.run.json").read_text("utf-8"))
    (run / "run.json").write_text(json.dumps(example | {"result": None, "step": "a step"}))
    save_stopped(tmp_path, "a-run")
    save_stopped(tmp_path, None)

    record = read_checked(run / "run.json", "run")
    assert record["stopped"] and record["result"] is None and record["step"] == "a step"


# --- Marks --------------------------------------------------------------------------------------


def make_run(data: Path, name: str = "a-run") -> Path:
    run = data / "runs" / name
    run.mkdir(parents=True)
    example = (FOLDER / "examples" / "practice.answers.json").read_text("utf-8")
    (run / "answers.json").write_text(example, "utf-8")
    return run


def test_a_mark_is_saved_once_and_can_be_taken_back(tmp_path: Path, watch: Watch):
    run = make_run(tmp_path)
    before = (run / "answers.json").read_bytes()
    answers = json.loads(before)["answers"]
    for number, content in enumerate([mark("a-run", 1), mark("a-run", 0), mark("a-run", 1)]):
        ask(tmp_path, str(number), content)
    answered = watch()
    saved = read_checked(run / "marks.json", "marks")["marks"]

    assert {answer["status"] for answer in answered} == {"done"}
    assert [each["answer"] for each in saved] == [0, 1]
    assert saved[1]["asked"] == answers[1]["asked"]
    assert saved[1]["correct"] == answers[1]["correct"]

    ask(tmp_path, "back", mark("a-run", 1, odd=False))
    watch()
    assert [each["answer"] for each in read_checked(run / "marks.json", "marks")["marks"]] == [0]
    # A mark is a note next to the result. It never changes the result, and starts nothing.
    assert (run / "answers.json").read_bytes() == before
    assert watch.started() == []


@pytest.mark.parametrize(
    ("run", "answer"),
    [("a-run", -1), ("a-run", 999), ("other", 0), ("../a-run", 0), ("../secret", 0), ("", 0)],
)
def test_a_mark_only_fits_a_real_sample(tmp_path: Path, watch: Watch, run: str, answer: int):
    make_run(tmp_path)
    make_run(tmp_path, "../secret")
    ask(tmp_path, "bad", mark(run, answer))
    (answered,) = watch()

    assert answered["status"] == "refused" and "There is no such" in answered["why"]
    assert not list(tmp_path.rglob("marks.json"))


# --- What a practice run tells ------------------------------------------------------------------


def test_a_practice_run_tells_every_word_as_it_marks_it(
    tmp_path: Path,
    engine,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
):
    told, tell = [], cli.Steps.tell
    monkeypatch.setattr(cli.Steps, "tell", lambda self, *a: told.append(a) or tell(self, *a))
    engine("run", "--tell", str(tmp_path / "at.json"))
    record = read_checked(only_run(tmp_path, "practice") / "run.json", "run")

    assert [each[0] for each in told if len(each) == 1] == [
        "reading the counts",
        "comparing the words",
        "the other tests",
    ]
    words = [each[1:] for each in told if len(each) > 1]
    assert words[0] == ("try0", 1, 30, 1)
    # The last count is the one in the result.
    assert words[-1] == ("try29", 30, 30, record["result"]["right"])
    assert json.loads((tmp_path / "at.json").read_text())["run"].endswith("-practice")
    assert "step" not in record


def test_a_broken_practice_run_keeps_its_last_step(
    tmp_path: Path,
    engine,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
):
    def broken(*_, **__):
        raise RuntimeError("broken")

    monkeypatch.setattr(cli, "Ideas", broken)
    with pytest.raises(RuntimeError):
        engine("run")
    record = read_checked(only_run(tmp_path, "practice") / "run.json", "run")

    assert record["result"] is None and record["step"] == "the other tests"
    # And a run without a result never opens an exam.
    with pytest.raises(SystemExit, match="not passed a practice run"):
        engine("run", "--real")
