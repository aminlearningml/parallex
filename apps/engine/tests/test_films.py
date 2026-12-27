"""Do we get the lines of films once, and do they stay in their own place?

We wrote all lines here ourselves. No line from a film may be in Git.
"""

import json
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from parallex import cli
from parallex.corpus import Source
from parallex.films import keep_lines, lines, read_subtitles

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
