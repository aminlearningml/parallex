"""Makes one web page with the sentences to read (RFC-005).

The sentences come from strangers. So the page has no scripts, and everything they wrote is shown
as plain text: a link or code in a sentence does nothing.
"""

from dataclasses import dataclass
from html import escape
from pathlib import Path

from parallex.evidence.pick import Found, Pair, Sentence

NAMES = {"en": "English", "fa": "Persian"}

START = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Which word did we forget?</title>
<style>
  :root { color-scheme: light dark; }
  body { font: 17px/1.7 system-ui, sans-serif; }
  body { max-width: 44rem; margin: auto; padding: 1.5rem 1rem; }
  h2 { margin-top: 4rem; border-top: 2px solid; padding-top: 1.5rem; }
  li { margin: 1.4rem 0; }
  p { margin: 0.3rem 0; }
  .around, .site { opacity: 0.65; font-size: 0.85em; }
  mark { padding: 0 0.15em; border-radius: 0.2em; background: #ffe08a; color: #000; }
  mark.bridge { background: #a9d8ff; }
</style>
</head>
<body>
<h1>Which word did we forget?</h1>
<p>For each number, we took one word away from our list. That made a big gap between the languages.
Read the sentences. Which word is missing in the <b>other</b> language? Write it down, and why you
think so.</p>
<p>The sentences are picked by chance, also the bad ones.
<mark>This</mark> is the word of the idea, and <mark class="bridge">this</mark> is the bridge word
near it. Please don't open the file with the answers before you are done.</p>
"""


@dataclass(frozen=True)
class Gap:
    has: str  # The language that has more of it
    pair: Pair
    found: Found
    other_pair: Pair  # The same in the other language
    other_found: Found


def write_page(gaps: list[Gap], read: int, other: int, longest: int, file: Path) -> None:
    """`read` and `other` say how many sentences we show, and `longest` how many words of each.

    The sentences after `read` stay hidden: they are for testing the reason later.
    """
    parts = [START]
    for number, gap in enumerate(gaps, start=1):
        lacks = "fa" if gap.has == "en" else "en"
        parts += [
            f"<h2>{number}. {show_pair(gap.pair)}</h2>",
            f"<p>{count(gap.has, gap.pair, gap.found)}</p>",
            f"<p>{count(lacks, gap.other_pair, gap.other_found)}</p>",
            show_sentences(gap.found.sentences[:read], gap.has, longest),
        ]
        if few := gap.other_found.sentences[:other]:
            parts += [f"<h3>In {NAMES[lacks]}</h3>", show_sentences(few, lacks, longest)]
    parts.append("</body>\n</html>\n")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("\n".join(parts), encoding="utf-8")


def show_pair(pair: Pair) -> str:
    words = ", ".join(f"<bdi>{escape(word)}</bdi>" for word in pair.words)
    return f"{words} near <bdi>{escape(pair.bridge)}</bdi>"


def count(language: str, pair: Pair, found: Found) -> str:
    return (
        f"{NAMES[language]}: {show_pair(pair)} on {found.websites:,} of the "
        f"{found.word_websites:,} websites with the first word."
    )


def show_sentences(sentences: list[Sentence], language: str, longest: int) -> str:
    direction = "rtl" if language == "fa" else "ltr"
    lines = [f'<ol lang="{language}" dir="{direction}">']
    for one in sentences:
        lines += [
            "<li>",
            f'<p class="around">{escape(last_words(one.before, longest // 2))}</p>',
            f"<p>{show(one, longest)}</p>",
            f'<p class="around">{escape(first_words(one.after, longest // 2))}</p>',
            f'<p class="site"><bdi>{escape(one.site)}</bdi></p>',
            "</li>",
        ]
    return "\n".join([*lines, "</ol>"])


def show(one: Sentence, longest: int) -> str:
    """The sentence with its two words marked. A long one is cut, but never between the two."""
    word = (one.word_start - one.start, one.word_end - one.start, "<mark>")
    bridge = (one.bridge_start - one.start, one.bridge_end - one.start, '<mark class="bridge">')
    first, second = sorted([word, bridge])
    before, after = one.sentence[: first[0]], one.sentence[second[1] :]
    middle = one.sentence[first[0] : second[1]]
    if len(one.sentence.split()) > longest:
        room = max(0, longest - len(middle.split())) // 2
        before, after = last_words(before, room), first_words(after, room)
    return "".join(
        [
            escape(before),
            first[2] + escape(one.sentence[first[0] : first[1]]) + "</mark>",
            escape(one.sentence[first[1] : second[0]]),
            second[2] + escape(one.sentence[second[0] : second[1]]) + "</mark>",
            escape(after),
        ]
    )


def first_words(text: str, most: int) -> str:
    places = [n for n in range(1, len(text)) if text[n].isspace() and not text[n - 1].isspace()]
    return text if len(text.split()) <= most else text[: places[most - 1] if most else 0] + " …"


def last_words(text: str, most: int) -> str:
    return first_words(text[::-1], most)[::-1]
