"""Makes one web page with the sentences to read (RFC-005).

The sentences come from strangers. So everything they wrote is shown as plain text: a link or code
in a sentence does nothing. Most pages have no scripts. A page with buttons has one, our own, and
the browser runs only a script with exactly that fingerprint.
"""

import base64
import hashlib
from dataclasses import dataclass
from html import escape
from pathlib import Path
from string import Template

from parallex.evidence.pick import Found, Pair, Sentence

NAMES = {"en": "English", "fa": "Persian"}

START = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy"
  content="default-src 'none'; style-src 'unsafe-inline'$scripts">
<title>$title</title>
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
  .choice label { margin-inline-end: 1.2rem; cursor: pointer; }
  textarea { box-sizing: border-box; width: 100%; font: 14px/1.5 ui-monospace, monospace; }
  button { font: inherit; padding: 0.3rem 1rem; }
</style>
</head>
<body>
<h1>$title</h1>
<p>$task</p>
<p>The sentences are picked by chance, also the bad ones.
$marks</p>
"""
BOTH_MARKS = (
    '<mark>This</mark> is the word of the idea, and <mark class="bridge">this</mark> is the '
    "bridge word near it."
)
ONE_MARK = "<mark>This</mark> is the word to check."
CHOICES = (("y", "yes"), ("n", "no"), ("?", "unclear"))
# Puts the answers into the command. The page can't save anything itself.
SCRIPT = """
const list = document.querySelector("ol"), box = document.querySelector("textarea");
const left = document.querySelector("#left"), copy = document.querySelector("button");
function update() {
  const lines = [...list.children].map((line) => line.querySelector("input:checked"));
  const open = lines.flatMap((chosen, place) => (chosen ? [] : [place + 1]));
  copy.disabled = box.hidden = open.length > 0;
  left.textContent = open.length ? "Still to answer: " + open.join(", ") : "All lines answered.";
  const answers = lines.map((chosen, place) => place + 1 + (chosen ? chosen.value : ""));
  box.value = box.dataset.command.replace("ANSWERS", answers.join(" "));
  copy.textContent = "Copy the command";
}
list.addEventListener("change", update);
copy.addEventListener("click", () => {
  box.select();
  if (document.execCommand("copy")) copy.textContent = "Copied";
});
update();
"""


@dataclass(frozen=True)
class Gap:
    has: str  # The language that has more of it
    pair: Pair
    found: Found
    other_pair: Pair  # The same in the other language
    other_found: Found
    note: str = ""  # Something to say about this gap, above its sentences
    hidden: bool = False  # Too few sentences to read


def write_page(
    title: str, task: str, gaps: list[Gap], read: int, other: int, longest: int, file: Path
) -> None:
    """`task` tells the reader what to do.

    `read` and `other` say how many sentences we show, and `longest` how many words of each.
    The sentences after `read` stay hidden: they are for testing the reason later.
    """
    parts = [start(title, task)]
    for number, gap in enumerate(gaps, start=1):
        lacks = "fa" if gap.has == "en" else "en"
        parts += [
            f"<h2>{number}. {show_pair(gap.pair)}</h2>",
            f"<p>{count(gap.has, gap.pair, gap.found)}</p>",
            f"<p>{count(lacks, gap.other_pair, gap.other_found)}</p>",
        ]
        if gap.note:
            parts.append(f"<p><b>{escape(gap.note)}</b></p>")
        if gap.hidden:
            continue
        parts.append(show_sentences(gap.found.sentences[:read], gap.has, longest))
        if few := gap.other_found.sentences[:other]:
            parts += [f"<h3>In {NAMES[lacks]}</h3>", show_sentences(few, lacks, longest)]
    save(parts, file)


def write_test_page(
    title: str,
    task: str,
    sentences: list[Sentence],
    language: str,
    longest: int,
    file: Path,
    command: str = "",
) -> None:
    """One list of sentences, to test a reason or the meaning of a word.

    With a `command`, each sentence gets buttons: yes, no and unclear. The page then shows the
    command to type, with the answers in the place of ANSWERS.
    """
    bridge = any(one.bridge_start != one.word_start for one in sentences)
    parts = [
        start(title, task, bridge, script=SCRIPT if command else ""),
        show_sentences(sentences, language, longest, buttons=bool(command)),
    ]
    if command:
        parts += [
            "<h2>Save your answers</h2>",
            '<p id="left"></p>',
            f'<textarea dir="ltr" rows="4" readonly data-command="{escape(command)}"></textarea>',
            "<p><button>Copy the command</button></p>",
            "<p>Paste it in the terminal, in the project folder. The page doesn't save your "
            "answers, so do this before you close it.</p>",
            f"<script>{SCRIPT}</script>",
        ]
    save(parts, file)


def start(title: str, task: str, bridge: bool = True, script: str = "") -> str:
    marks = BOTH_MARKS if bridge else ONE_MARK
    allowed = ""
    if script:
        fingerprint = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        allowed = f"; script-src 'sha256-{fingerprint}'"
    return Template(START).substitute(
        title=escape(title), task=escape(task), marks=marks, scripts=allowed
    )


def save(parts: list[str], file: Path) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("\n".join([*parts, "</body>\n</html>\n"]), encoding="utf-8")


def show_pair(pair: Pair) -> str:
    words = ", ".join(f"<bdi>{escape(word)}</bdi>" for word in pair.words)
    return f"{words} near <bdi>{escape(pair.bridge)}</bdi>"


def count(language: str, pair: Pair, found: Found) -> str:
    return (
        f"{NAMES[language]}: {show_pair(pair)} on {found.websites:,} of the "
        f"{found.word_websites:,} websites with the first word."
    )


def show_buttons(number: int) -> str:
    labels = [
        f'<label><input type="radio" name="line{number}" value="{value}"> {name}</label>'
        for value, name in CHOICES
    ]
    return f'<p class="choice" lang="en" dir="ltr">{"".join(labels)}</p>'


def show_sentences(
    sentences: list[Sentence], language: str, longest: int, buttons: bool = False
) -> str:
    direction = "rtl" if language == "fa" else "ltr"
    lines = [f'<ol lang="{language}" dir="{direction}">']
    for number, one in enumerate(sentences, start=1):
        lines += [
            "<li>",
            f'<p class="around">{escape(last_words(one.before, longest // 2))}</p>',
            f"<p>{show(one, longest)}</p>",
            f'<p class="around">{escape(first_words(one.after, longest // 2))}</p>',
            f'<p class="site"><bdi>{escape(one.site)}</bdi></p>',
            *([show_buttons(number)] if buttons else []),
            "</li>",
        ]
    return "\n".join([*lines, "</ol>"])


def show(one: Sentence, longest: int) -> str:
    """The sentence with its two words marked. A long one is cut, but never between the two."""
    word = (one.word_start - one.start, one.word_end - one.start, "<mark>")
    bridge = (one.bridge_start - one.start, one.bridge_end - one.start, '<mark class="bridge">')
    if word[:2] == bridge[:2]:  # No bridge word: we only mark the word.
        bridge = (word[1], word[1], "")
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
            second[2] + escape(one.sentence[second[0] : second[1]]) + "</mark>"
            if second[2]
            else "",
            escape(after),
        ]
    )


def first_words(text: str, most: int) -> str:
    places = [n for n in range(1, len(text)) if text[n].isspace() and not text[n - 1].isspace()]
    return text if len(text.split()) <= most else text[: places[most - 1] if most else 0] + " …"


def last_words(text: str, most: int) -> str:
    return first_words(text[::-1], most)[::-1]
