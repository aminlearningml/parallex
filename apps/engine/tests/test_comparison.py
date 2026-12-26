"""Do we compare words correctly? The numbers here are small enough to check by hand."""

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from parallex.comparison import compare

# These tests look inside the part on purpose, to check one small rule at a time.
from parallex.comparison.profiles import Language, Links, make_profile, self_match, similarity
from parallex.learning import count_neighbors

ALL = np.array([True, True, True])


def links(sites: int, *found: tuple[int, int, float]) -> Links:
    """Each link is: website, anchor, share."""
    site, anchor, share = zip(*found, strict=True) if found else ((), (), ())
    return Links(sites, np.array(site, int), np.array(anchor, int), np.array(share, float))


def test_a_common_word_says_little_and_a_rare_word_says_a_lot():
    # «و» is near «نان» in half of the uses, but it is near every word that often.
    by_chance = np.array([0.5, 0.001])
    bread = links(2, (0, 0, 1.0), (0, 1, 0.1), (1, 1, 0.1))

    va, berenj = make_profile(bread, by_chance)

    assert va == 0
    assert berenj == pytest.approx(np.log((0.2 + 0.5 * 0.001) / 2.5 / 0.001))


def test_less_than_by_chance_is_zero_and_an_unseen_anchor_too():
    profile = make_profile(links(100), np.array([0.5, 0.0]))

    assert profile.tolist() == [0, 0]


def test_one_lucky_website_cannot_make_a_link_as_strong_as_many():
    by_chance = np.array([0.01])
    one = make_profile(links(1, (0, 0, 0.5)), by_chance)
    many = make_profile(links(50, *[(site, 0, 0.5) for site in range(50)]), by_chance)

    assert one < many


def test_the_same_shape_gets_a_high_score():
    """The table from RFC-001: river, rain, father."""
    water, ab, madar = np.array([[2.1, 1.4, 0.0], [1.9, 1.6, 0.1], [0.0, 0.1, 2.5]])

    assert similarity(water, ab, ALL) > 0.9
    assert similarity(water, madar, ALL) < 0
    assert similarity(water, np.zeros(3), ALL) == 0  # A word we never saw


def test_a_word_with_too_little_text_does_not_match_itself():
    anchors = ["a", "b", "c", "d"]
    by_chance = np.full(4, 0.01)
    # The same two anchors on every website, or another anchor on each website.
    steady = links(40, *[(site, anchor, 0.5) for site in range(40) for anchor in (0, 1)])
    random = links(4, (0, 0, 0.5), (1, 1, 0.5), (2, 2, 0.5), (3, 3, 0.5))
    language = Language({"steady": steady, "random": random}, anchors, by_chance)

    assert self_match("steady", language, seed=1) > 0.99
    assert self_match("random", language, seed=1) < 0.4
    assert self_match("never seen", language, seed=1) == 0


TINY = {
    "en": ["the river water is cold", "cold rain water", "my mother and father", "mother father"],
    "fa": ["آب رودخانه سرد", "آب باران سرد", "مادر و پدر", "مادر پدر"],
}
FILLER = "something else " * 1000  # Without other words, every anchor looks common.
ANCHORS = {"en": ["river", "rain", "father", "water"], "fa": ["رودخانه", "باران", "پدر", "آب"]}
WORDS = {"en": ["water", "mother"], "fa": ["آب", "مادر"]}


def run_tiny(folder) -> list[dict]:
    """From texts to scores, the way a real run does it."""
    for language, sentences in TINY.items():
        texts = folder / f"{language}.parquet"
        source = {"corpus_version": "test@1", "license": "ODC-By 1.0", "origin": "unchecked"}
        rows = [
            {"text_id": str(place), "site": f"{place}.com", "clean_text": sentence, **source}
            for place, sentence in enumerate([*sentences, FILLER])
        ]
        pq.write_table(pa.Table.from_pylist(rows), texts)
        count_neighbors(texts, WORDS[language], ANCHORS[language], folder / "links" / language)
    compare(folder / "links", WORDS["en"], WORDS["fa"], 1, folder / "scores.parquet")
    return pq.read_table(folder / "scores.parquet").to_pylist()


def test_from_texts_to_the_right_answer(tmp_path):
    first = {row["en_word"]: row["fa_word"] for row in run_tiny(tmp_path) if row["rank"] == 1}

    assert first == {"water": "آب", "mother": "مادر"}


def test_the_same_run_gives_the_same_scores(tmp_path):
    assert run_tiny(tmp_path) == run_tiny(tmp_path)


def test_the_pair_we_test_is_hidden(tmp_path):
    """«water» is also an anchor. If it could see itself, a repeated word would win by itself."""
    before = run_tiny(tmp_path)
    for language in ("en", "fa"):
        file = tmp_path / "links" / language / "links.parquet"
        rows = pq.read_table(file).to_pylist()
        word = WORDS[language][0]
        own = [
            {"word": word, "site": f"{site}.com", "anchor_id": 3, "share": 1.0} for site in (0, 1)
        ]
        pq.write_table(pa.Table.from_pylist(rows + own), file)
    compare(tmp_path / "links", WORDS["en"], WORDS["fa"], 1, tmp_path / "scores.parquet")
    after = pq.read_table(tmp_path / "scores.parquet").to_pylist()

    def score(rows):
        return next(r["score"] for r in rows if (r["en_word"], r["fa_word"]) == ("water", "آب"))

    assert score(after) == pytest.approx(score(before))


def test_equal_scores_never_look_like_a_win(tmp_path):
    run_tiny(tmp_path)
    compare(tmp_path / "links", ["never"], WORDS["fa"], 1, tmp_path / "scores.parquet")

    assert pq.read_table(tmp_path / "scores.parquet")["rank"].to_pylist() == [2, 2]
