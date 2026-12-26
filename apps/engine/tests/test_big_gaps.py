"""The three tests for big gaps in the practice run (RFC-004). All words here are made up."""

from pathlib import Path

import pytest
from test_exam import make_world
from test_ideas import practice_world

from parallex.comparison import BothWays, Idea, Ideas
from parallex.evals import judge_big_gaps, table_of_big_gaps, try_big_gaps

RULE = {"size": 2.0, "draws": 20}


def test_with_words_that_fit_everything_passes(tmp_path: Path):
    _, asked, _ = make_world(tmp_path / "used")
    _, pairs = practice_world(tmp_path / "practice")
    ideas, words = (BothWays(Ideas(tmp_path / name, seed=1)) for name in ("used", "practice"))

    everyday = try_big_gaps(words, pairs, {}, **RULE)
    used = try_big_gaps(ideas, [], asked, **RULE)

    assert everyday["a word against itself"] == {"en": 0, "fa": 0}
    assert everyday["an everyday pair"] == {"en": 0, "fa": 0}
    assert (used["missing jobs noticed"], used["missing jobs"]) == (22, 22)
    assert list(judge_big_gaps(everyday).values()) == [True, True, None]
    assert list(judge_big_gaps(used).values()) == [None, None, True]


def test_everyday_words_with_many_big_gaps_fail(tmp_path: Path):
    _, pairs = practice_world(tmp_path)
    ideas = BothWays(Ideas(tmp_path, seed=1))
    mixed_up = [(en, fa) for (en, _), (_, fa) in zip(pairs, pairs[1:], strict=False)]

    result = try_big_gaps(ideas, mixed_up, {}, **RULE)

    assert result["an everyday pair"] == {"en": 3, "fa": 3}
    assert result["everyday pairs with a big gap"] == 1
    assert judge_big_gaps(result)["Big gaps: few enough in everyday words"] is False


def test_a_rule_that_never_finds_anything_fails(tmp_path: Path):
    _, asked, _ = make_world(tmp_path)
    ideas = BothWays(Ideas(tmp_path, seed=1))

    result = try_big_gaps(ideas, [], asked, size=99, draws=20)

    assert result["missing jobs noticed"] == 0
    assert judge_big_gaps(result)["Big gaps: notices most jobs that we took away"] is False


@pytest.mark.parametrize(("noticed", "passed"), [(24, True), (23, False)])
def test_we_must_notice_24_of_34_jobs(noticed: int, passed: bool):
    nothing = {"en": 0.0, "fa": 0.0}
    result = {
        "a word against itself": nothing,
        "an everyday pair": nothing,
        "missing jobs": 34,
        "missing jobs noticed": noticed,
    }

    assert judge_big_gaps(result)["Big gaps: notices most jobs that we took away"] is passed


def test_a_word_that_differs_from_itself_only_by_luck_has_no_big_gap(tmp_path: Path):
    practice_world(tmp_path)
    ideas = BothWays(Ideas(tmp_path, seed=1))

    assert ideas.big_gaps_with_itself("en", "en1", **RULE) == 0
    assert ideas.big_gaps_with_itself("en", "never seen", **RULE) == 0


def test_the_sheet_shows_what_is_ordinary_next_to_each_idea(tmp_path: Path):
    _, asked, _ = make_world(tmp_path)
    ideas = BothWays(Ideas(tmp_path, seed=1))
    forgotten = Idea([["en0"]], [["fa0x"]])
    chosen = {"whole": asked["idea 0"], "unclear": Idea([["en0"]], [["never seen"]])}
    result = try_big_gaps(ideas, [], chosen, **RULE)
    result["ideas"]["forgotten"] = show(ideas, forgotten)
    result["an everyday pair"] = {"en": 0.9, "fa": 0.8}

    lines = table_of_big_gaps(result)

    assert "| **An everyday pair, for comparison** | **1.7** | | |" in lines
    assert "| whole | 0 |  |  |" in lines
    assert "| unclear | can't tell | can't tell | can't tell |" in lines
    # fa0x does only one of the two jobs. So it lacks the other, and its own stands out more.
    assert "| forgotten | 2 | en-a1 | fa-a0 |" in lines


def show(ideas: BothWays, idea: Idea) -> dict:
    return try_big_gaps(ideas, [], {"one": idea, "two": idea}, **RULE)["ideas"]["one"]
