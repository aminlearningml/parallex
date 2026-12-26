"""Do we pick real sentences, by chance, and only one per website?"""

from dataclasses import replace
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from parallex.corpus import clean, find_words, mark_phrases, read_cards
from parallex.evidence import Found, Pair, pick_sentences, write_sentences

LISTS = Path(__file__).parent.parent / "word-lists"
BREAD = Pair(("bread",), "water")


@pytest.fixture
def corpus(tmp_path: Path):
    """Writes a tiny corpus. Each text is a website and its words, and maybe an origin."""

    def write(*texts: tuple, language: str = "en") -> dict:
        rows, origins = [], []
        for number, (site, text, *origin) in enumerate(texts):
            rows.append(
                {
                    "text_id": f"id-{number}",
                    "site": site,
                    "url": f"https://{site}/{number}",
                    "license": "ODC-By 1.0",
                    "corpus_version": "test@1",
                    "text": text,
                    "clean_text": clean(text, language),
                }
            )
            origins.append({"text_id": f"id-{number}", "origin": origin[0] if origin else "native"})
        files = {"texts": tmp_path / "texts.parquet", "origins": tmp_path / "origins.parquet"}
        pq.write_table(pa.Table.from_pylist(rows), files["texts"])
        pq.write_table(pa.Table.from_pylist(origins), files["origins"])
        return files | {"language": language}

    return write


def pick(files: dict, pair: Pair = BREAD, most: int = 23, seed: int = 1, **more) -> Found:
    return pick_sentences(**files, pairs=[pair], most=most, seed=seed, **more)[0]


def sentences(found: Found) -> list[str]:
    return [one.sentence for one in found.sentences]


def test_a_persian_sentence_stays_as_it_was_written(corpus):
    text = "سلام! مادرم نان‌ تازه و آبِ خنك آورد. بعد رفت."
    found = pick(corpus(("a.ir", text), language="fa"), Pair(("نان",), "آب"))

    # The half-space, the vowel sign and the Arabic ك are still there.
    assert sentences(found) == ["مادرم نان‌ تازه و آبِ خنك آورد."]
    assert (found.sentences[0].before, found.sentences[0].after) == ("سلام!", "بعد رفت.")


def test_every_sentence_has_its_source(corpus):
    one = pick(corpus(("a.com", "Hi. Bread and water. Bye."))).sentences[0]

    assert (one.text_id, one.site, one.url) == ("id-0", "a.com", "https://a.com/0")
    assert (one.license, one.corpus_version) == ("ODC-By 1.0", "test@1")
    assert (one.word, one.start, one.end) == ("bread", 4, 20)


def test_both_words_must_be_in_the_sentence(corpus):
    found = pick(corpus(("a.com", "I like bread. Water is wet.")))

    assert found.sentences == []
    assert found.websites == 1  # We did count it, because the two words are near each other.


@pytest.mark.parametrize(("between", "is_near"), [("a b c d", True), ("a b c d e", False)])
def test_near_is_the_same_as_when_we_count(corpus, between: str, is_near: bool):
    found = pick(corpus(("a.com", f"bread {between} water")))

    assert bool(found.sentences) == is_near


def test_one_sentence_per_website(corpus):
    busy = [("busy.com", f"Bread with water, number {letter}.") for letter in "abcdefgh"]
    found = pick(corpus(*busy, ("quiet.com", "Water for bread.")))

    assert sorted(one.site for one in found.sentences) == ["busy.com", "quiet.com"]
    assert (found.websites, found.word_websites) == (2, 2)


def test_a_copy_on_another_website_counts_once(corpus):
    found = pick(corpus(("a.com", "Bread and water!"), ("b.com", "One. Bread and water. Two.")))

    assert len(found.sentences) == 1


def test_a_website_with_a_copy_can_still_give_another_sentence(corpus):
    copy, other = "Bread and water.", "Water makes bread soft."
    found = pick(corpus(("a.com", copy), ("b.com", copy), ("b.com", other), ("c.com", copy)))

    assert set(sentences(found)) == {copy, other}


def test_only_native_texts(corpus):
    found = pick(
        corpus(("a.com", "Bread and water.", "translated"), ("b.com", "Water, bread.", "unchecked"))
    )

    assert found == Found()


def test_the_order_is_random_but_never_changes(corpus):
    files = corpus(*[(f"{n}.com", f"Bread and water {'very ' * n}cold.") for n in range(120)])
    first = sentences(pick(files))

    assert len(first) == 23
    assert first == sentences(pick(files))
    assert first != sentences(pick(files, seed=2))
    # Another pair on the list, or a longer list of sentences, doesn't change it either.
    both = pick_sentences(**files, pairs=[Pair(("cold",), "water"), BREAD], most=60, seed=1)
    assert sentences(both[1])[:23] == first
    assert len(both[1].sentences) == 60  # More than we read at once


def test_other_forms_and_several_words(corpus):
    files = corpus(("a.com", "Two breads, water."), ("b.com", "A bun in water."))
    found = pick(files, Pair(("bread", "bun"), "water"), forms={"breads": "bread"})

    assert {one.word for one in found.sentences} == {"bread", "bun"}


def test_a_phrase_is_shown_as_a_whole(corpus, tmp_path: Path):
    files = corpus(("a.ir", "مادر تو را دوست دارم."), ("b.ir", "دوست مادر من."), language="fa")
    mark_phrases(files["texts"], "fa", read_cards(LISTS, "fa"), tmp_path / "phrases")
    phrases = tmp_path / "phrases" / "fa.parquet"

    (love,) = pick(files, Pair(("دوست داشتن",), "مادر"), phrases=phrases).sentences
    assert love.sentence[love.word_start - love.start : love.word_end - love.start] == "دوست دارم"
    friends = pick(files, Pair(("دوست",), "مادر"), phrases=phrases)
    assert sentences(friends) == ["دوست مادر من."]


def test_no_pairs(corpus):
    assert pick_sentences(**corpus(("a.com", "Hi.")), pairs=[], most=23, seed=1) == []


def test_we_stop_when_the_words_are_not_where_we_counted_them(corpus):
    files = corpus(("a.com", "Bread and water."))

    with pytest.raises(ValueError, match="can't find the words of id-0"):
        pick(files, find_foreign=lambda text: [(0, 1)])


@pytest.mark.parametrize(
    ("language", "text"),
    [
        ("fa", "كتاب‌هاي گَرم، ســلام؛ خانۀ ۱۲ ما"),
        ("en", "İstanbul isn't FAR, 2 Kelvin: 5K"),
        ("en", "word " * 5000),  # Longer than we use
    ],
)
def test_the_places_belong_to_the_clean_words(language: str, text: str):
    words = find_words(text, language)

    assert " ".join(word for word, _, _ in words) == clean(text, language)
    assert all(clean(text[start:end], language) == word for word, start, end in words[:5])


def test_the_places_skip_what_we_left_out():
    assert find_words("one two three", "en", [(4, 7)]) == [("one", 0, 3), ("three", 8, 13)]


def test_real_sentences_are_saved(corpus, tmp_path: Path):
    files = corpus(("a.com", "Hi. Bread and water. Bye."))
    write_sentences(
        **files, pairs=[BREAD], found=[pick(files)], file=tmp_path / "out/proofs.parquet"
    )

    (row,) = pq.read_table(tmp_path / "out/proofs.parquet").to_pylist()
    assert (row["words"], row["bridge"], row["place"]) == (["bread"], "water", 1)
    assert row["sentence"] == "Bread and water."


@pytest.mark.parametrize(
    "change",
    [
        {"sentence": "Bread and Water."},  # One letter
        {"sentence": ""},
        {"start": 3},
        {"before": "Hello."},
        {"text_id": "id-9"},
        {"license": "CC0"},
        {"url": "https://b.com"},
    ],
)
def test_one_wrong_sentence_stops_everything(corpus, tmp_path: Path, change: dict):
    files = corpus(("a.com", "Hi. Bread and water. Bye."), ("b.com", "Water, bread."))
    found = pick(files)
    place = [one.site for one in found.sentences].index("a.com")
    found.sentences[place] = replace(found.sentences[place], **change)

    with pytest.raises(ValueError, match="not in our corpus"):
        write_sentences(**files, pairs=[BREAD], found=[found], file=tmp_path / "proofs.parquet")
    assert not (tmp_path / "proofs.parquet").exists()


def test_a_text_that_is_no_longer_native_is_refused(corpus, tmp_path: Path):
    found = pick(corpus(("a.com", "Bread and water.")))
    files = corpus(("a.com", "Bread and water.", "translated"))

    with pytest.raises(ValueError, match="marked translated"):
        write_sentences(**files, pairs=[BREAD], found=[found], file=tmp_path / "proofs.parquet")
