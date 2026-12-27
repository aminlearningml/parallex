"""Turns the special signs of a wiki page into text that a person can read.

A template is a part between {{ and }}, such as {{lb|fa|poetic}}. Its name says what it is for.
"""

import html
import re

HIDDEN = re.compile(r"<ref.*?(?:</ref>|/>)|<!--.*?-->", re.DOTALL)
TEMPLATE = re.compile(r"\{\{([^{}]*)\}\}")  # The innermost one: it has no other one inside.
LINK = re.compile(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]")
DEEPEST = 4  # Templates inside templates. More than this doesn't happen in a meaning.
WITH_NAME = re.compile(r"^\w[\w ]*=")  # A detail such as id=... or tr=...

LABELS = {"lb", "lbl", "label", "tlb"}
NOTHING = {"senseid", "anchor", "rfd", "rfv", "rfv-sense", "rfc", "attn", "C", "cln", "rfex"}
NOTHING |= {"rfquote-sense", "syn", "defdate", "sense"}
IN_BRACKETS = {"gloss", "gl", "q", "qualifier", "i", "qf"}


def plain_text(wiki: str) -> str:
    """Such as "(poetic) patience" for "{{lb|fa|poetic}} [[patience]]"."""
    text = re.sub(r"<br ?/?>", " / ", HIDDEN.sub("", wiki))
    for _ in range(DEEPEST):
        text = TEMPLATE.sub(lambda template: open_template(template[1]), text)
    text = LINK.sub(r"\1", text)
    text = re.sub(r"<[^>]+>", "", re.sub("'{2,}", "", text))
    return re.sub(r"\s+", " ", html.unescape(text)).replace("( ", "(").strip(" ;,")


def open_template(inside: str) -> str:
    name, *details = [part.strip() for part in split(inside)]
    values = [value for value in details if not WITH_NAME.match(value)]
    if name in NOTHING or not values:
        return ""
    if name in LABELS:  # The first value is the language.
        labels = ", ".join(value for value in values[1:] if value != "_")
        return f"({labels})".replace(", or,", " or").replace(", and,", " and")
    if name in IN_BRACKETS:
        return f"({', '.join(values)})"
    if name in ("given name", "surname"):
        return f"a {name}"
    if name == "place":
        return "a place"
    if name.endswith(" of") or name == "alt form":  # Such as {{plural of|fa|پری}}
        return f"{name} {values[1]}" if len(values) > 1 else name
    return values[-1]


def split(inside: str) -> list[str]:
    """The parts between the | signs, but not between those inside a link."""
    parts, depth = [""], 0
    for place, sign in enumerate(inside):
        pair = inside[place : place + 2]
        depth += (pair in ("[[", "{{")) - (pair in ("]]", "}}"))
        if sign == "|" and depth <= 0:
            parts.append("")
        else:
            parts[-1] += sign
    return parts
