"""The command line: what happens when you type "parallex"."""

import argparse
import csv
import hashlib
import json
import os
import shutil
import signal
import sys
import time
import tomllib
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, replace
from datetime import UTC, datetime
from functools import partial
from importlib.metadata import version
from itertools import product
from math import isnan
from pathlib import Path

import numpy as np

from parallex.comparison import (
    BOTH,
    METHOD,
    SIMPLE,
    BothWays,
    Idea,
    Ideas,
    came_back,
    compare,
    follow,
    write_gaps,
)
from parallex.corpus import (
    Card,
    Personal,
    Sign,
    Source,
    arabic_finder,
    build_corpus,
    find_signs,
    find_words,
    leave_out_topics,
    mark_articles,
    mark_native,
    mark_phrases,
    pick_personal,
    read_all_blocks,
    read_blocks,
    read_cards,
)
from parallex.dictionary import (
    Copy,
    build_dictionary,
    download,
    normal_meaning,
    read_dictionary,
)
from parallex.evals import (
    ALSO_REPORTED,
    SELF_MATCH,
    TOP,
    Choices,
    Common,
    Joined,
    MadeUp,
    Material,
    Needed,
    draw_pairs,
    exam_answers,
    find_choices,
    find_known_reasons,
    is_for_the_exam,
    judge_big_gaps,
    judge_made_up_words,
    make_pairs,
    make_test,
    mark,
    mark_exam,
    mark_pair,
    mark_real,
    mark_test,
    number_questions,
    old_answers,
    ordinary,
    pick_known_reasons,
    practice_answers,
    prepare,
    read_first,
    real_answers,
    refuse_findings,
    refuse_real_run,
    refuse_second_look,
    refuse_seen_words,
    refuse_without_practice,
    table_of_big_gaps,
    table_of_made_up_words,
    table_of_second_source,
    try_big_gaps,
    try_made_up_words,
    try_second_source,
    words_to_count,
    write_answer_sheet,
    write_exam_sheet,
    write_real_sheet,
)
from parallex.evidence import (
    KINDS,
    Gap,
    Limits,
    Pair,
    Reading,
    Rule,
    conclusion,
    pick_sentences,
    read_picks,
    read_sentences,
    write_page,
    write_sentences,
    write_test_page,
)
from parallex.films import (
    MEANS,
    PAGE,
    Asked,
    LookUps,
    delete_films,
    keep_lines,
    read_subtitles,
)
from parallex.learning import count_common, count_neighbors
from parallex.waiting import Steps, wait, write_json

LANGUAGES = ("en", "fa")


def main(arguments: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="parallex", description="The Parallex Engine.")
    parser.add_argument("--version", action="version", version=version("parallex-engine"))
    parser.add_argument("--settings", type=Path, default="settings.toml")
    parser.add_argument("--data", type=Path, default=os.environ.get("PARALLEX_DATA", "data"))
    parser.add_argument("--word-lists", type=Path, default="word-lists")
    steps = parser.add_subparsers(title="steps", dest="step")
    corpus = steps.add_parser("corpus", help="get and clean the texts")
    corpus.add_argument("--blocks", type=int, help="read fewer blocks, for a quick try")
    origin = steps.add_parser("origin", help="find the texts that look native")
    origin.add_argument("--personal", action="store_true", help="mark the personal texts")
    personal = steps.add_parser("personal", help="get texts in which people write about themselves")
    personal.add_argument("--blocks", type=int, help="read fewer blocks, for a quick try")
    wikipedia = steps.add_parser(
        "wikipedia", help="get and count the articles of Wikipedia, the second source"
    )
    wikipedia.add_argument("--count-only", action="store_true", help="use the articles we have")
    wikipedia.add_argument("--blocks", type=int, help="read fewer blocks, for a quick try")
    films = steps.add_parser("films", help="get the lines of films, or look up a word in them")
    films.add_argument("word", nargs="?", help="without it: get the lines")
    films.add_argument("--meaning", help="the meaning you ask about, before you see a line")
    films.add_argument("--again", metavar="WHY", help="look up the same word again, and say why")
    films.add_argument("--answers", metavar='"1y 2n 3?"', help="what you answered on the page")
    films.add_argument("--delete", action="store_true", help="delete everything about films")
    steps.add_parser("dictionary", help="get the dictionary that lists the meanings of a word")
    learning = steps.add_parser("learning", help="count which words stand near each other")
    learning.add_argument("--all-texts", action="store_true", help="also texts that are not native")
    run = steps.add_parser("run", help="compare the words and mark the answers (a practice run)")
    run.add_argument("--real", action="store_true", help="open the exam: the real test, once")
    run.add_argument("--again", metavar="WHY", help="open the exam again, and write down why")
    run.add_argument("--tell", type=Path, help=argparse.SUPPRESS)  # Only `parallex wait` uses it.
    steps.add_parser("wait", help="wait for the dashboard to ask for a practice run")
    exam = steps.add_parser("exam", help="open the exam for ideas with several words, once")
    exam.add_argument("--again", metavar="WHY", help="open it again, and write down why")
    for step in (run, exam):
        step.add_argument("--reason", metavar="WHY", help="one sentence: what is this run for?")
    steps.add_parser("history", help="prepare old runs for the dashboard")
    proof = steps.add_parser("proof", help="real sentences to read, for the big gaps of an idea")
    proof.add_argument("idea", nargs="?", help="without it: 10 gaps with a reason we know")
    reason = steps.add_parser("reason", help="save the reason you see, and get new sentences")
    count = steps.add_parser("count", help="say how many new sentences show the reason")
    words = steps.add_parser("words", help="say how else the other language can say it")
    meaning = steps.add_parser("meaning", help="say how often a new word means the idea")
    kind = steps.add_parser("kind", help="say what kind of reason it is")
    for step in (reason, count, words, meaning, kind):
        step.add_argument("idea")
    for step in (reason, count, words, kind):
        step.add_argument("number", type=int, help="the number of the gap on the page")
    reason.add_argument("reason", help="one line, between quotes")
    count.add_argument("--right", type=int, required=True, help="how many show the reason")
    count.add_argument("--bad", type=int, required=True, help="spam or translated, on both pages")
    words.add_argument("words", nargs="*", help="nothing means: there is no other way to say it")
    meaning.add_argument("word")
    meaning.add_argument("--right", type=int, required=True, help="how many mean the idea")
    kind.add_argument("kind", choices=KINDS)
    steps.add_parser("ai-words", help="find the words that can test the AI reader, once")
    steps.add_parser("ai-practice", help="make the next practice for the AI reader")
    steps.add_parser("ai-exam", help="open the exam for the AI reader, once")
    ai_mark = steps.add_parser("ai-mark", help="mark what the AI reader answered")
    ai_mark.add_argument("folder", type=Path, help="the folder of the practice or the exam")
    options = parser.parse_args(arguments)

    if options.step == "corpus":
        run_corpus(options)
    elif options.step == "origin":
        run_origin(options)
    elif options.step == "personal":
        run_personal(options)
    elif options.step == "wikipedia":
        run_wikipedia(options)
    elif options.step == "films":
        run_films(options)
    elif options.step == "dictionary":
        run_dictionary(options)
    elif options.step == "learning":
        run_learning(options)
    elif options.step == "run":
        run_test(options)
    elif options.step == "wait":
        run_wait(options)
    elif options.step == "exam":
        run_exam(options)
    elif options.step == "history":
        run_history(options)
    elif options.step == "proof":
        run_proof(options)
    elif options.step == "reason":
        run_reason(options)
    elif options.step == "count":
        run_count(options)
    elif options.step == "words":
        run_words(options)
    elif options.step == "meaning":
        run_meaning(options)
    elif options.step == "kind":
        run_kind(options)
    elif options.step == "ai-words":
        run_ai_words(options)
    elif options.step == "ai-practice":
        run_ai_practice(options)
    elif options.step == "ai-exam":
        run_ai_exam(options)
    elif options.step == "ai-mark":
        run_ai_mark(options)
    else:
        parser.print_help()


def run_corpus(options: argparse.Namespace) -> None:
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    finders = {"fa": {"find_foreign": read_arabic_finder(options)}}
    for language, details in settings["corpora"].items():
        blocks = options.blocks or details["blocks"]
        texts = read_blocks(source_of(details), blocks, settings["seed"])
        report = build_corpus(
            language,
            source_of(details),
            texts,
            options.data / "texts",
            **finders.get(language, {}),
        )
        show(report)


def source_of(details: dict) -> Source:
    return Source(**{name: value for name, value in details.items() if name != "blocks"})


def run_personal(options: argparse.Namespace) -> None:
    """Reads the same collections as `corpus`, but keeps only the personal texts, on their own."""
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    finders = {"fa": {"find_foreign": read_arabic_finder(options)}}
    folder = options.data / "personal" / "texts"
    for language, details in settings["personal"].items():
        source = source_of(settings["corpora"][language])
        rule = Personal(
            frozenset(read_rows(options, "personal-sites", language, "site")),
            frozenset(read_rows(options, "personal-words", language, "word")),
            details["share"],
            frozenset(read_rows(options, "personal-stories", language, "word")),
        )
        blocks = options.blocks or details["blocks"]
        counts = Counter()
        texts = pick_personal(read_blocks(source, blocks, settings["seed"]), language, rule, counts)
        report = build_corpus(language, source, texts, folder, **finders.get(language, {}))
        report["picked as personal"] = report.pop("texts read", 0)
        report = {"blocks": blocks, **counts, **report}
        write_json(folder / f"{language}.json", report)
        show(report)


def run_wikipedia(options: argparse.Namespace) -> None:
    """Gets the articles, apart from the web texts, and counts their words (RFC-010)."""
    if not options.count_only:
        get_articles(options)
    articles = wikipedia(options)
    for language in LANGUAGES:
        need_origins(articles, language, step="wikipedia")  # Before the slow part
    find_the_phrases(articles)
    count_wikipedia(options, words_to_study(options), articles.data / "links")


def wikipedia(options: argparse.Namespace) -> argparse.Namespace:
    """The same options, but for the folder of Wikipedia. It looks like the one of the web texts."""
    return argparse.Namespace(**vars(options) | {"data": options.data / "wikipedia"})


def count_wikipedia(options: argparse.Namespace, studied: dict[str, list[str]], links: Path):
    """As for the web texts, but once: the two filters are only for web pages."""
    count_ways(wikipedia(options), studied, links, [(language, "") for language in studied])


def is_counted(links: Path) -> bool:
    return all((links / language / "report.json").exists() for language in LANGUAGES)


def get_articles(options: argparse.Namespace) -> None:
    """Marks the translated articles too."""
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    finders = {"fa": {"find_foreign": read_arabic_finder(options)}}
    folder = wikipedia(options).data
    with open(options.word_lists / "wikipedia-signs.csv", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    for language, details in settings["wikipedia"].items():
        source, blocks = source_of(details), options.blocks or details["blocks"]
        if blocks == "all":
            texts = read_all_blocks(source)
        else:
            texts = read_blocks(source, blocks, settings["seed"])
        more = finders.get(language, {})
        show(build_corpus(language, source, texts, folder / "texts", **more, articles=True))
        # The danger is English inside Persian, so the English articles have no signs (RFC-002).
        signs = [Sign(row["sign"], row["pattern"]) for row in rows if row["language"] == language]
        translated = read_rows(options, "wikipedia-translated", language, "article")
        texts = folder / "texts" / f"{language}.parquet"
        show(mark_articles(texts, translated, signs, folder / "origins"))


def run_films(options: argparse.Namespace) -> None:
    """Gets the lines of Persian films (RFC-011). They stay on this computer, in one folder."""
    folder = options.data / "films"
    if options.delete:
        there = delete_films(folder)
        return print(f"{folder} is deleted." if there else f"{folder} was not there.")
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    if options.word:
        return look_up(options, settings, folder)
    source = source_of(settings["films"]["fa"])
    show(keep_lines(source, read_subtitles(source), folder))
    print("Keep these lines on this computer. Delete them with: parallex films --delete")


def look_up(options: argparse.Namespace, settings: dict, folder: Path) -> None:
    """First a page with lines to read, and then what the answers mean."""
    word = " ".join(word for word, _, _ in find_words(options.word, "fa"))
    limits, look_ups = settings["look_up"], LookUps(folder)
    if options.answers:
        result = look_ups.answer(word, options.answers, **limits)
        return print(f"{word}: {result}. {MEANS[result]}")
    if not (options.meaning or "").strip():
        raise SystemExit('First write the meaning you ask about: --meaning "milk, not a lion"')
    if not (folder / "lines.json").exists():
        raise SystemExit(f"{folder} is not ready yet. Run this first: parallex films")
    longest = settings["proof"]["longest"]
    asked = ask_films(options, word)
    found = look_ups.start(asked, options.again, limits["lines"], settings["seed"], longest)
    if not json.loads((found / "look-up.json").read_text(encoding="utf-8"))["lines to read"]:
        return print(f"{word} is in no line, so there are too few lines to say.")
    # In the container, the data folder has another name than on the Owner's computer.
    print("Open this page, read the lines and choose an answer for each. In the project folder:")
    print(f"open data/{(found / PAGE).relative_to(options.data)}")


def ask_films(options: argparse.Namespace, word: str) -> Asked:
    """The Owner checks how a word is spelled in films before we look, by merging the list."""
    meaning = options.meaning.strip()
    with open(options.word_lists / "film-forms.csv", encoding="utf-8", newline="") as file:
        forms = frozenset(row["form"] for row in csv.DictReader(file) if row["word"] == word)
    if forms:
        return Asked(word, meaning, forms)
    for card in read_cards(options.word_lists, "fa"):
        if card.phrase == word:
            return Asked(word, meaning, card=card)
    raise SystemExit(f"'{word}' has no forms in film-forms.csv and no card in phrases.csv yet.")


def run_dictionary(options: argparse.Namespace) -> None:
    """Lists the meanings of every word (RFC-012), and says how many of our words are there."""
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    folder, copy = options.data / "dictionary", Copy(**settings["dictionary"])
    print("The first time, this downloads 2 GB. After that, reading it takes some minutes.")
    show(build_dictionary(copy, download(copy, folder), folder))
    dictionary = read_dictionary(folder)
    for name, lists in our_words(options).items():
        for language, words in lists.items():
            print(f"{language}, {name}")
            show(look_for(words, language, dictionary))


def our_words(options: argparse.Namespace) -> dict[str, dict[str, dict[str, list[str]]]]:
    """For each list and language: our words, each with its words in the other language."""
    pairs = read_pairs(options, "anchors")
    ideas = {"en": {}, "fa": {}}
    for _, idea in read_ideas(options).values():
        sides = {language: [" ".join(word) for word in idea.words(language)] for language in ideas}
        ideas["en"] |= dict.fromkeys(sides["en"], sides["fa"])
        ideas["fa"] |= dict.fromkeys(sides["fa"], sides["en"])
    return {
        "everyday words": {
            "en": {english: [persian] for english, persian in pairs},
            "fa": {persian: [english] for english, persian in pairs},
        },
        "words of our ideas": ideas,
    }


def look_for(words: dict[str, list[str]], language: str, dictionary: dict) -> dict:
    """How many of these words we could use one day. Without a normal meaning we can't tell."""
    there = {word: found for word in words if (found := dictionary.get((language, word)))}
    normal = [
        word
        for word, meanings in there.items()
        if any(normal_meaning(meanings, other) is not None for other in words[word])
    ]
    return {
        "words": len(words),
        "in the dictionary": len(there),
        "with a normal meaning": len(normal),
        "not in the dictionary": ", ".join(word for word in words if word not in there) or "none",
        "no normal meaning": ", ".join(word for word in there if word not in normal) or "none",
    }


def read_arabic_finder(options: argparse.Namespace) -> Callable[[str], list[tuple[int, int]]]:
    # Persian pages quote Arabic, such as verses. English pages need nothing: another alphabet.
    signs = {"arabic": set(), "persian": set()}
    with open(options.word_lists / "arabic-or-persian.csv", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            signs[row["language"]].add(row["word"])
    return arabic_finder(**signs)


def run_origin(options: argparse.Namespace) -> None:
    if options.personal:
        return mark_personal(options)
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    folder = options.data / "origins"
    signs, teachers = read_signs(options)
    show(find_signs(need_texts(options, "fa"), signs["fa"], folder))
    with open(options.word_lists / "foreign-publishers.csv", encoding="utf-8", newline="") as file:
        foreign = [row["site"] for row in csv.DictReader(file)]
    origins = folder / "fa.parquet"
    show(mark_native(need_texts(options, "fa"), origins, teachers, foreign, settings["seed"]))
    # The danger is English inside Persian, not the other way around. So for English,
    # a text without a sign is good enough (RFC-002).
    show(find_signs(need_texts(options, "en"), signs["en"], folder, no_sign="native"))

    for language in ("fa", "en"):
        print(language)
        origins = folder / f"{language}.parquet"
        show(
            leave_out_topics(need_texts(options, language), origins, read_topics(options)[language])
        )
    # The filter above drops many good Persian texts, and not by chance. So we also mark them with
    # the rule for English, and a big gap must show with both (RFC-004).
    print("fa, with the simple rule")
    mark_simply(options, need_texts(options, "fa"), folder / SIMPLE)


def mark_personal(options: argparse.Namespace) -> None:
    """The same simple rule in both languages: a text without a sign is good enough (RFC-009).

    The learned score is not for these texts. It took the thoughtful, written-style blogs away,
    only in Persian. That could look like a difference between the languages.
    """
    folder = options.data / "personal" / "origins"
    for language in ("fa", "en"):
        mark_simply(options, need_personal(options, language), folder)
    # The next steps want both ways of marking Persian. Here, both are the simple rule.
    (folder / SIMPLE).mkdir(exist_ok=True)
    for file in ("fa.parquet", "fa.json"):
        shutil.copyfile(folder / file, folder / SIMPLE / file)


def mark_simply(options: argparse.Namespace, texts: Path, folder: Path) -> None:
    """The simple rule: every text is native, without a sign of a translation, health or porn."""
    language = texts.stem
    signs, _ = read_signs(options)
    show(find_signs(texts, signs[language], folder, no_sign="native"))
    topics = read_topics(options)[language]
    show(leave_out_topics(texts, folder / f"{language}.parquet", topics))


def read_signs(options: argparse.Namespace) -> tuple[dict[str, list[Sign]], list[str]]:
    """The signs of each language, and the names of the signs that we can learn from."""
    with open(options.word_lists / "translation-signs.csv", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    signs = {
        language: [Sign(row["sign"], row["pattern"]) for row in rows if row["language"] == language]
        for language in ("fa", "en")
    }
    return signs, [row["sign"] for row in rows if row["teaches"] == "yes"]


def read_topics(options: argparse.Namespace) -> dict[str, dict[str, list[str]]]:
    topics = {"fa": {}, "en": {}}
    with open(options.word_lists / "left-out-topics.csv", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            topics[row["language"]].setdefault(row["topic"], []).append(row["word"])
    return topics


def need_texts(options: argparse.Namespace, language: str) -> Path:
    texts = options.data / "texts" / f"{language}.parquet"
    if not texts.exists():
        raise SystemExit(f"{texts} is not there yet. Run this first: parallex corpus")
    return texts


def need_personal(options: argparse.Namespace, language: str) -> Path:
    texts = options.data / "personal" / "texts" / f"{language}.parquet"
    if not texts.exists():
        raise SystemExit(f"{texts} is not there yet. Run this first: parallex personal")
    return texts


def need_origins(
    options: argparse.Namespace, language: str, way: str = "", step: str = "origin"
) -> Path:
    origins = options.data / "origins" / way / f"{language}.parquet"
    if not origins.exists():
        raise SystemExit(f"{origins} is not there yet. Run this first: parallex {step}")
    return origins


def run_learning(options: argparse.Namespace) -> None:
    studied = words_to_study(options)
    find_the_phrases(options)
    count_both_ways(options, studied, options.data / "links", options.all_texts)


def words_to_study(options: argparse.Namespace) -> dict[str, list[str]]:
    # We also count the words of the real test here. Counting shows no answers: nothing compares
    # them with a Persian word until somebody opens an exam: `parallex run --real` for the first
    # one, and `parallex exam` for the ideas with several words.
    ideas = [idea for _, idea in read_ideas(options).values()]
    return {
        "fa": [*read_words(options, "choices", "fa"), ALSO_REPORTED[1], *parts_of(ideas, "fa")],
        "en": [
            *read_words(options, "practice", "en"),
            *read_words(options, "everyday", "en"),
            *read_words(options, "easy", "en"),
            ALSO_REPORTED[0],
            *parts_of(ideas, "en"),
        ],
    }


def find_the_phrases(options: argparse.Namespace) -> None:
    """Writes down where the phrases stand, before we count (RFC-008)."""
    finders = {"fa": {"make_finder": partial(read_arabic_finder, options)}}
    for language in LANGUAGES:
        cards = read_tested_cards(options, language)
        print(f"{language}, the phrases")
        show(
            {
                f"{phrase}, {kind}": number
                for phrase, numbers in mark_phrases(
                    need_texts(options, language),
                    language,
                    cards,
                    options.data / "phrases",
                    **finders.get(language, {}),
                ).items()
                for kind, number in numbers.items()
            }
        )


def read_tested_cards(options: argparse.Namespace, language: str) -> list[Card]:
    """Only the phrases that passed their tests. The others wait on the list."""
    return [card for card in read_cards(options.word_lists, language) if card.job != "not yet"]


def need_phrases(options: argparse.Namespace, language: str) -> Path:
    folder = options.data / "phrases"
    if not (folder / f"{language}.json").exists():
        raise SystemExit(f"{folder} is not ready yet. Run this first: parallex learning")
    return folder / f"{language}.parquet"


def count_both_ways(
    options: argparse.Namespace, studied: dict[str, list[str]], links: Path, all_texts: bool = False
) -> None:
    """Counts the words of each language. Persian twice: once for each filter (RFC-004)."""
    ways = [(language, way) for language in studied for way in ("", SIMPLE)]
    ways.remove(("en", SIMPLE))  # For English, both filters are the same.
    count_ways(options, studied, links, ways, all_texts)


def count_ways(
    options: argparse.Namespace,
    studied: dict[str, list[str]],
    links: Path,
    ways: list[tuple[str, str]],
    all_texts: bool = False,
) -> None:
    """Counts the words in each of these: a language, and a way to choose its texts."""
    forms = read_forms(options)
    # We look for all files first, because counting takes long.
    found = [
        (
            need_texts(options, language),
            None if all_texts else need_origins(options, language, way),
            need_phrases(options, language),
        )
        for language, way in ways
    ]
    # Old counts next to new ones would look finished. So first, none of them is.
    for language, way in ways:
        (links / way / language / "report.json").unlink(missing_ok=True)
    for (language, way), (texts, origins, phrases) in zip(ways, found, strict=True):
        print(f"{language}, with the simple rule" if way else language)
        anchors = read_words(options, "anchors", language)
        folder = links / way / language
        words = studied[language]
        show(count_neighbors(texts, words, anchors, folder, forms[language], origins, phrases))


def read_forms(options: argparse.Namespace) -> dict[str, dict[str, str]]:
    # Only the hard ideas have Persian forms. For the other words, Hazm did not make the practice
    # run better (RFC-001, step 6).
    forms, words = (read_words(options, "forms", column) for column in ("form", "en"))
    found = {"fa": {}, "en": dict(zip(forms, words, strict=True))}
    with open(options.word_lists / "idea-forms.csv", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            found[row["language"]][row["form"]] = row["word"]
    return found


def run_test(options: argparse.Namespace) -> None:
    """Scores the words, marks the answers, and writes down what the run depended on."""
    reason = need_reason(options)
    started = time.monotonic()
    links = options.data / "links"
    choices = read_words(options, "choices", "fa")
    record, folder = start_record(options, "real" if options.real else "practice", reason)
    origins = {language: report["origin"] for language, report in record["texts"].items()}
    scores, sheet = folder / "scores.parquet", folder / "answer-sheet.md"

    if options.real:
        refuse_real_run(origins)
        earlier = read_records(options.data / "runs")
        refuse_without_practice(record["texts"], record["code"], record["word lists"], earlier)
        number = refuse_second_look(earlier, options.again)
        record |= {"real run": number, "why again": options.again if number > 1 else None}

        # We write this down before we look. So if the run breaks halfway, the exam still counts
        # as opened.
        folder.mkdir(parents=True)
        write_record(folder, record | {"result": None})

        everyday, easy = read_pairs(options, "everyday"), read_pairs(options, "easy")
        compare(links, [en for en, _ in everyday + easy], choices, record["seed"], scores)
        also_scores = folder / "also-scores.parquet"
        mom, maman = ALSO_REPORTED
        compare(links, [mom], [*choices, maman], record["seed"], also_scores)
        result = mark_real(scores, also_scores, everyday, easy)
        write_real_sheet(result, record["texts"], number, options.again, sheet)
        answers = real_answers(result, *read_first(scores))
    else:
        pairs = read_pairs(options, "practice")
        steps = Steps(options.tell, folder.name)
        folder.mkdir(parents=True)

        def start(step: str) -> None:
            # Written down before we start. So if the run breaks, we know where it was.
            write_record(folder, record | {"result": None, "step": step})
            steps.tell(step)

        start("reading the counts")
        correct, seen = dict(pairs), []

        def tell(word: str, rows: list[dict]) -> None:
            if not seen:
                start("comparing the words")
            by_pair = {(row["en_word"], row["fa_word"]): row for row in rows}
            seen.append(mark_pair(by_pair, (word, correct[word])))
            right = sum(answer["clear"] and answer["right"] for answer in seen)
            steps.tell("comparing the words", word, len(seen), len(pairs), right)

        compare(links, [en for en, _ in pairs], choices, record["seed"], scores, tell)
        start("the other tests")
        result = mark(scores, pairs)
        known = [
            (answer["en"], answer["fa"])
            for answer in result["answers"]
            if answer["clear"] and answer["right"]
        ]
        ideas = Ideas(links, record["seed"])
        made_up = try_made_up_words(ideas, known, record["seed"])
        # Only ideas of past exams. We have seen their answers, so there is nothing to spoil.
        listed = read_ideas(options).items()
        used = {name: idea for name, (use, idea) in listed if use == "used"}
        web = BothWays(ideas)
        big = try_big_gaps(web, known, used, **record["big gaps"])
        result["tests"] |= judge_made_up_words(made_up) | judge_big_gaps(big)
        more = [*table_of_big_gaps(big), "", *table_of_made_up_words(made_up)]
        articles = wikipedia(options).data / "links"
        if is_counted(articles):  # A practice run also works without the second source.
            size = tomllib.loads(options.settings.read_text(encoding="utf-8"))["came_back"]["size"]
            second = Ideas(articles, record["seed"])
            back = try_second_source(web, second, known, size, **record["big gaps"])
            more += ["", *table_of_second_source(back)]
            texts = {language: read_report(articles / language) for language in LANGUAGES}
            record |= {"second source": back | {"texts": texts}}
        write_answer_sheet(result, origins, sheet, more=more)
        record |= {"made-up words": made_up, "big gaps found": big}
        answers = practice_answers(result, *read_first(scores))

    write_json(folder / "answers.json", answers)
    finish_record(folder, record, result, started)
    print(f"The answer sheet: {sheet}")
    if not options.real:
        try:
            save_followed(options, record, correct, scores, folder)
        except Exception as error:  # It only explains the run, so the result stays.
            print(f"The dashboard can't show how this run works: {error!r}")


def save_followed(
    options: argparse.Namespace, record: dict, correct: dict[str, str], scores: Path, folder: Path
) -> None:
    """How the Engine came to its answer for two practice words (RFC-007)."""
    words = follow(options.data / "links", scores, correct, TOP)
    if not words:
        return  # None of them is on this list of practice words.
    content = {
        "format": 1,
        "texts": {
            language: {
                "words": report["words in the texts"],
                "version": report["corpus version"],
                "license": report["license"],
                "origin": report["origin"],
            }
            for language, report in record["texts"].items()
        },
        "window": record["texts"]["en"]["words on each side"],
        "bridge_words": len(read_words(options, "anchors", "en")),
        "choices": len(read_words(options, "choices", "fa")),
        "needed_place": TOP,
        "needed_self_match": SELF_MATCH,
        "words": words,
    }
    write_json(folder / "followed.json", content)


def run_wait(options: argparse.Namespace) -> None:
    """Waits until the dashboard asks for a practice run, and does it with `parallex run`."""
    # Docker asks a program to stop with this signal. Then we want to clean up first.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    places = {
        "--settings": options.settings,
        "--data": options.data,
        "--word-lists": options.word_lists,
    }
    command = ["parallex", *(str(part) for place in places.items() for part in place), "run"]
    print("Waiting for the dashboard. Stop with Ctrl+C.", flush=True)
    try:
        wait(options.data, command)
    except KeyboardInterrupt:
        print("Stopped.")


def run_exam(options: argparse.Namespace) -> None:
    """The exam for ideas with several words (RFC-003): does each word earn its place?"""
    reason = need_reason(options)
    started = time.monotonic()
    links = options.data / "links"
    record, folder = start_record(options, "exam", reason)
    listed = read_ideas(options)
    refuse_findings({name: use for name, (use, _) in listed.items()})
    asked = {name: idea for name, (use, idea) in listed.items() if use == "exam"}
    words = [*parts_of(asked.values(), "en"), *parts_of(asked.values(), "fa")]
    others = {
        "en": [
            en for name in ("practice", "everyday", "easy") for en, _ in read_pairs(options, name)
        ],
        "fa": read_words(options, "choices", "fa"),
    }

    refuse_real_run({language: report["origin"] for language, report in record["texts"].items()})
    earlier = read_records(options.data / "runs")
    refuse_without_practice(record["texts"], record["code"], record["word lists"], earlier)
    looks = refuse_seen_words(earlier, words, options.again)
    number = 1 + sum(run["kind"] == "exam" for run in earlier)
    why_again = options.again if looks > 1 else None
    ideas = Ideas(links, record["seed"])
    if unknown := [word for idea in asked.values() for word in ideas.never_counted(idea)]:
        # Otherwise we would open the exam for nothing.
        raise SystemExit(f"No exam: not counted yet: {', '.join(unknown)}. Run: parallex learning")
    record |= {"exam": number, "exam words": words, "why again": why_again}

    # As in the real run: we write this down before we look.
    folder.mkdir(parents=True)
    write_record(folder, record | {"result": None})

    result = mark_exam(ideas, asked, others)
    big = record["big gaps"]
    write_gaps(
        BothWays(ideas), asked, SELF_MATCH, big["size"], big["draws"], folder / "gaps.parquet"
    )
    sheet = folder / "answer-sheet.md"
    write_exam_sheet(result, record["texts"], number, why_again, sheet)
    write_json(folder / "answers.json", exam_answers(result))
    finish_record(folder, record, result, started)
    print(f"The answer sheet: {sheet}")


def need_reason(options: argparse.Namespace) -> str:
    """Nobody can look up later why a run was made, so we ask before it starts (ADR-004)."""
    if reason := (options.reason or "").strip():
        return reason
    raise SystemExit(
        f'What is this run for? Say it in one sentence: parallex {options.step} --reason "..."'
    )


def run_history(options: argparse.Namespace) -> None:
    """Makes the files of the dashboard for runs from before RFC-007. It marks nothing again.

    What the runs did not save can be added by hand, in data/history.json:
    {"<folder of the run>": {"reason": "...", "attributes": {"several_words": "..."}}}
    """
    file = options.data / "history.json"
    notes = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    for path in sorted((options.data / "runs").glob("*/run.json")):
        folder, record = path.parent, json.loads(path.read_text(encoding="utf-8"))
        if (folder / "answers.json").exists() or record["result"] is None:
            continue
        sheet = (folder / "answer-sheet.md").read_text(encoding="utf-8")
        answers = old_answers(record, sheet, folder / "scores.parquet")
        note = notes.get(folder.name, {})
        record["reason"] = {"text": note.get("reason"), "added_later": True}
        record["attributes"] = attributes_of(record["texts"], None) | note.get("attributes", {})
        write_record(folder, record)
        write_json(folder / "answers.json", answers)  # Last: with this file, the run is ready.
        print(f"{folder.name}: {answers['right']} of {answers['counted']} right")


def run_proof(options: argparse.Namespace) -> None:
    """A page with real sentences to read, for the big gaps of an idea (RFC-005).

    Without an idea, it makes the test with 10 reasons that we know already.
    """
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    listed = read_ideas(options)
    # Exam words stay closed until their exam. Nobody may see their gaps before.
    open_ideas = {name: idea for name, (use, idea) in listed.items() if use in ("used", "finding")}
    if options.idea and options.idea not in open_ideas:
        raise SystemExit(
            f"'{options.idea}' is not open: it is not on the list, or it is for an exam. "
            f"You can choose: {', '.join(open_ideas)}"
        )
    everyday = None
    if options.idea and listed[options.idea][0] == "finding":
        everyday = need_practice(options)
    words = {language: read_report(options.data / "links" / language) for language in ("en", "fa")}
    ideas = BothWays(Ideas(options.data / "links", settings["seed"]))
    if options.idea:
        idea = open_ideas[options.idea]
        make_reading(options, settings, ideas, options.idea, idea, words, everyday)
    else:
        # We have seen the answers of past exams, so there is nothing to spoil.
        used = {name: idea for name, (use, idea) in listed.items() if use == "used"}
        make_known_reasons(options, settings, ideas, used)


def need_practice(options: argparse.Namespace) -> str:
    """A hard idea opens only after this Engine passed the practice on these counts (RFC-004).

    Returns how many big gaps an everyday pair had there."""
    record, _ = start_record(options, "proof")
    earlier = read_records(options.data / "runs")
    practice = refuse_without_practice(
        record["texts"], record["code"], record["word lists"], earlier
    )
    return ordinary(practice["big gaps found"])


def make_known_reasons(
    options: argparse.Namespace, settings: dict, ideas: BothWays, used: dict[str, Idea]
) -> None:
    """Can a person see the reason for a gap, when we know it already?"""
    known = find_known_reasons(ideas, used, **settings["big_gaps"])
    gaps = find_sentences(options, settings, [(one.has, one.words) for one in known])
    enough = [len(gap.found.sentences) == how_many(settings) for gap in gaps]
    chosen = pick_known_reasons(known, enough, settings["seed"])

    folder = options.data / "proof" / f"{datetime.now(UTC):%Y-%m-%d-%H%M%S}-known"
    gaps = [gaps[number] for number in chosen]
    save_sentences(options, gaps, folder)
    page = folder / "read-this.html"
    write_page(
        "Which word did we forget?",
        "For each number, we took one word away from our list. That made a big gap between the "
        "languages. Read the sentences. Which word is missing in the other language? Write it "
        "down, and why you think so. Please don't open the file with the answers before you are "
        "done.",
        gaps,
        settings["proof"]["read"],
        other=0,  # Those sentences sometimes contain the missing word.
        longest=settings["proof"]["longest"],
        file=page,
    )
    answers = {
        str(place): {"idea": known[n].idea, "the word we took away": known[n].gone}
        for place, n in enumerate(chosen, start=1)
    }
    (folder / "answers-open-later.json").write_text(
        json.dumps(answers, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"The page to read: {page}")


def run_ai_words(options: argparse.Namespace) -> None:
    """Finds pairs of words that we can join, and puts half of all words aside (RFC-012).

    It shows only numbers. Nobody may look at the words for the exam, also not Claude.
    """
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    limits = settings["made_up_pairs"]
    folder = options.data / "ai-reader" / "pairs"
    if (folder / "report.json").exists():
        raise SystemExit(f"The words are put aside already: {folder}")
    folder.mkdir(parents=True, exist_ok=True)
    dictionary = read_dictionary(options.data / "dictionary")
    how_common = {
        language: count_common(
            need_texts(options, language),
            need_origins(options, language),
            sorted({word for its, word in dictionary if its == language}),
            limits["part"],
        )
        for language in LANGUAGES
    }
    common = Common(limits["word"], limits["translation"], limits["most"])
    choices = find_choices(dictionary, how_common, seen_words(options), common)
    count_both_ways(options, words_to_count(choices), folder / "links")

    ideas = BothWays(Ideas(folder / "links", settings["seed"]))
    report = {}
    for use in ("practice", "exam"):
        pairs = []
        for one in choices:
            mine = [
                word
                for word in [*one.kept, *one.hidden]
                if is_for_the_exam(one.language, word, limits["seed"]) == (use == "exam")
            ]
            half = Choices(
                one.language,
                {word: one.kept[word] for word in mine if word in one.kept},
                [word for word in mine if word not in one.kept],
            )
            pairs += make_pairs(
                ideas,
                half,
                dictionary,
                **settings["big_gaps"],
                tries=limits["tries"],
                bridges=limits["bridges"],
                most=limits["pairs"],
                chance=np.random.default_rng(limits["seed"]),
            )
        ready = prepare_pairs(options, settings, pairs)
        for language in LANGUAGES:
            report[f"{use}, {language}, with a gap"] = sum(
                one.language == language for one in pairs
            )
            report[f"{use}, {language}"] = sum(one.pair.language == language for one in ready)
        name = "exam-words-never-open.json" if use == "exam" else "practice-words.json"
        write_json(folder / name, {"pairs": [asdict(one.pair) for one in ready]})
    report["enough"] = all(
        report[f"{use}, {language}"] >= limits["needed"]
        for use in ("practice", "exam")
        for language in LANGUAGES
    )
    write_json(folder / "report.json", report)
    show(report)


def prepare_pairs(
    options: argparse.Namespace, settings: dict, pairs: list[MadeUp]
) -> list[Material]:
    """Finds the sentences of both words. A pair without enough of them is left out."""
    page = settings["proof"]["read"] + settings["proof"]["test"]
    ready = []
    for language in LANGUAGES:
        mine = [one for one in pairs if one.language == language]
        asked = [
            (one, word, bridge)
            for one in mine
            for word, bridges in ((one.kept, one.near_kept), (one.hidden, one.near_hidden))
            for bridge in bridges
        ]
        found = pick_sentences(
            **text_files(options, language),
            pairs=[Pair((word,), bridge[language == "fa"]) for _, word, bridge in asked],
            most=settings["made_up_pairs"]["sentences"],
            seed=settings["seed"],
            **how_we_counted(options, language),
        )
        sentences = {
            (one.kept, word, bridge): gap.sentences
            for (one, word, bridge), gap in zip(asked, found, strict=True)
        }
        for one in mine:
            for near_hidden, near_kept in product(one.near_hidden, one.near_kept):
                joined = Joined(
                    language, one.kept, one.hidden, one.translation, near_kept, near_hidden
                )
                material = prepare(
                    joined,
                    sentences[one.kept, one.kept, near_kept],
                    sentences[one.kept, one.hidden, near_hidden],
                    page,
                )
                if material:
                    ready.append(material)
                    break
    return ready


def run_ai_practice(options: argparse.Namespace) -> None:
    """Makes the questions for the next practice, with words that no practice used before."""
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    limits = settings["ai_practice"]
    folders = options.data / "ai-reader"
    before = sorted(folders.glob("practice-*"))
    for folder in before:
        if not (folder / "marks.json").exists():
            raise SystemExit(f"This practice is not marked yet: {folder}")
        if json.loads((folder / "marks.json").read_text(encoding="utf-8"))["passed"]:
            raise SystemExit("A practice is passed already. Only the Owner opens the exam.")
    if len(before) >= limits["most"]:
        raise SystemExit(f"{len(before)} practices failed, so we stop here (RFC-012).")

    # The pages of the first practice had one word each.
    used = {
        (page["language"], word)
        for folder in before
        for page in read_pages(folder)
        for word in page.get("words", [page.get("word")])
    }
    new = [
        one
        for one in read_joined_pairs(folders / "pairs" / "practice-words.json")
        if used.isdisjoint((one.language, w) for w in (one.kept, one.hidden))
    ]
    chance = np.random.default_rng([settings["seed"], len(before)])
    make_questions(options, "ai_practice", new, folders / f"practice-{len(before) + 1}", chance)


def run_ai_exam(options: argparse.Namespace) -> None:
    """Opens the exam. It works once, only after a passed practice, and shows no words."""
    folders = options.data / "ai-reader"
    folder = folders / "exam"
    if folder.exists():
        raise SystemExit(f"The exam is open already, and it opens only once: {folder}")
    marks = [
        json.loads(file.read_text(encoding="utf-8"))
        for file in folders.glob("practice-*/marks.json")
    ]
    if not any(one["passed"] for one in marks):
        raise SystemExit("No practice is passed yet, so the exam stays closed (RFC-012).")
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    pairs = read_joined_pairs(folders / "pairs" / "exam-words-never-open.json")
    chance = np.random.default_rng([settings["seed"], settings["ai_practice"]["most"]])
    make_questions(options, "ai_exam", pairs, folder, chance)


def make_questions(
    options: argparse.Namespace,
    test: str,
    pairs: list[MadeUp],
    folder: Path,
    chance: np.random.Generator,
) -> None:
    """Chance chooses the pairs. The numbers of the `test` are in the settings."""
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    limits = settings[test]
    ready = prepare_pairs(options, settings, pairs)
    dictionary = read_dictionary(options.data / "dictionary")
    tests = []
    for language in LANGUAGES:
        mine = [one for one in ready if one.pair.language == language]
        chosen = draw_pairs(mine, limits["hidden"], chance)
        longest = settings["proof"]["longest"]
        tests.append(
            make_test(chosen, limits["mixed"], limits["normal"], dictionary, longest, chance)
        )
    questions, pages = number_questions(tests)
    folder.mkdir()
    # The reader looks here first, so a wrong model never answers for an hour in vain.
    write_json(folder / "wanted-reader.json", tested_reader(settings))
    write_json(folder / "answers-open-later.json", {"test": test, "pages": pages})
    write_json(folder / "questions.json", {"questions": questions})
    show(dict(Counter(page["kind"] for page in pages)) | {"questions": len(questions)})
    print(f"The questions: {folder / 'questions.json'}")


def tested_reader(settings: dict) -> dict[str, str]:
    """The names are the ones that tools/ai_reader.py writes in reader.json."""
    return {name.replace("_", " "): value for name, value in settings["ai_reader"].items()}


def read_joined_pairs(file: Path) -> list[MadeUp]:
    if not file.exists():
        raise SystemExit(f"{file} is not there yet. Run this first: parallex ai-words")
    return [read_joined(one) for one in json.loads(file.read_text(encoding="utf-8"))["pairs"]]


def read_joined(saved: dict) -> MadeUp:
    near = {name: [tuple(saved[name])] for name in ("near_kept", "near_hidden")}
    return MadeUp(**(saved | near))


def read_pages(folder: Path) -> list[dict]:
    return json.loads((folder / "answers-open-later.json").read_text(encoding="utf-8"))["pages"]


def run_ai_mark(options: argparse.Namespace) -> None:
    """Marks what tools/ai_reader.py wrote: said.jsonl, with one line for each question."""
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    folder, rule = options.folder, settings["proof"]
    if (folder / "marks.json").exists():
        raise SystemExit(f"Marked already, and a result never changes: {folder / 'marks.json'}")
    if not (folder / "said.jsonl").exists():
        raise SystemExit(f"{folder / 'said.jsonl'} is not there yet, so there is nothing to mark.")
    reader = json.loads((folder / "reader.json").read_text(encoding="utf-8"))
    if any(reader[name] != value for name, value in tested_reader(settings).items()):
        raise SystemExit("This is not the reader that passed part 1 of the exam. It can't count.")

    pages = read_pages(folder)
    said = (folder / "said.jsonl").read_text(encoding="utf-8").splitlines()
    picks = read_picks([line for page in pages for line in page["key"]], map(json.loads, said))
    answers = json.loads((folder / "answers-open-later.json").read_text(encoding="utf-8"))
    limits = settings[answers["test"]]
    needed = Needed(
        limits["hidden_right"],
        limits["mixed_right"],
        limits["normal_right"],
        limits["explained_away"],
        limits["hidden_right_in_each_language"],
    )
    marks = mark_test(pages, picks, Rule(rule["read"], rule["test"], rule["right"]), needed)
    write_json(folder / "marks.json", {"reader": reader} | marks)
    for kind, part in marks["parts"].items():
        print(f"{kind:20} {part['right']} of {part['of']}, needed {part['needed']}")
    for language, right in marks["hidden words in each language"]["right"].items():
        least = marks["hidden words in each language"]["needed"]
        print(f"{f'hidden word, {language}':20} {right}, needed {least}")
    away = marks["explained away"]
    print(f"{'explained away':20} {away['pages']}, at most {away['at most']}")
    show(marks["answers"] | {"all parts together": marks["passed"]})


def seen_words(options: argparse.Namespace) -> dict[str, set[str]]:
    """Words of our ideas, which we know too well, and other forms, which count as another word."""
    seen = {language: set(forms) for language, forms in read_forms(options).items()}
    for _, idea in read_ideas(options).values():
        for language in LANGUAGES:
            for part in idea.all_parts(language):
                seen[language] |= {part, *part.split()}
    return seen


def make_reading(
    options: argparse.Namespace,
    settings: dict,
    ideas: BothWays,
    name: str,
    idea: Idea,
    words: dict,
    everyday: str | None,
) -> None:
    """The first sentences for each big gap of one idea. The rest waits for a reason.

    `everyday` says how many big gaps an everyday pair has, so nobody is impressed by an
    ordinary number."""
    about = {
        "idea": name,
        "words": {language: idea.all_parts(language) for language in ("en", "fa")},
        "texts": {language: report["corpus version"] for language, report in words.items()},
        "seed": settings["seed"],
        "big gaps": settings["big_gaps"] | {"counted": "only when both filters show it"},
    }
    for earlier in find_readings(options, name):
        if all(earlier.about[key] == value for key, value in about.items()):
            # The same words give the same sentences, and the new ones may be open already.
            raise SystemExit(f"This idea has a page already: {earlier.folder}")

    asked, warnings = [], []
    for has in ("en", "fa"):
        if unclear := ideas.unclear(idea, has, SELF_MATCH):
            warnings.append(
                f"We can't tell what only {has} has. Not enough text: {', '.join(unclear)}."
            )
            print(warnings[-1])
            continue
        gaps, big = ideas.gaps(idea, has), ideas.big_gaps(idea, has, **settings["big_gaps"])
        bridges = [n for n in range(len(gaps)) if big[n]]
        for n in sorted(bridges, key=lambda n: -gaps[n]):
            asked.append((float(gaps[n]), has, ideas.anchors[n]))
    if not asked and warnings:
        raise SystemExit("So there is nothing to read yet. This does not mean: no big gap.")
    if not asked:
        raise SystemExit(f"'{name}' has no big gap, so there is nothing to read.")
    if everyday:
        warnings.append(f"Big gaps here: {len(asked)}. An everyday word pair has about {everyday}.")
        warnings.append("A big gap is a place to look, not a difference.")

    def words_near(bridge: tuple[str, str]) -> Callable:
        return lambda language: (
            tuple(idea.all_parts(language)),
            bridge[0] if language == "en" else bridge[1],
        )

    found = find_sentences(options, settings, [(has, words_near(b)) for _, has, b in asked])
    shown, records = [], []
    for number, ((size, has, bridge), gap) in enumerate(zip(asked, found, strict=True), start=1):
        enough = len(gap.found.sentences) == how_many(settings)
        note = (
            f'When you see the reason: parallex reason "{name}" {number} "your reason in one line"'
            if enough
            else "Not enough sentences, so we claim nothing."
        )
        shown.append(replace(gap, note=note, hidden=not enough))
        records.append(
            {"has": has, "bridge": list(bridge), "size": size, "enough sentences": enough}
        )

    folder = options.data / "proof" / f"{datetime.now(UTC):%Y-%m-%d-%H%M%S}-{slug(name)}"
    # The sentences first: if one is wrong, there is no reading either.
    save_sentences(options, found, folder / "sentences")
    page = folder / "read-this.html"
    numbers = settings["proof"]
    write_page(
        f"Why is there a gap? {name}",
        "Read the sentences of each number. Then write the reason that you see in one line. "
        "After that, you get new sentences to test it. " + " ".join(warnings),
        shown,
        numbers["read"],
        numbers["other_language"],
        numbers["longest"],
        page,
    )
    Reading.start(folder, about, records)
    print(f"The page to read: {page}")


def run_reason(options: argparse.Namespace) -> None:
    """Saves the reason. Only then the new sentences open."""
    numbers = tomllib.loads(options.settings.read_text(encoding="utf-8"))["proof"]
    reading = need_reading(options)
    reading.write_reason(options.number, options.reason)
    gap = reading.gap(options.number)
    has, place = gap["has"], ("en", "fa").index(gap["has"])
    pair = Pair(tuple(reading.about["words"][has]), gap["bridge"][place])
    found = read_sentences(reading.folder / "sentences" / f"{has}.parquet", pair)
    new = found.sentences[numbers["read"] : numbers["read"] + numbers["test"]]
    page = reading.folder / f"test-{options.number}.html"
    write_test_page(
        f"Does it hold? {gap['reason']}",
        "How many of these new sentences show this reason? Count the bad ones too, here and on "
        "the first page: spam, or a text that sounds translated. Then type: "
        f'parallex count "{options.idea}" {options.number} --right 0 --bad 0 (with your numbers)',
        new,
        has,
        numbers["longest"],
        page,
    )
    print(f"Saved. The page with new sentences: {page}")


def run_count(options: argparse.Namespace) -> None:
    """Does the reason hold in the new sentences?"""
    numbers = tomllib.loads(options.settings.read_text(encoding="utf-8"))["proof"]
    limits = Limits(numbers["test"], numbers["right"], numbers["bad"])
    reading = need_reading(options)
    answer = reading.count(options.number, options.right, options.bad, numbers["read"], limits)
    print(f"{options.right} of {limits.test}, and we need {limits.right}: {answer}.")
    if answer == "clear reason":
        print(
            "It is not a difference yet. How else would you say this in the other language?\n"
            f'Type: parallex words "{options.idea}" {options.number} WORD WORD\n'
            "Leave the words out when there is no other way to say it."
        )


def run_words(options: argparse.Namespace) -> None:
    """Saves the words we may have forgotten, and gives sentences to check their meaning."""
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    numbers = settings["proof"]
    reading = need_reading(options)
    lacks = "fa" if reading.clear_gap(options.number)["has"] == "en" else "en"
    words = [one_word(options, word, lacks) for word in options.words]
    unchecked = [word for word in words if word not in reading.about["new words"]]
    found = pick_sentences(
        **text_files(options, lacks),
        pairs=[Pair((word,)) for word in unchecked],
        most=numbers["meaning"],
        seed=settings["seed"],
        **how_we_counted(options, lacks),
    )
    enough = {}
    for word, one in zip(unchecked, found, strict=True):
        enough[word] = len(one.sentences) == numbers["meaning"]
        file = reading.folder / "sentences" / f"word-{word}.parquet"
        write_sentences(**text_files(options, lacks), pairs=[Pair((word,))], found=[one], file=file)
        write_test_page(
            f"Does {word} belong to the idea {options.idea}?",
            "In how many of these sentences does the word have the meaning of this idea? Then "
            f'type: parallex meaning "{options.idea}" {word} --right 0 (with your number)',
            one.sentences,
            lacks,
            numbers["longest"],
            reading.folder / f"word-{word}.html",
        )
    # We save the words last. So if something breaks above, you can type them again.
    for word in reading.write_other_words(options.number, words):
        if enough[word]:
            print(f"To check {word}: {reading.folder / f'word-{word}.html'}")
        else:
            reading.judge_word(word, 0, numbers["meaning"], numbers["belongs"])
            print(f"{word} is on too few websites, so we can't use it.")
    count_again(options, settings, reading)


def one_word(options: argparse.Namespace, typed: str, language: str) -> str:
    """The word as we count it, so without vowel signs or capitals. A phrase needs a card."""
    found = " ".join(word for word, _, _ in find_words(typed, language))
    phrases = [card.phrase for card in read_tested_cards(options, language) if card.job == "count"]
    if not found or (" " in found and found not in phrases):
        raise SystemExit(f"We can only count single words and phrases with a card, not '{typed}'.")
    return found


def run_meaning(options: argparse.Namespace) -> None:
    """Does a new word belong to the idea? When all words are checked, we count again."""
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    numbers = settings["proof"]
    reading = need_reading(options)
    word = one_word(options, options.word, "en" if options.word.isascii() else "fa")
    belongs = reading.judge_word(word, options.right, numbers["meaning"], numbers["belongs"])
    print(
        f"{options.right} of {numbers['meaning']}, and we need {numbers['belongs']}: {word} "
        + ("belongs to the idea." if belongs else "does not belong to the idea.")
    )
    count_again(options, settings, reading)


def count_again(options: argparse.Namespace, settings: dict, reading: Reading) -> None:
    """Counts the idea with its new words. The counts of the other steps don't change."""
    if not (ready := reading.ready_to_count()):
        return
    about, big_gaps = reading.about, settings["big_gaps"]
    words = {
        language: about["words"][language] + reading.new_words(language) for language in LANGUAGES
    }
    links = reading.folder / "links"
    if words == about["words"]:
        links = options.data / "links"  # No new words, so these counts are still right.
    else:
        print("Counting again with the new words...")
        count_both_ways(options, words, links)
    ideas = BothWays(Ideas(links, about["seed"]))
    idea = Idea(*([[word] for word in words[language]] for language in ("en", "fa")))
    gaps = {has: ideas.gaps(idea, has) for has in LANGUAGES}
    big = {has: ideas.big_gaps(idea, has, **big_gaps) for has in LANGUAGES}
    unclear = {has: ideas.unclear(idea, has, SELF_MATCH) for has in LANGUAGES}
    for gap in ready:
        has, place = gap["has"], ideas.anchors.index(tuple(gap["bridge"]))
        size = float(gaps[has][place])
        # We see too little of a new word, or it is the bridge word itself.
        cannot_tell = bool(unclear[has]) or isnan(size)
        gap["counted again"] = {
            "size": None if cannot_tell else size,
            "big": None if cannot_tell else bool(big[has][place]),
        }
    reading.save()
    show_reading(options, reading)

    if words != about["words"]:
        known = {(gap["has"], tuple(gap["bridge"])) for gap in about["gaps"]}
        new = [
            f"{ideas.anchors[n][('en', 'fa').index(has)]} ({has})"
            for has in LANGUAGES
            for n in range(len(ideas.anchors))
            if big[has][n] and (has, ideas.anchors[n]) not in known
        ]
        print(f"New big gaps, not read yet: {', '.join(new) or 'none'}")
        use, _ = read_ideas(options)[options.idea]
        rows = [
            f"{options.idea},{language},{word},{use}"
            for language in LANGUAGES
            for word in reading.new_words(language)
        ]
        print("These words stay with the idea. Add them to ideas.csv:\n" + "\n".join(rows))


def run_kind(options: argparse.Namespace) -> None:
    """What kind of reason is it? A person decides, never the Engine."""
    reading = need_reading(options)
    reading.choose_kind(options.number, options.kind)
    gap = reading.gap(options.number)
    if gap["counted again"]["big"] and not gap.get("second source"):
        look_in_wikipedia(options, reading)
    show_reading(options, reading)


def look_in_wikipedia(options: argparse.Namespace, reading: Reading) -> None:
    """Does the gap come back there? We look last, so it can't change how we read (RFC-010)."""
    links = wikipedia(options).data / "links"
    if not is_counted(links):
        print(
            "Not looked up in Wikipedia yet. Run this first: parallex wikipedia\n"
            "Then type the same line again."
        )
        return
    about, gap = reading.about, reading.gap(options.number)
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    words = {
        language: about["words"][language] + reading.new_words(language) for language in LANGUAGES
    }
    idea = Idea(*([[word] for word in words[language]] for language in LANGUAGES))
    ideas = Ideas(links, about["seed"])
    if ideas.never_counted(idea):
        print("Counting Wikipedia again with the new words...")
        links = reading.folder / "wikipedia"
        count_wikipedia(options, words, links)
        ideas = Ideas(links, about["seed"])
    found = came_back(
        ideas,
        idea,
        gap["has"],
        tuple(gap["bridge"]),
        settings["came_back"]["size"],
        about["big gaps"]["draws"],
        SELF_MATCH,
    )
    texts = {language: read_report(links / language)["corpus version"] for language in LANGUAGES}
    reading.look_again(options.number, found | {"texts": texts})


def show_reading(options: argparse.Namespace, reading: Reading) -> None:
    for number, gap in enumerate(reading.about["gaps"], start=1):
        if not (again := gap["counted again"]):
            continue
        after = "can't tell" if again["size"] is None else f"{again['size']:.1f}"
        bridge = gap["bridge"][("en", "fa").index(gap["has"])]
        print(
            f"{number}. {bridge}: the gap was {gap['size']:.1f} and is {after}: {conclusion(gap)}"
        )
        if second := gap.get("second source"):
            size = "" if second["size"] is None else f" (the gap is {second['size']:.1f} there)"
            print(f"   Wikipedia: {second['label']}{size}.")
            if second["label"] == BOTH:
                print("   That doesn't make it special: everyday words have gaps like this too.")
        if again["big"] and not gap["kind"]:
            print(
                f'   What kind of reason is it? parallex kind "{options.idea}" {number} KIND\n'
                + "\n".join(f"   {kind}: {says}" for kind, says in KINDS.items())
            )


def find_readings(options: argparse.Namespace, name: str) -> list[Reading]:
    """All pages of this idea, the oldest first."""
    files = sorted((options.data / "proof").glob("*/reading.json"))
    readings = [Reading(file.parent) for file in files]
    return [reading for reading in readings if reading.about["idea"] == name]


def need_reading(options: argparse.Namespace) -> Reading:
    readings = find_readings(options, options.idea)
    if not readings:
        raise SystemExit(f'No page yet. Run this first: parallex proof "{options.idea}"')
    return readings[-1]


def slug(name: str) -> str:
    return "-".join(name.split())


def how_many(settings: dict) -> int:
    """How many sentences a gap needs: to read, to test, and for the judges."""
    return sum(settings["proof"][use] for use in ("read", "test", "judges"))


def text_files(options: argparse.Namespace, language: str) -> dict:
    return {
        "texts": need_texts(options, language),
        "origins": need_origins(options, language),
        "language": language,
    }


def how_we_counted(options: argparse.Namespace, language: str) -> dict:
    """What `pick_sentences` must know to find the same words as `learning`."""
    how = {"forms": read_forms(options)[language], "phrases": need_phrases(options, language)}
    return how | ({"find_foreign": read_arabic_finder(options)} if language == "fa" else {})


def find_sentences(
    options: argparse.Namespace,
    settings: dict,
    asked: list[tuple[str, Callable]],
) -> list[Gap]:
    """For each gap: the language that has it, and a function that gives its words in a language.

    We ask for all gaps at once, because reading the texts is the slow part.
    """
    pairs, found = {}, {}
    for language in ("en", "fa"):
        pairs[language] = [Pair(*words(language)) for _, words in asked]
        found[language] = pick_sentences(
            **text_files(options, language),
            pairs=pairs[language],
            most=how_many(settings),
            seed=settings["seed"],
            **how_we_counted(options, language),
        )
    return [
        Gap(has, pairs[has][n], found[has][n], pairs[lacks][n], found[lacks][n])
        for n, (has, _) in enumerate(asked)
        for lacks in ("en", "fa")
        if lacks != has
    ]


def save_sentences(options: argparse.Namespace, gaps: list[Gap], folder: Path) -> None:
    """Every sentence of these gaps, in both languages, after the check against the texts."""
    for language in ("en", "fa"):
        sides = [
            (gap.pair, gap.found) if gap.has == language else (gap.other_pair, gap.other_found)
            for gap in gaps
        ]
        write_sentences(
            **text_files(options, language),
            pairs=[pair for pair, _ in sides],
            found=[found for _, found in sides],
            file=folder / f"{language}.parquet",
        )


def start_record(
    options: argparse.Namespace, kind: str, reason: str | None = None
) -> tuple[dict, Path]:
    """What a run depends on, and the folder where its results go."""
    now = datetime.now(UTC)
    links = options.data / "links"
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    texts = {language: read_report(links / language) for language in ("en", "fa")}
    # A part of the Persian report, so a practice run only counts for the same two counts.
    texts["fa"] = texts["fa"] | {"with the simple rule": read_report(links / SIMPLE / "fa")}
    record = {
        "kind": kind,
        "date": now.isoformat(timespec="seconds"),
        "reason": {"text": reason, "added_later": False},
        "attributes": attributes_of(texts, METHOD),
        "texts": texts,
        "code": fingerprint(Path(__file__).parent, "*.py"),
        "word lists": fingerprint(options.word_lists, "*.csv"),
        "seed": settings["seed"],
        "big gaps": settings["big_gaps"],
    }
    return record, options.data / "runs" / f"{now:%Y-%m-%d-%H%M%S}-{kind}"


def attributes_of(texts: dict, method: str | None) -> dict:
    """What can differ between two runs, in words for the dashboard. None means: we don't know."""
    forms = sum(report.get("other forms we count", 0) for report in texts.values())
    return {
        "word_forms": "counted" if forms else "not counted",
        "origin": {language: report.get("origin") for language, report in texts.items()},
        "words_in_the_texts": {
            language: report.get("words in the texts") for language, report in texts.items()
        },
        "several_words": method,
    }


def finish_record(folder: Path, record: dict, result: dict, started: float) -> None:
    record |= {
        "result": {name: value for name, value in result.items() if name != "answers"},
        "seconds": round(time.monotonic() - started, 1),
        "cost": 0,  # It runs on our own computer.
    }
    write_record(folder, record)
    show(
        {name: value for name, value in record["result"].items() if name not in ("limits", "tests")}
    )
    if "tests" in result:
        show(result["tests"])


def write_record(folder: Path, record: dict) -> None:
    write_json(folder / "run.json", record)


def read_records(runs: Path) -> list[dict]:
    return [json.loads(file.read_text("utf-8")) for file in sorted(runs.glob("*/run.json"))]


def read_pairs(options: argparse.Namespace, name: str) -> list[tuple[str, str]]:
    return list(zip(read_words(options, name, "en"), read_words(options, name, "fa"), strict=True))


def read_ideas(options: argparse.Namespace) -> dict[str, tuple[str, Idea]]:
    """The ideas with several words, in the order of the list. With each one: what it is for."""
    ideas: dict[str, tuple[str, Idea]] = {}
    with open(options.word_lists / "ideas.csv", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            use, idea = ideas.setdefault(row["idea"], (row["use"], Idea([], [])))
            if row["use"] != use:
                raise ValueError(f"'{row['idea']}' has two uses on the list: {use}, {row['use']}")
            idea.words(row["language"]).append([row["word"]])
    return ideas


def parts_of(ideas: list[Idea], language: str) -> list[str]:
    return [part for idea in ideas for part in idea.all_parts(language)]


def read_report(folder: Path) -> dict:
    file = folder / "report.json"
    if not file.exists():
        raise SystemExit(f"{file} is not there yet. Run this first: parallex learning")
    return json.loads(file.read_text(encoding="utf-8"))


def fingerprint(folder: Path, files: str) -> str:
    """Changes when any of the files changes. So two runs with the same one used the same files."""
    total = hashlib.sha256()
    for file in sorted(folder.rglob(files)):
        total.update(file.relative_to(folder).as_posix().encode())
        total.update(file.read_bytes())
    return total.hexdigest()[:12]


def read_words(options: argparse.Namespace, name: str, language: str) -> list[str]:
    with open(options.word_lists / f"{name}.csv", encoding="utf-8", newline="") as file:
        return [row[language] for row in csv.DictReader(file)]


def read_rows(options: argparse.Namespace, name: str, language: str, column: str) -> list[str]:
    """One column of a list that has a row for each language, not a pair of words."""
    with open(options.word_lists / f"{name}.csv", encoding="utf-8", newline="") as file:
        return [row[column] for row in csv.DictReader(file) if row["language"] == language]


def show(report: dict) -> None:
    width = max(20, *(len(name) for name in report))
    for name, value in report.items():
        if isinstance(value, bool) or value is None:
            value = {True: "passed", False: "FAILED", None: "can't tell"}[value]
        elif isinstance(value, int):
            value = f"{value:,}"
        elif isinstance(value, float):
            value = f"{value:.0%}"
        print(f"{name:{width}} {value}")
    print()
