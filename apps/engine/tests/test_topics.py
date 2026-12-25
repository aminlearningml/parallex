"""Do we leave out the texts about some topics, and only those?"""

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from parallex.corpus import leave_out_topics

TOPICS = {"health": ["درمان", "عفونت"], "porn": ["پورن", "سکسی"]}
OTHER = "این هفته بازار شهر شلوغ بود و مردم برای خرید آمدند"


def leave_out(folder: Path, texts: list[tuple[str, str]]) -> list[dict]:
    rows = [
        {"text_id": str(number), "clean_text": text, "origin": origin}
        for number, (text, origin) in enumerate(texts)
    ]
    pq.write_table(pa.Table.from_pylist(rows).select(["text_id", "clean_text"]), folder / "t")
    marks = pa.Table.from_pylist(rows).select(["text_id", "origin"])
    pq.write_table(marks, folder / "fa.parquet")
    (folder / "fa.json").write_text('{"language": "fa"}')
    leave_out_topics(folder / "t", folder / "fa.parquet", TOPICS)
    return pq.read_table(folder / "fa.parquet").to_pylist()


def test_a_text_about_health_is_left_out(tmp_path: Path):
    rows = leave_out(tmp_path, [("درمان عفونت دندان", "native"), (OTHER, "native")])

    assert [row["origin"] for row in rows] == ["unchecked", "native"]
    assert [row["topic"] for row in rows] == ["health", None]


def test_a_porn_page_is_left_out(tmp_path: Path):
    rows = leave_out(tmp_path, [("فیلم سکسی پورن", "native")])

    assert (rows[0]["origin"], rows[0]["topic"]) == ("unchecked", "porn")


def test_one_health_word_is_not_enough(tmp_path: Path):
    rows = leave_out(tmp_path, [(OTHER + " درمان", "native")])

    assert rows[0]["origin"] == "native"


def test_two_health_words_in_a_long_text_are_not_enough(tmp_path: Path):
    rows = leave_out(tmp_path, [(" ".join([OTHER] * 20) + " درمان عفونت", "native")])

    assert rows[0]["origin"] == "native"


def test_a_translated_text_stays_translated(tmp_path: Path):
    rows = leave_out(tmp_path, [("درمان عفونت دندان", "translated")])

    assert rows[0]["origin"] == "translated"


def test_the_order_and_the_old_report_stay(tmp_path: Path):
    rows = leave_out(tmp_path, [(OTHER, "native")] * 50)
    report = json.loads((tmp_path / "fa.json").read_text())

    assert [row["text_id"] for row in rows] == [str(number) for number in range(50)]
    assert report["language"] == "fa"
    assert report["words we keep"] == 50 * len(OTHER.split())
