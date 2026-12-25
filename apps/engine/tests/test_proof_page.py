"""Is the page to read honest and safe, and does the test with known reasons hide its answers?"""

from pathlib import Path

import pytest
from test_evidence import BREAD, pick
from test_evidence import corpus as corpus  # A fixture: pytest finds it by its name here.
from test_exam import make_world

from parallex.evals import find_known_reasons, pick_known_reasons
from parallex.evidence import Found, Gap, Pair, write_page

OTHER = Pair(("نان",), "آب")


def page_of(found: Found, folder: Path, read: int = 10, longest: int = 60) -> str:
    gap = Gap("en", BREAD, found, OTHER, Found(websites=2, word_websites=1500))
    write_page([gap], read=read, other=5, longest=longest, file=folder / "page.html")
    return (folder / "page.html").read_text(encoding="utf-8")


def test_the_two_words_are_marked_in_the_sentence(corpus, tmp_path: Path):
    page = page_of(pick(corpus(("a.com", "Hi. Fresh bread, cold water! Bye."))), tmp_path)

    assert '<p>Fresh <mark>bread</mark>, cold <mark class="bridge">water</mark>!</p>' in page
    assert "Hi." in page and "Bye." in page and "a.com" in page


def test_it_says_how_many_websites_have_it_in_both_languages(corpus, tmp_path: Path):
    files = corpus(("a.com", "Bread and water."), ("b.com", "Only bread."))
    page = page_of(pick(files), tmp_path)

    assert "on 1 of the 2 websites" in page
    assert "on 2 of the 1,500 websites" in page


@pytest.mark.parametrize("other", [0, 5])
def test_sentences_from_the_other_language_only_when_asked(corpus, tmp_path: Path, other: int):
    found = pick(corpus(("a.ir", "نان و آب."), language="fa"), OTHER)
    gap = Gap("en", BREAD, Found(), OTHER, found)
    write_page([gap], read=10, other=other, longest=60, file=tmp_path / "page.html")

    assert ("In Persian" in (tmp_path / "page.html").read_text("utf-8")) == (other > 0)


def test_code_in_a_sentence_is_only_text(corpus, tmp_path: Path):
    text = '<script>alert(1)</script> bread & <a href="x">water</a>'
    page = page_of(pick(corpus(("a.com", text))), tmp_path)

    assert "<script" not in page and "<a href" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt; <mark>bread</mark> &amp;" in page


def test_the_sentences_for_later_stay_hidden(corpus, tmp_path: Path):
    files = corpus(*[(f"{n}.com", f"Bread and water {'very ' * n}cold.") for n in range(5)])
    found = pick(files)
    page = page_of(found, tmp_path, read=3)

    assert [one.site in page for one in found.sentences] == [True, True, True, False, False]


def test_a_long_sentence_is_cut_around_its_two_words(corpus, tmp_path: Path):
    text = f"{'before ' * 50}bread with water{' after' * 50}."
    page = page_of(pick(corpus(("a.com", text))), tmp_path, longest=9)

    expected = '… before before before <mark>bread</mark> with <mark class="bridge">water</mark>'
    assert f"<p>{expected} after after after …</p>" in page


def test_a_known_reason_is_a_word_that_we_took_away(tmp_path: Path):
    ideas, used, _ = make_world(tmp_path)
    known = find_known_reasons(ideas, used, size=2.0, draws=20)

    assert len({(one.idea, one.gone) for one in known}) == 22
    for one in known:
        assert one.gone not in one.en + one.fa
        assert [one.gone] in used[one.idea].en + used[one.idea].fa


def test_ten_known_reasons_by_chance_and_each_word_once(tmp_path: Path):
    ideas, used, _ = make_world(tmp_path)
    known = find_known_reasons(ideas, used, size=2.0, draws=20) * 2
    everything = [True] * len(known)
    chosen = pick_known_reasons(known, everything, seed=1)

    assert len({(known[n].idea, known[n].gone) for n in chosen}) == 10
    assert chosen == pick_known_reasons(known, everything, seed=1)
    assert chosen != pick_known_reasons(known, everything, seed=2)


def test_with_too_few_sentences_a_gap_is_not_asked(tmp_path: Path):
    ideas, used, _ = make_world(tmp_path)
    known = find_known_reasons(ideas, used, size=2.0, draws=20)

    with pytest.raises(SystemExit, match="Only 9 gaps"):
        pick_known_reasons(known, [n < 9 for n in range(len(known))], seed=1)
