"""Ideas with several words: is something missing only if every word lacks it? (RFC-003)"""

import json
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from parallex.comparison import Idea, Ideas
from parallex.evals import judge_made_up_words, table_of_made_up_words, try_made_up_words

SITES = 40


def make_ideas(folder: Path, anchors: dict[str, list[str]], words: dict[str, dict]) -> Ideas:
    """`words` says how each word is used: {word: ({anchor: share}, uses on a website)}.

    Every word is on 40 websites. A word that starts with «rare» is on 2, each with another anchor.
    """
    for language, found in words.items():
        links, uses = [], []
        for word, (near, times) in found.items():
            for site in range(2 if word.startswith("rare") else SITES):
                uses.append({"word": word, "site": f"{site:02}.com", "uses": times})
                for place, (anchor, share) in enumerate(near.items()):
                    if word.startswith("rare") and place != site:
                        continue
                    anchor_id = anchors[language].index(anchor)
                    links.append(
                        {"word": word, "site": f"{site:02}.com", "anchor_id": anchor_id}
                        | {"share": share}
                    )
        there = folder / language
        there.mkdir(parents=True)
        common = [
            {"anchor_id": n, "word": word, "uses": 1000} for n, word in enumerate(anchors[language])
        ]
        for name, rows in {"links": links, "uses": uses, "anchor_uses": common}.items():
            pq.write_table(pa.Table.from_pylist(rows), there / f"{name}.parquet")
        report = {"words in the texts": 1_000_000, "words on each side": 5}
        (there / "report.json").write_text(json.dumps(report))
    return Ideas(folder, seed=1)


HEART_ANCHORS = {"en": ["blood", "love", "table"], "fa": ["خون", "عشق", "میز"]}


@pytest.fixture
def heart(tmp_path: Path) -> Ideas:
    """The example of RFC-003: «heart» does two jobs, قلب and دل do one each."""
    words = {
        "en": {"heart": ({"blood": 0.1, "love": 0.1}, 2)},
        "fa": {
            "قلب": ({"خون": 0.2}, 1),
            "دل": ({"عشق": 0.2}, 1),
            "rare": ({"خون": 0.5, "میز": 0.5}, 1),
        },
    }
    return make_ideas(tmp_path, HEART_ANCHORS, words)


def test_with_one_word_love_looks_missing_and_with_both_it_does_not(heart: Ideas):
    with_one = heart.gaps(Idea([["heart"]], [["قلب"]]), has="en")
    with_both = heart.gaps(Idea([["heart"]], [["قلب"], ["دل"]]), has="en")

    assert with_one[1] > 2  # «love»
    assert (with_both <= 0).all()


def test_a_word_with_one_of_the_two_jobs_does_not_look_like_a_difference(heart: Ideas):
    """قلب does one job, so its link to blood looks stronger than the one of «heart»."""
    alone = heart.gaps(Idea([["heart"]], [["قلب"]]), has="fa")
    together = heart.gaps(Idea([["heart"]], [["قلب"], ["دل"]]), has="fa")

    assert alone[0] > 0.5
    assert together == pytest.approx([0, 0, 0], abs=1e-9)


def test_a_loud_word_does_not_have_more_of_everything(tmp_path: Path):
    """«loud» stands out for the same two anchors as «quiet», but all its links are stronger."""
    words = {
        "en": {"loud": ({"blood": 0.5, "love": 0.5}, 1)},
        "fa": {"quiet": ({"خون": 0.02, "عشق": 0.02}, 1)},
    }
    ideas = make_ideas(tmp_path, HEART_ANCHORS, words)
    idea = Idea([["loud"]], [["quiet"]])

    assert (ideas.strength("en", ["loud"]) - ideas.strength("fa", ["quiet"]))[:2].min() > 1
    assert ideas.gaps(idea, has="en") == pytest.approx([0, 0, 0], abs=1e-9)
    assert ideas.misfit(idea) == pytest.approx(0, abs=1e-9)


def test_a_word_without_links_lacks_everything(heart: Ideas):
    assert heart.gaps(Idea([["heart"]], [["never seen"]]), has="en")[0] > 1


def test_a_word_we_see_too_little_of_means_that_we_cannot_tell(heart: Ideas):
    idea = Idea([["heart"]], [["قلب"], ["rare"]])

    assert heart.unclear(idea, has="en", limit=0.4) == ["rare"]
    assert heart.unclear(Idea([["heart"]], [["قلب"], ["never seen"]]), "en", 0.4) == ["never seen"]
    assert heart.unclear(Idea([["heart"]], [["قلب"], ["دل"]]), "en", 0.4) == []


def test_the_words_of_an_idea_are_never_a_bridge_to_it(tmp_path: Path):
    words = {"en": {"blood": ({"blood": 0.5}, 1)}, "fa": {"قلب": ({"عشق": 0.5}, 1)}}
    ideas = make_ideas(tmp_path, HEART_ANCHORS, words)

    gaps = ideas.gaps(Idea([["blood"]], [["قلب"]]), has="en")

    assert np.isnan(gaps[0])
    assert not (gaps > 0).any()


def test_a_website_that_uses_both_words_counts_once(tmp_path: Path):
    """On each website: 1 use with blood near it, and 3 uses of the other word without."""
    words = {
        "en": {"one": ({"blood": 1.0}, 1), "two": ({"love": 0.5}, 3), "same": ({"blood": 0.25}, 4)},
        "fa": {"قلب": ({"خون": 0.2}, 1)},
    }
    ideas = make_ideas(tmp_path, HEART_ANCHORS, words)

    together = ideas.strength("en", ["one", "two"])

    assert together[0] == pytest.approx(ideas.strength("en", ["same"])[0])
    # The order of the words, or saying one twice, changes nothing.
    assert ideas.strength("en", ["two", "one", "two"]) == pytest.approx(together)


def practice_world(folder: Path) -> tuple[Ideas, list[tuple[str, str]]]:
    """8 practice pairs. Each has three anchors of its own, the same ones in both languages.

    Half of the words are used 6 times as often. So in a glued word, the other one gets weak.
    """
    pairs = [(f"en{n}", f"fa{n}") for n in range(8)]
    anchors = {language: [f"{language}-a{n}" for n in range(24)] for language in ("en", "fa")}
    words = {
        language: {
            f"{language}{n}": (
                {f"{language}-a{3 * n + step}": 0.3 for step in range(3)},
                1 if n % 2 else 6,
            )
            for n in range(8)
        }
        for language in ("en", "fa")
    }
    return make_ideas(folder, anchors, words), pairs


def test_the_rule_passes_the_test_with_made_up_words(tmp_path: Path):
    ideas, pairs = practice_world(tmp_path)

    result = try_made_up_words(ideas, pairs, seed=1)

    assert list(judge_made_up_words(result).values()) == [True, True]
    assert result["sizes"]["0.5"]["en, one word"]["false gaps"] == 3  # The job it doesn't do
    assert result["sizes"]["0.5"]["en, the rule"]["false gaps"] == 0
    assert result == try_made_up_words(ideas, pairs, seed=1)
    assert "| 0.5 | en, the rule | 0.0 | 100% |" in table_of_made_up_words(result)


def test_a_rule_that_never_finds_anything_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    ideas, pairs = practice_world(tmp_path)
    real = Ideas.gaps

    def blind(self, idea, has):
        gaps = real(self, idea, has)
        return gaps - 100 if len(idea.fa) > 1 else gaps

    monkeypatch.setattr(Ideas, "gaps", blind)
    fewer, finds = judge_made_up_words(try_made_up_words(ideas, pairs, seed=1)).values()

    assert fewer is True  # It looks careful,
    assert finds is False  # but it sees nothing.


def test_a_rule_that_only_looks_at_one_word_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    ideas, pairs = practice_world(tmp_path)
    real = Ideas.gaps
    monkeypatch.setattr(
        Ideas, "gaps", lambda self, idea, has: real(self, Idea(idea.en, idea.fa[:1]), has)
    )

    fewer, _ = judge_made_up_words(try_made_up_words(ideas, pairs, seed=1)).values()

    assert fewer is False


def test_with_too_few_pairs_we_cannot_tell(tmp_path: Path):
    ideas, pairs = practice_world(tmp_path)

    result = judge_made_up_words(try_made_up_words(ideas, pairs[:2], seed=1))

    assert list(result.values()) == [None, None]
