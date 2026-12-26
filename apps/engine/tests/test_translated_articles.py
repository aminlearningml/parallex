"""Does the tool find the articles that were made with the translation tool?"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
from make_translated_articles import find_articles, find_edits, find_tags  # noqa: E402

TAGS = [b"INSERT INTO `change_tag_def` VALUES\n", b"(16,'contenttranslation',0,9),\n"]
TAGS += [b"(249,'contenttranslation-v2',0,7),\n", b"(307,'sectiontranslation',0,6);\n"]

EDITS = [
    b"INSERT INTO `change_tag` VALUES\n",
    rb"""(1,NULL,NULL,50,'{\"from\":\"en\",\"to\":\"fa\"}',16),""" + b"\n",
    b"(2,NULL,NULL,51,NULL,3),\n",  # Another tag
    b"(3,8,NULL,70,NULL,307),\n",
    b"(4,NULL,9,NULL,NULL,16),\n",  # Not an edit
    b"(5,NULL,NULL,99,NULL,16);\n",  # After our corpus version
]


def page(number: int, kind: int, *edits: int) -> list[bytes]:
    lines = ["<page>", "<title>x</title>", f"<ns>{kind}</ns>", f"<id>{number}</id>"]
    for edit in edits:
        lines += ["<revision>", f"<id>{edit}</id>", "<contributor>", "<id>50</id>"]
        lines += ["</contributor>", "</revision>"]
    return [f"  {line}\n".encode() for line in [*lines, "</page>"]]


def test_we_find_the_tagged_edits_up_to_our_corpus_version():
    tags = find_tags(TAGS)

    assert tags == {16, 307}
    assert find_edits(EDITS, tags, last=80) == {50, 70}


def test_we_find_each_article_once_and_no_talk_pages():
    history = [
        *page(1, 0, 40, 50, 70),
        *page(50, 0, 41),  # Its own number, and the number of the person, look like the edit.
        *page(3, 1, 50),
        *page(4, 0, 42, 70),
    ]

    assert list(find_articles(history, {50, 70})) == [1, 4]
