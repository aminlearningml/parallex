"""Does the program learn what translated texts look like, and is it careful?"""

import json
import random
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from parallex.corpus import mark_native
from parallex.learning import count_neighbors

# Two ways of writing. The real difference is much smaller, but here we want to see the rule.
NATIVE = "به گزارش خبرنگار ما مدیر کل استان گفت این طرح با حضور مردم شهر اجرا شد".split()
FOREIGN = "شما می توانید این ویژگی را در دستگاه خود فعال کنید اگر به آن نیاز دارید".split()


def build(folder: Path, short: bool = False) -> tuple[Path, Path]:
    """120 websites: 40 name a translator, 40 look the same but don't say it, 40 are native."""
    chance = random.Random(1)
    texts, origins = [], []
    for number in range(120):
        kind = ("translator", "hidden", "native")[number % 3]
        words = chance.choices(NATIVE if kind == "native" else FOREIGN, k=10 if short else 100)
        texts.append(
            {
                "text_id": str(number),
                "site": f"{kind}{number}.ir",
                "clean_text": " ".join(words),
                "corpus_version": "test@1",
                "license": "ODC-By 1.0",
                "origin": "unchecked",
            }
        )
        sign = "translator" if kind == "translator" else None
        origin = "translated" if sign else "unchecked"
        origins.append({"text_id": str(number), "origin": origin, "sign": sign})
    schema = pa.schema([(name, pa.string()) for name in ("text_id", "origin", "sign")])
    pq.write_table(pa.Table.from_pylist(texts), folder / "fa.parquet")
    (folder / "origins").mkdir()
    pq.write_table(pa.Table.from_pylist(origins, schema), folder / "origins" / "fa.parquet")
    (folder / "origins" / "fa.json").write_text("{}")
    return folder / "fa.parquet", folder / "origins" / "fa.parquet"


def marks(origins: Path) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {"translator": set(), "hidden": set(), "native": set()}
    for number, row in enumerate(pq.read_table(origins).to_pylist()):
        found[("translator", "hidden", "native")[number % 3]].add(row["origin"])
    return found


def test_only_what_does_not_look_translated_becomes_native(tmp_path: Path):
    texts, origins = build(tmp_path)
    mark_native(texts, origins, ["translator"], [], seed=1)
    found = marks(origins)

    assert found["native"] == {"native"}
    assert found["translator"] == {"translated"}
    assert "translated" not in found["hidden"]  # We suspect these, but we can't prove it.
    hidden = [row["origin"] for row in pq.read_table(origins).to_pylist()[1::3]]
    assert hidden.count("unchecked") >= 30


def test_a_short_text_is_never_native(tmp_path: Path):
    texts, origins = build(tmp_path)
    table = pq.read_table(texts).to_pylist()
    table[2]["clean_text"] = "این طرح اجرا شد"
    pq.write_table(pa.Table.from_pylist(table), texts)
    mark_native(texts, origins, ["translator"], [], seed=1)

    assert pq.read_table(origins).to_pylist()[2]["origin"] == "unchecked"


def test_a_foreign_publisher_is_never_native(tmp_path: Path):
    texts, origins = build(tmp_path)
    table = pq.read_table(texts).to_pylist()
    table[2]["site"] = "farsi.euronews.com"
    table[5]["site"] = "noteuronews.com"
    pq.write_table(pa.Table.from_pylist(table), texts)
    report = mark_native(texts, origins, ["translator"], ["euronews.com"], seed=1)
    marked = pq.read_table(origins).to_pylist()

    assert marked[2]["origin"] == "unchecked"
    assert marked[5]["origin"] == "native"
    assert report["from foreign publishers"] == 1


def test_the_same_run_gives_the_same_marks(tmp_path: Path):
    texts, origins = build(tmp_path)
    mark_native(texts, origins, ["translator"], [], seed=1)
    first = pq.read_table(origins).to_pylist()
    mark_native(texts, origins, ["translator"], [], seed=1)

    assert pq.read_table(origins).to_pylist() == first


def test_it_stops_when_there_is_too_little_to_learn_from(tmp_path: Path):
    texts, origins = build(tmp_path, short=True)

    with pytest.raises(ValueError, match="too few texts"):
        mark_native(texts, origins, ["translator"], [], seed=1)


def test_learning_counts_only_the_native_texts(tmp_path: Path):
    texts, origins = build(tmp_path)
    mark_native(texts, origins, ["translator"], [], seed=1)
    folder = tmp_path / "links"
    count_neighbors(texts, ["شهر", "دستگاه"], ["مردم"], folder, origins=origins)
    sites = {row["site"] for row in pq.read_table(folder / "uses.parquet").to_pylist()}
    report = json.loads((folder / "report.json").read_text(encoding="utf-8"))

    assert not any(site.startswith("translator") for site in sites)
    assert any(site.startswith("native") for site in sites)
    assert report["origin"] == "native"


def test_origins_of_other_texts_are_refused(tmp_path: Path):
    texts, origins = build(tmp_path)
    pq.write_table(pq.read_table(origins).slice(0, 100), origins)

    with pytest.raises(ValueError, match="misses 20 texts"):
        count_neighbors(texts, ["شهر"], ["مردم"], tmp_path / "links", origins=origins)


def test_personal_texts_are_judged_by_what_the_main_texts_teach(tmp_path: Path):
    texts, origins = build(tmp_path)
    before = origins.read_bytes()
    (tmp_path / "personal").mkdir()
    personal, marked = build(tmp_path / "personal")
    # Only four personal texts name their translator. Alone, that is too little to learn from.
    table = pq.read_table(marked).to_pylist()
    for row in table[12:]:
        row["sign"] = None
    pq.write_table(pa.Table.from_pylist(table), marked)
    with pytest.raises(ValueError, match="too few texts"):
        mark_native(personal, marked, ["translator"], [], seed=1)

    report = mark_native(personal, marked, ["translator"], [], seed=1, learn_from=(texts, origins))
    found = [row["origin"] for row in pq.read_table(marked).to_pylist()]

    assert set(found[2::3]) == {"native"}
    assert found[0] == "translated"
    assert found[1::3].count("unchecked") >= 30
    assert report["learned from"] == 40
    assert report["name a translator"] == 4
    assert report["of these, look native"] <= 1
    assert origins.read_bytes() == before  # The marks of the main texts don't change.


def test_learning_from_the_same_texts_gives_the_same_marks(tmp_path: Path):
    texts, origins = build(tmp_path)
    alone = mark_native(texts, origins, ["translator"], [], seed=1)
    first = pq.read_table(origins).to_pylist()
    same = mark_native(texts, origins, ["translator"], [], seed=1, learn_from=(texts, origins))

    assert pq.read_table(origins).to_pylist() == first
    assert same["limit of the score"] == alone["limit of the score"]
