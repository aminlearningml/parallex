"""The command line: what happens when you type "parallex"."""

import argparse
from importlib.metadata import version


def main(arguments: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="parallex",
        description="The Parallex Engine. It has no steps yet: the first one is corpus.",
    )
    parser.add_argument("--version", action="version", version=version("parallex-engine"))
    parser.parse_args(arguments)
    parser.print_help()
