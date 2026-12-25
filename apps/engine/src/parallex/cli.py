"""The command line: what happens when you type "parallex"."""

import argparse
import csv
import hashlib
import json
import os
import time
import tomllib
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

from parallex.comparison import compare
from parallex.corpus import (
    Sign,
    Source,
    arabic_finder,
    build_corpus,
    find_signs,
    leave_out_topics,
    mark_native,
    read_blocks,
)
from parallex.evals import mark, refuse_real_run, write_answer_sheet
from parallex.learning import count_neighbors


def main(arguments: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="parallex", description="The Parallex Engine.")
    parser.add_argument("--version", action="version", version=version("parallex-engine"))
    parser.add_argument("--settings", type=Path, default="settings.toml")
    parser.add_argument("--data", type=Path, default=os.environ.get("PARALLEX_DATA", "data"))
    parser.add_argument("--word-lists", type=Path, default="word-lists")
    steps = parser.add_subparsers(title="steps", dest="step")
    corpus = steps.add_parser("corpus", help="get and clean the texts")
    corpus.add_argument("--blocks", type=int, help="read fewer blocks, for a quick try")
    steps.add_parser("origin", help="find the texts that look native")
    learning = steps.add_parser("learning", help="count which words stand near each other")
    learning.add_argument("--all-texts", action="store_true", help="also texts that are not native")
    run = steps.add_parser("run", help="compare the words and mark the answers (a practice run)")
    run.add_argument("--real", action="store_true", help="the real test, only on checked texts")
    options = parser.parse_args(arguments)

    if options.step == "corpus":
        run_corpus(options)
    elif options.step == "origin":
        run_origin(options)
    elif options.step == "learning":
        run_learning(options)
    elif options.step == "run":
        run_practice(options)
    else:
        parser.print_help()


def run_corpus(options: argparse.Namespace) -> None:
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    # Persian pages quote Arabic, such as verses. English pages need nothing: another alphabet.
    signs = {"arabic": set(), "persian": set()}
    with open(options.word_lists / "arabic-or-persian.csv", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            signs[row["language"]].add(row["word"])
    find_arabic = arabic_finder(**signs)
    finders = {"fa": {"find_foreign": find_arabic}}
    for language, details in settings["corpora"].items():
        blocks = options.blocks or details["blocks"]
        source = Source(**{name: value for name, value in details.items() if name != "blocks"})
        texts = read_blocks(source, blocks, settings["seed"])
        report = build_corpus(
            language, source, texts, options.data / "texts", **finders.get(language, {})
        )
        show(report)


def run_origin(options: argparse.Namespace) -> None:
    with open(options.word_lists / "translation-signs.csv", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    folder = options.data / "origins"
    signs = {
        language: [Sign(row["sign"], row["pattern"]) for row in rows if row["language"] == language]
        for language in ("fa", "en")
    }
    show(find_signs(need_texts(options, "fa"), signs["fa"], folder))
    teachers = [row["sign"] for row in rows if row["teaches"] == "yes"]
    with open(options.word_lists / "foreign-publishers.csv", encoding="utf-8", newline="") as file:
        foreign = [row["site"] for row in csv.DictReader(file)]
    origins = folder / "fa.parquet"
    show(mark_native(need_texts(options, "fa"), origins, teachers, foreign, settings["seed"]))
    # The danger is English inside Persian, not the other way around. So for English,
    # a text without a sign is good enough (RFC-002).
    show(find_signs(need_texts(options, "en"), signs["en"], folder, no_sign="native"))

    with open(options.word_lists / "left-out-topics.csv", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    for language in ("fa", "en"):
        topics = {}
        for row in rows:
            if row["language"] == language:
                topics.setdefault(row["topic"], []).append(row["word"])
        print(language)
        show(
            leave_out_topics(need_texts(options, language), folder / f"{language}.parquet", topics)
        )


def need_texts(options: argparse.Namespace, language: str) -> Path:
    texts = options.data / "texts" / f"{language}.parquet"
    if not texts.exists():
        raise SystemExit(f"{texts} is not there yet. Run this first: parallex corpus")
    return texts


def run_learning(options: argparse.Namespace) -> None:
    # Practice words only. The words of the real test wait until the texts are checked (RFC-001).
    studied = {
        "fa": read_words(options, "choices", "fa"),
        "en": read_words(options, "practice", "en"),
    }
    # Persian has no forms yet: Hazm did not make the practice run better (RFC-001, step 6).
    forms = {
        "fa": {},
        "en": dict(
            zip(
                read_words(options, "forms", "form"),
                read_words(options, "forms", "en"),
                strict=True,
            )
        ),
    }
    for language, words in studied.items():
        texts = need_texts(options, language)
        anchors = read_words(options, "anchors", language)
        print(language)
        folder = options.data / "links" / language
        origins = None if options.all_texts else options.data / "origins" / f"{language}.parquet"
        if origins and not origins.exists():
            raise SystemExit(f"{origins} is not there yet. Run this first: parallex origin")
        show(count_neighbors(texts, words, anchors, folder, forms[language], origins))


def run_practice(options: argparse.Namespace) -> None:
    """Scores the practice words, marks them, and writes down what the run depended on."""
    started = time.monotonic()
    links = options.data / "links"
    reports = {language: read_report(links / language) for language in ("en", "fa")}
    origins = {language: report["origin"] for language, report in reports.items()}
    if options.real:
        refuse_real_run(origins)
        raise SystemExit("The real run is not built yet. It comes after the translation filter.")

    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    pairs = list(
        zip(
            read_words(options, "practice", "en"),
            read_words(options, "practice", "fa"),
            strict=True,
        )
    )
    now = datetime.now(UTC)
    folder = options.data / "runs" / f"{now:%Y-%m-%d-%H%M%S}-practice"
    choices = read_words(options, "choices", "fa")
    compare(links, [en for en, _ in pairs], choices, settings["seed"], folder / "scores.parquet")
    result = mark(folder / "scores.parquet", pairs)
    write_answer_sheet(result, origins, folder / "answer-sheet.md")

    record = {
        "kind": "practice",
        "date": now.isoformat(timespec="seconds"),
        "texts": reports,
        "code": fingerprint(Path(__file__).parent, "*.py"),
        "word lists": fingerprint(options.word_lists, "*.csv"),
        "seed": settings["seed"],
        "result": {name: value for name, value in result.items() if name != "answers"},
        "seconds": round(time.monotonic() - started, 1),
        "cost": 0,  # It runs on our own computer.
    }
    (folder / "run.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    show(
        {name: value for name, value in record["result"].items() if name not in ("limits", "tests")}
    )
    show(result["tests"])
    print(f"The answer sheet: {folder / 'answer-sheet.md'}")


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
