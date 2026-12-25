"""The command line: what happens when you type "parallex"."""

import argparse
import os
import tomllib
from importlib.metadata import version
from pathlib import Path

from parallex.corpus import Source, build_corpus, read_blocks


def main(arguments: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="parallex", description="The Parallex Engine.")
    parser.add_argument("--version", action="version", version=version("parallex-engine"))
    parser.add_argument("--settings", type=Path, default="settings.toml")
    parser.add_argument("--data", type=Path, default=os.environ.get("PARALLEX_DATA", "data"))
    steps = parser.add_subparsers(title="steps", dest="step")
    corpus = steps.add_parser("corpus", help="get and clean the texts")
    corpus.add_argument("--blocks", type=int, help="read fewer blocks, for a quick try")
    options = parser.parse_args(arguments)

    if options.step == "corpus":
        run_corpus(options)
    else:
        parser.print_help()


def run_corpus(options: argparse.Namespace) -> None:
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    blocks = options.blocks or settings["blocks"]
    for language, details in settings["corpora"].items():
        source = Source(**details)
        texts = read_blocks(source, blocks, settings["seed"])
        report = build_corpus(language, source, texts, options.data / "texts")
        for name, value in report.items():
            print(f"{name:20} {value:,}" if isinstance(value, int) else f"{name:20} {value}")
        print()
