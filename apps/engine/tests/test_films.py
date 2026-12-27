"""Do we get the lines of films once, and do they stay in their own place?

We wrote all lines here ourselves. No line from a film may be in Git.
"""

import base64
import hashlib
import json
import re
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from parallex import cli
from parallex.corpus import Source
from parallex.films import PAGE, keep_lines, lines, read_subtitles
from parallex.films.look_up import judge

SOURCE = Source(dataset="test/films", version="1", folder="lines.csv", license="Unclear")
TALK = ["فردا با هم به بازار می‌رویم", "نه", "این نان خیلی تازه و گرم است"]
OTHER = ["کتاب من روی میز بزرگ است", "نه", "پنجره را لطفا زود باز کن"]


def keep(folder: Path, videos: dict[str, list[str]]) -> tuple[dict, list[dict]]:
    said = [(video, line) for video, talk in videos.items() for line in talk]
    report = keep_lines(SOURCE, said, folder)
    return report, pq.read_table(folder / "lines.parquet").to_pylist()


def test_a_copy_counts_once_and_the_first_one_stays(tmp_path: Path):
    report, rows = keep(tmp_path, {"00001": TALK, "00002": OTHER, "00003": [*TALK, "نه"]})

    assert {row["video"] for row in rows} == {"00001", "00002"}
    assert (report["videos"], report["copies we leave out"], report["videos we keep"]) == (3, 1, 2)


def test_half_the_same_lines_is_not_a_copy(tmp_path: Path):
    _, rows = keep(tmp_path, {"00001": TALK, "00002": [TALK[0], OTHER[0]]})

    assert {row["video"] for row in rows} == {"00001", "00002"}


def test_the_same_short_lines_are_not_a_copy(tmp_path: Path):
    _, rows = keep(tmp_path, {"00001": ["نه", "بیا اینجا"], "00002": ["نه", "بیا اینجا"]})

    assert {row["video"] for row in rows} == {"00001", "00002"}


def test_each_line_keeps_its_place_and_its_own_spelling(tmp_path: Path):
    report, rows = keep(tmp_path, {"00001": TALK})

    assert [row["line"] for row in rows] == [0, 1, 2]
    assert rows[0]["text"] == TALK[0]
    assert rows[0]["clean_text"] == "فردا با هم به بازار میرویم"
    assert report["words we keep"] == 14
    assert (report["dataset"], report["version"], report["license"]) == (
        "test/films",
        "1",
        "Unclear",
    )


def test_we_read_the_file_as_it_is_on_hugging_face(tmp_path: Path, monkeypatch):
    file = tmp_path / "lines.csv"
    file.write_text(
        '\tfile_name\tsentence\n0\t0000100001.mp3\t"گفت ""نه"""\n1\t0000200001.mp3\t\n',
        encoding="utf-8",
    )
    asked = []

    class LocalHub:
        def open(self, name: str, mode: str):
            asked.append(name)
            return open(file, mode)

    monkeypatch.setattr(lines, "HfFileSystem", LocalHub)

    assert list(read_subtitles(SOURCE)) == [("00001", 'گفت "نه"'), ("00002", "")]
    assert asked == ["datasets/test/films@1/lines.csv"]


@pytest.fixture
def step(tmp_path: Path, monkeypatch) -> Path:
    """What `parallex films` makes of a few lines."""
    monkeypatch.setattr(cli, "read_subtitles", lambda source: [("00001", line) for line in TALK])
    cli.main(["--data", str(tmp_path), "films"])
    return tmp_path


def test_the_step_keeps_films_apart(step: Path):
    assert [file.name for file in step.iterdir()] == ["films"]
    report = json.loads((step / "films" / "lines.json").read_text(encoding="utf-8"))
    assert report["license"].startswith("Unclear")


@pytest.mark.parametrize("name", ["origin", "learning"])
def test_the_other_steps_can_not_read_films(step: Path, name: str):
    with pytest.raises(SystemExit, match="not there yet"):
        cli.main(["--data", str(step / "films"), name])


def test_delete_removes_only_the_films(step: Path, capsys):
    (step / "texts").mkdir()
    cli.main(["--data", str(step), "films", "--delete"])

    assert [file.name for file in step.iterdir()] == ["texts"]
    assert "is deleted" in capsys.readouterr().out

    cli.main(["--data", str(step), "films", "--delete"])
    assert "was not there" in capsys.readouterr().out


MILK = "شیر تازه بخر"
LION = "شیر در جنگل است"


def look(folder: Path, *more: str, word: str = "شیر") -> None:
    cli.main(["--data", str(folder), "films", word, *more])


def own(number: int) -> str:
    """A long line that only one video has. Otherwise the videos would be copies."""
    return f"امروز ساعت {number} به خانه می‌آیم"


def videos_with(folder: Path, line: str, count: int) -> Path:
    keep(folder / "films", {f"{n:05}": [f"سلام {n}", line, own(n)] for n in range(count)})
    return folder


def page_of(folder: Path, number: int = 1) -> str:
    return (folder / "films" / "look-ups" / f"{number:03}" / PAGE).read_text(encoding="utf-8")


def record_of(folder: Path, number: int = 1) -> dict:
    file = folder / "films" / "look-ups" / f"{number:03}" / "look-up.json"
    return json.loads(file.read_text(encoding="utf-8"))


def answers(yes: int, of: int) -> str:
    return " ".join(f"{n}{'y' if n <= yes else 'n'}" for n in range(1, of + 1))


@pytest.mark.parametrize(
    ("yes", "read", "result"),
    [
        (3, 20, "seen"),
        (2, 20, "not seen"),
        (3, 3, "seen"),  # Few lines are enough when they all have the meaning.
        (2, 19, "too few lines to say"),
        (0, 0, "too few lines to say"),
    ],
)
def test_what_the_answers_mean(yes: int, read: int, result: str):
    assert judge(yes, read, lines=20, needed=3) == result


def test_the_page_shows_20_lines_each_from_another_video(tmp_path: Path):
    look(videos_with(tmp_path, f"{MILK}، {LION}", 30), "--meaning", "milk")
    page = page_of(tmp_path)
    shown = re.findall(r"video (\d+)", page)

    assert len(shown) == len(set(shown)) == 20
    assert f"سلام {int(shown[0])}<" in page  # The line before it, from the same video
    assert record_of(tmp_path)["videos with the word"] == 30


def test_a_spoken_form_is_found_and_a_longer_word_is_not(tmp_path: Path):
    keep(tmp_path / "films", {"00001": ["شیرو بذار اینجا"], "00002": ["شیرینی خوشمزه بود"]})
    look(tmp_path, "--meaning", "milk")

    assert "<mark>شیرو</mark>" in page_of(tmp_path)
    assert record_of(tmp_path)["lines to read"] == 1


def test_a_phrase_is_found_with_its_card(tmp_path: Path):
    keep(tmp_path / "films", {"00001": ["امشب دلم خیلی گرفته، بیا"], "00002": ["دلم آب شد"]})
    look(tmp_path, "--meaning", "sad", word="دلم گرفته")

    assert "<mark>دلم خیلی گرفته</mark>" in page_of(tmp_path)
    assert record_of(tmp_path)["lines to read"] == 1


def test_no_lines_before_the_meaning_is_written(tmp_path: Path):
    videos_with(tmp_path, MILK, 3)

    with pytest.raises(SystemExit, match="First write the meaning"):
        look(tmp_path)
    assert not (tmp_path / "films" / "look-ups").exists()


def test_a_word_without_checked_forms_can_not_be_looked_up(tmp_path: Path):
    videos_with(tmp_path, MILK, 3)

    with pytest.raises(SystemExit, match="no forms"):
        look(tmp_path, "--meaning", "bread", word="نان")


def test_a_word_opens_once_and_again_only_with_a_reason(tmp_path: Path):
    videos_with(tmp_path, MILK, 30)
    look(tmp_path, "--meaning", "milk")
    with pytest.raises(SystemExit, match="say why"):
        look(tmp_path, "--meaning", "milk to drink")
    look(tmp_path, "--meaning", "milk", "--again", "a form was missing")

    assert record_of(tmp_path, 2)["why again"] == "a form was missing"
    assert page_of(tmp_path, 2) != page_of(tmp_path, 1)


def test_the_answers_are_saved_and_explained(tmp_path: Path, capsys):
    look(videos_with(tmp_path, LION, 25), "--meaning", "milk")
    look(tmp_path, "--answers", answers(yes=2, of=20))

    assert "not seen" in capsys.readouterr().out
    assert record_of(tmp_path)["answers"][0]["yes"] == 2

    look(tmp_path, "--answers", answers(yes=3, of=20))  # A typing mistake: both stay saved.
    assert [one["result"] for one in record_of(tmp_path)["answers"]] == ["not seen", "seen"]


@pytest.mark.parametrize("typed", ["1y 2y", "1y 2y 3y 3n", "1y 2y 3maybe", "yes", "1y 2y 4y"])
def test_every_line_needs_one_clear_answer(tmp_path: Path, typed: str):
    look(videos_with(tmp_path, MILK, 3), "--meaning", "milk")

    with pytest.raises(SystemExit):
        look(tmp_path, "--answers", typed)
    assert record_of(tmp_path)["answers"] == []


def test_a_word_that_nobody_says_gives_no_answer(tmp_path: Path, capsys):
    look(videos_with(tmp_path, "سلام بر شما", 3), "--meaning", "milk")

    assert record_of(tmp_path)["lines to read"] == 0
    assert "too few lines to say" in capsys.readouterr().out


def test_every_line_has_buttons_and_the_page_gives_the_command(tmp_path: Path, capsys):
    look(videos_with(tmp_path, MILK, 3), "--meaning", "milk")
    page = page_of(tmp_path)

    assert page.count('type="radio"') == 3 * 3
    assert "parallex films &quot;شیر&quot; --answers &quot;ANSWERS&quot;" in page
    assert "open data/films/look-ups/001/read-this.html" in capsys.readouterr().out


def test_only_our_own_script_may_run_on_the_page(tmp_path: Path):
    look(videos_with(tmp_path, "شیر <script>alert(1)</script>", 3), "--meaning", "milk")
    page = page_of(tmp_path)
    script = re.search(r"<script>(.*?)</script>", page, re.S)[1]
    fingerprint = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()

    assert page.count("<script") == 1
    assert "alert" not in script
    assert f"script-src 'sha256-{fingerprint}'" in page


def test_a_combined_word_is_its_own_word_unless_it_has_a_space(tmp_path: Path):
    said = {
        "00001": ["شیر\u200cبرنج داریم"],
        "00002": ["شیربرنج پختم"],
        "00003": ["شیر برنج خوردم"],
    }
    keep(tmp_path / "films", said)
    look(tmp_path, "--meaning", "milk")

    assert record_of(tmp_path)["videos with the word"] == 1
    assert "choose no" in page_of(tmp_path)  # Only a person can see that this one is no milk.
