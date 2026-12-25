"""The command line: what happens when you type "parallex"."""

import argparse
import csv
import os
import tomllib
from importlib.metadata import version
from pathlib import Path

from parallex.corpus import Source, build_corpus, read_blocks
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
    steps.add_parser("learning", help="count which words stand near each other")
    options = parser.parse_args(arguments)

    if options.step == "corpus":
        run_corpus(options)
    elif options.step == "learning":
        run_learning(options)
    else:
        parser.print_help()


def run_corpus(options: argparse.Namespace) -> None:
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    blocks = options.blocks or settings["blocks"]
    for language, details in settings["corpora"].items():
        source = Source(**details)
        texts = read_blocks(source, blocks, settings["seed"])
        report = build_corpus(language, source, texts, options.data / "texts")
        show(report)


def run_learning(options: argparse.Namespace) -> None:
    # Practice words only. The words of the real test wait until the texts are checked (RFC-001).
    studied = {
        "fa": read_words(options, "choices", "fa"),
        "en": read_words(options, "practice", "en"),
    }
    for language, words in studied.items():
        texts = options.data / "texts" / f"{language}.parquet"
        if not texts.exists():
            raise SystemExit(f"{texts} is not there yet. Run this first: parallex corpus")
        anchors = read_words(options, "anchors", language)
        print(language)
        show(count_neighbors(texts, words, anchors, options.data / "links" / language))


def read_words(options: argparse.Namespace, name: str, language: str) -> list[str]:
    with open(options.word_lists / f"{name}.csv", encoding="utf-8", newline="") as file:
        return [row[language] for row in csv.DictReader(file)]


def show(report: dict) -> None:
    for name, value in report.items():
        print(f"{name:20} {value:,}" if isinstance(value, int) else f"{name:20} {value}")
    print()
