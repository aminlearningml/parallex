"""Does the Engine list the meanings of a word, and join them with one rule?

We wrote this tiny dictionary ourselves, in the form of the real one.
"""

import bz2
import hashlib
from io import BytesIO
from pathlib import Path

import pytest

from parallex import cli
from parallex.dictionary import (
    Copy,
    Meaning,
    build_dictionary,
    copying,
    download,
    normal_meaning,
    read_dictionary,
)
from parallex.dictionary.pages import read_pages
from parallex.dictionary.wiki_text import plain_text

SEAT = """==English==
===Noun===
# A thing to [[sit]] on.
{{trans-top|id=Q1|thing to sit on}}{{multitrans|data=
* French: {{t+|fr|siège}}
* Persian: {{tt+|fa|صَنْدَلی}}, {{t|fa-ira|جا}}
}}
{{trans-bottom}}
{{trans-top-see|place in a {{l|en|parliament}}|chair|bench}}
* Persian: {{t+|fa-cls|كرسی}}
{{trans-bottom}}
{{trans-top|a place where somebody can be}}
* Persian: {{t|fa|جا}}
{{trans-bottom}}
{{trans-top|part of trousers}}
* French: {{t|fr|fond}}
{{trans-bottom}}
{{checktrans-top}}
* Persian: {{t|fa|غلط}}
{{trans-bottom}}
{{trans-top|Translations to be checked}}
* Persian: {{t|fa|غلط}}
{{trans-bottom}}

==French==
{{trans-top|not English}}
* Persian: {{t|fa|غلط}}
{{trans-bottom}}"""
MILK = """==Arabic==
# [[wrong]]
==Persian==
===Etymology 1===
# {{lb|fa|[[food]]}} [[milk]]
#: {{ux|fa|شیر خوردم|I drank milk}}
## a part of the meaning above
===Etymology 2===
# [[lion|a lion]] {{gloss|the animal}}
# {{lb|fa|figurative|_|or|[[food]]}} [[brave]] person, [[lion]]
===Etymology 3===
# [[tap]], '''[[faucet]]'''

==Urdu==
# [[wrong]]"""


def page(title: str, text: str, kind: int = 0) -> str:
    for sign, safe in (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;")):
        text = text.replace(sign, safe)
    return (
        f"<page><title>{title}</title><ns>{kind}</ns>"
        f'<revision><text bytes="1" xml:space="preserve">{text}</text></revision></page>\n'
    )


def pack(*pieces: str) -> bytes:
    """As the real file: many small packed pieces in one row."""
    return b"".join(bz2.compress(piece.encode()) for piece in ("<mediawiki>", *pieces, "</end>"))


def copy_of(content: bytes) -> Copy:
    return Copy(
        name="Tiny Wiktionary",
        version="1",
        address="https://example.org/1/tiny.xml.bz2",
        sha1=hashlib.sha1(content).hexdigest(),
        license="CC BY-SA 4.0",
    )


def make(folder: Path, *pieces: str) -> tuple[dict, dict]:
    file = folder / "tiny.xml.bz2"
    file.write_bytes(content := pack(*pieces))
    report = build_dictionary(copy_of(content), file, folder)
    return report, read_dictionary(folder)


def groups(meanings: list[Meaning]) -> list[int]:
    return [meaning.group for meaning in meanings]


# The meanings


def test_english_meanings_are_one_when_they_share_a_persian_translation(tmp_path: Path):
    _, dictionary = make(tmp_path, page("seat", SEAT))
    seat = dictionary["en", "seat"]

    assert [meaning.text for meaning in seat] == [
        "thing to sit on",
        "place in a parliament",
        "a place where somebody can be",
        "part of trousers",
    ]
    assert seat[0].leads_to == {"صندلی", "جا"}  # One spelling, without the small signs
    assert seat[1].leads_to == {"کرسی"}
    assert groups(seat) == [0, 1, 0, 3]  # Both the first and the third are جا.


def test_persian_meanings_are_one_when_they_link_to_the_same_english_word(tmp_path: Path):
    _, dictionary = make(tmp_path, page("شیر", MILK))
    milk = dictionary["fa", "شیر"]

    assert [meaning.text for meaning in milk] == [
        "(food) milk",
        "a lion (the animal)",
        "(figurative or food) brave person, lion",
        "tap, faucet",
    ]
    assert groups(milk) == [0, 1, 1, 3]  # The label "food" joins nothing.


def test_a_chain_of_shared_words_is_one_meaning(tmp_path: Path):
    text = "==Persian==\n# [[one]]\n# [[two]]\n# [[three]]\n# [[one]], [[two]]"
    _, dictionary = make(tmp_path, page("چند", text))

    assert groups(dictionary["fa", "چند"]) == [0, 0, 2, 0]


def test_the_normal_meaning_leads_to_our_word_in_the_other_language(tmp_path: Path):
    _, dictionary = make(tmp_path, page("seat", SEAT), page("شیر", MILK))

    assert normal_meaning(dictionary["en", "seat"], "کرسی") == 1
    assert normal_meaning(dictionary["fa", "شیر"], "lion") == 1
    assert normal_meaning(dictionary["fa", "شیر"], "tiger") is None  # Can't tell


def test_the_name_of_a_place_leads_to_its_english_name(tmp_path: Path):
    _, dictionary = make(tmp_path, page("ایران", "==Persian==\n# {{tcl|fa|Iran|id=Q794}}"))

    assert normal_meaning(dictionary["fa", "ایران"], "iran") == 0


# Which pages and words


def test_a_word_gets_the_meanings_of_all_its_pages(tmp_path: Path):
    table = "{{trans-top|%s}}\n* Persian: {{t|fa|%s}}\n{{trans-bottom}}"
    pages = [
        page("Turkey", "==English==\n" + table % ("a country", "ترکیه")),
        page("turkey", "==English==\n{{trans-top|a failure}}\n{{trans-bottom}}"),
        page("turkey/translations", table % ("a bird", "بوقلمون")),
    ]
    _, dictionary = make(tmp_path, *pages)

    # In the texts that we count, both are written "turkey".
    assert [(meaning.text, meaning.page) for meaning in dictionary["en", "turkey"]] == [
        ("a country", "Turkey"),
        ("a failure", "turkey"),
        ("a bird", "turkey/translations"),
    ]


@pytest.mark.parametrize("title", ["C++", "un-", "café", "MP3"])
def test_a_title_that_would_lose_a_sign_is_not_a_word(tmp_path: Path, title: str):
    text = "==English==\n{{trans-top|something}}\n* Persian: {{t|fa|چیز}}\n{{trans-bottom}}"
    _, dictionary = make(tmp_path, page(title, text), page("thing", text))

    assert list(dictionary) == [("en", "thing")]


def test_other_pages_and_words_without_persian_are_left_out(tmp_path: Path):
    french = "==English==\n{{trans-top|a hat}}\n* French: {{t|fr|béret}}\n{{trans-bottom}}"
    _, dictionary = make(tmp_path, page("beret", french), page("Talk:شیر", MILK, kind=1))

    assert dictionary == {}


@pytest.mark.parametrize("share", [50, 300, 1_000_000])
def test_every_page_is_read_once_however_we_share_the_work(tmp_path: Path, share: int):
    file = tmp_path / "tiny.xml.bz2"
    file.write_bytes(pack(*(page(f"word {number}", "text") for number in range(9))))

    assert list(read_pages(file, title_of, share)) == [f"word {number}" for number in range(9)]


def title_of(page) -> list[str]:  # The workers can't use a function without a name.
    return [page.title]


def test_a_file_that_stops_too_early_is_not_used(tmp_path: Path):
    content = pack(page("seat", SEAT))
    file = tmp_path / "tiny.xml.bz2"
    file.write_bytes(content[:-20])

    with pytest.raises(EOFError):
        build_dictionary(copy_of(content), file, tmp_path)
    with pytest.raises(SystemExit, match="parallex dictionary"):
        read_dictionary(tmp_path)  # No report, so nobody can use half a dictionary.


# The text of a meaning


@pytest.mark.parametrize(
    ("wiki", "text"),
    [
        ("[[patience#English|patience]], [[calm]]", "patience, calm"),
        ("{{plural of|fa|پری}}", "plural of پری"),
        ("{{given name|fa|male|xlit=Omid}}", "a given name"),
        ("{{senseid|fa|x}} ''to'' {{l|en|go}}<ref>a book</ref> &amp; stay", "to go & stay"),
        ("{{lb|fa|{{l|en|old}}}} {{q|only of [[people|persons]]}}", "(old) (only of persons)"),
    ],
)
def test_the_signs_of_a_wiki_are_gone(wiki: str, text: str):
    assert plain_text(wiki) == text


# The download


class Site:
    """A pretend site. It loses the connection after some bytes, as often as we say."""

    def __init__(self, content: bytes, stops: int = 0, can_go_on: bool = True):
        self.content, self.stops, self.can_go_on, self.asked = content, stops, can_go_on, []

    def __call__(self, request, timeout):
        self.asked.append(asked := request.get_header("Range"))
        start = int(asked[6:-1]) if asked and self.can_go_on else 0
        rest = self.content[start:]
        answer = BytesIO(rest[:5] if self.stops else rest)
        self.stops = max(0, self.stops - 1)
        answer.status = 206 if start else 200
        answer.headers = {"Content-Length": str(len(rest))}
        return answer


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(copying.time, "sleep", lambda seconds: None)


@pytest.mark.parametrize("can_go_on", [True, False])
def test_after_a_lost_connection_the_file_is_still_right(tmp_path: Path, can_go_on: bool):
    site = Site(b"a whole dictionary", stops=2, can_go_on=can_go_on)
    file = download(copy_of(site.content), tmp_path, site)

    assert file.read_bytes() == site.content
    assert [path.name for path in tmp_path.iterdir()] == ["tiny.xml.bz2"]
    assert site.asked == [None, "bytes=5-", "bytes=10-" if can_go_on else "bytes=5-"]


def test_we_download_it_only_once(tmp_path: Path):
    site = Site(b"a whole dictionary")
    for _ in range(2):
        download(copy_of(site.content), tmp_path, site)

    assert len(site.asked) == 1


def test_another_copy_is_refused(tmp_path: Path):
    with pytest.raises(SystemExit, match="not the copy we chose"):
        download(copy_of(b"our copy"), tmp_path, Site(b"a newer copy"))

    assert list(tmp_path.iterdir()) == []


def test_a_changed_file_is_not_used_and_not_deleted(tmp_path: Path):
    (tmp_path / "tiny.xml.bz2").write_bytes(b"changed")

    with pytest.raises(SystemExit, match="not the copy we chose"):
        download(copy_of(b"our copy"), tmp_path, Site(b"our copy"))
    assert (tmp_path / "tiny.xml.bz2").exists()


def test_a_dictionary_without_a_license_is_refused():
    with pytest.raises(ValueError, match="no license"):
        Copy(name="a", version="1", address="b", sha1="c", license="")


# The command


def test_the_command_says_which_of_our_words_are_there(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
):
    content = pack(page("seat", SEAT), page("شیر", MILK))
    copy = copy_of(content)
    details = "\n".join(f'{name} = "{value}"' for name, value in vars(copy).items())
    (tmp_path / "settings.toml").write_text(f"[dictionary]\n{details}\n", encoding="utf-8")
    lists = tmp_path / "lists"
    lists.mkdir()
    (lists / "anchors.csv").write_text("en,fa\nseat,صندلی\nmilk,شیر\n", encoding="utf-8")
    ideas = "idea,language,word,use\nseat,en,seat,used\nseat,fa,نیمکت,used\n"
    (lists / "ideas.csv").write_text(ideas, encoding="utf-8")
    monkeypatch.setattr(cli, "download", lambda copy, folder: download(copy, folder, Site(content)))

    places = ["--settings", str(tmp_path / "settings.toml"), "--word-lists", str(lists)]
    cli.main([*places, "--data", str(tmp_path / "data"), "dictionary"])

    said = [" ".join(line.split()) for line in capsys.readouterr().out.splitlines()]
    everyday = said[said.index("en, everyday words") :]
    assert everyday[1:6] == [
        "words 2",
        "in the dictionary 1",
        "with a normal meaning 1",
        "not in the dictionary milk",
        "no normal meaning none",
    ]
    ideas = said[said.index("en, words of our ideas") :]
    assert "no normal meaning seat" in ideas  # نیمکت is not one of its translations.
