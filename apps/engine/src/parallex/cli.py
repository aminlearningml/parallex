"""The command line: what happens when you type "parallex"."""

import argparse
import csv
import hashlib
import json
import os
import time
import tomllib
from collections.abc import Callable
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

from parallex.comparison import Idea, Ideas, compare, write_gaps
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
from parallex.evals import (
    ALSO_REPORTED,
    SELF_MATCH,
    find_known_reasons,
    judge_big_gaps,
    judge_made_up_words,
    mark,
    mark_exam,
    mark_real,
    pick_known_reasons,
    refuse_findings,
    refuse_real_run,
    refuse_second_look,
    refuse_seen_words,
    refuse_without_practice,
    table_of_big_gaps,
    table_of_made_up_words,
    try_big_gaps,
    try_made_up_words,
    write_answer_sheet,
    write_exam_sheet,
    write_real_sheet,
)
from parallex.evidence import Gap, Pair, pick_sentences, write_page, write_sentences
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
    run.add_argument("--real", action="store_true", help="open the exam: the real test, once")
    run.add_argument("--again", metavar="WHY", help="open the exam again, and write down why")
    exam = steps.add_parser("exam", help="open the exam for ideas with several words, once")
    exam.add_argument("--again", metavar="WHY", help="open it again, and write down why")
    steps.add_parser("proof", help="real sentences for 10 gaps with a reason we know, to read")
    options = parser.parse_args(arguments)

    if options.step == "corpus":
        run_corpus(options)
    elif options.step == "origin":
        run_origin(options)
    elif options.step == "learning":
        run_learning(options)
    elif options.step == "run":
        run_test(options)
    elif options.step == "exam":
        run_exam(options)
    elif options.step == "proof":
        run_proof(options)
    else:
        parser.print_help()


def run_corpus(options: argparse.Namespace) -> None:
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    finders = {"fa": {"find_foreign": read_arabic_finder(options)}}
    for language, details in settings["corpora"].items():
        blocks = options.blocks or details["blocks"]
        source = Source(**{name: value for name, value in details.items() if name != "blocks"})
        texts = read_blocks(source, blocks, settings["seed"])
        report = build_corpus(
            language, source, texts, options.data / "texts", **finders.get(language, {})
        )
        show(report)


def read_arabic_finder(options: argparse.Namespace) -> Callable[[str], list[tuple[int, int]]]:
    # Persian pages quote Arabic, such as verses. English pages need nothing: another alphabet.
    signs = {"arabic": set(), "persian": set()}
    with open(options.word_lists / "arabic-or-persian.csv", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            signs[row["language"]].add(row["word"])
    return arabic_finder(**signs)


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


def need_origins(options: argparse.Namespace, language: str) -> Path:
    origins = options.data / "origins" / f"{language}.parquet"
    if not origins.exists():
        raise SystemExit(f"{origins} is not there yet. Run this first: parallex origin")
    return origins


def run_learning(options: argparse.Namespace) -> None:
    # We also count the words of the real test here. Counting shows no answers: nothing compares
    # them with a Persian word until somebody opens an exam: `parallex run --real` for the first
    # one, and `parallex exam` for the ideas with several words.
    ideas = [idea for _, idea in read_ideas(options).values()]
    studied = {
        "fa": [*read_words(options, "choices", "fa"), ALSO_REPORTED[1], *parts_of(ideas, "fa")],
        "en": [
            *read_words(options, "practice", "en"),
            *read_words(options, "everyday", "en"),
            *read_words(options, "easy", "en"),
            ALSO_REPORTED[0],
            *parts_of(ideas, "en"),
        ],
    }
    forms = read_forms(options)
    for language, words in studied.items():
        texts = need_texts(options, language)
        anchors = read_words(options, "anchors", language)
        print(language)
        folder = options.data / "links" / language
        origins = None if options.all_texts else need_origins(options, language)
        show(count_neighbors(texts, words, anchors, folder, forms[language], origins))


def read_forms(options: argparse.Namespace) -> dict[str, dict[str, str]]:
    # Persian has no forms yet: Hazm did not make the practice run better (RFC-001, step 6).
    forms, words = (read_words(options, "forms", column) for column in ("form", "en"))
    return {"fa": {}, "en": dict(zip(forms, words, strict=True))}


def run_test(options: argparse.Namespace) -> None:
    """Scores the words, marks the answers, and writes down what the run depended on."""
    started = time.monotonic()
    links = options.data / "links"
    choices = read_words(options, "choices", "fa")
    record, folder = start_record(options, "real" if options.real else "practice")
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
    else:
        pairs = read_pairs(options, "practice")
        compare(links, [en for en, _ in pairs], choices, record["seed"], scores)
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
        big = try_big_gaps(ideas, known, used, **record["big gaps"])
        result["tests"] |= judge_made_up_words(made_up) | judge_big_gaps(big)
        more = [*table_of_big_gaps(big), "", *table_of_made_up_words(made_up)]
        write_answer_sheet(result, origins, sheet, more=more)
        record |= {"made-up words": made_up, "big gaps found": big}

    finish_record(folder, record, result, started)
    print(f"The answer sheet: {sheet}")


def run_exam(options: argparse.Namespace) -> None:
    """The exam for ideas with several words (RFC-003): does each word earn its place?"""
    started = time.monotonic()
    links = options.data / "links"
    record, folder = start_record(options, "exam")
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
    write_gaps(ideas, asked, SELF_MATCH, big["size"], big["draws"], folder / "gaps.parquet")
    sheet = folder / "answer-sheet.md"
    write_exam_sheet(result, record["texts"], number, why_again, sheet)
    finish_record(folder, record, result, started)
    print(f"The answer sheet: {sheet}")


def run_proof(options: argparse.Namespace) -> None:
    """A page to read: can a person see the reason for a gap, when we know it already? (RFC-005)"""
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    seed, numbers = settings["seed"], settings["proof"]
    files = {
        language: {
            "texts": need_texts(options, language),
            "origins": need_origins(options, language),
            "language": language,
        }
        for language in ("en", "fa")
    }
    # Only ideas of past exams. We have seen their answers, so there is nothing to spoil.
    listed = read_ideas(options).items()
    used = {name: idea for name, (use, idea) in listed if use == "used"}
    for language in files:
        read_report(options.data / "links" / language)  # Stops here if nothing is counted yet.
    known = find_known_reasons(Ideas(options.data / "links", seed), used, **settings["big_gaps"])

    # Both languages at once, because reading the texts is the slow part.
    pairs = {language: [Pair(*one.words(language)) for one in known] for language in files}
    more = {
        "en": {"forms": read_forms(options)["en"]},
        "fa": {"find_foreign": read_arabic_finder(options)},
    }
    most = numbers["read"] + numbers["test"] + numbers["judges"]
    found = {
        language: pick_sentences(
            **files[language], pairs=asked, most=most, seed=seed, **more[language]
        )
        for language, asked in pairs.items()
    }
    enough = [len(found[one.has][n].sentences) == most for n, one in enumerate(known)]
    chosen = pick_known_reasons(known, enough, seed)

    folder = options.data / "proof" / f"{datetime.now(UTC):%Y-%m-%d-%H%M%S}-known"
    gaps = []
    for number in chosen:
        has = known[number].has
        lacks = "fa" if has == "en" else "en"
        gaps.append(
            Gap(
                has,
                pairs[has][number],
                found[has][number],
                pairs[lacks][number],
                found[lacks][number],
            )
        )
    for language in files:
        asked = [pairs[language][number] for number in chosen]
        picked = [found[language][number] for number in chosen]
        write_sentences(
            **files[language], pairs=asked, found=picked, file=folder / f"{language}.parquet"
        )
    page = folder / "read-this.html"
    # Nothing from the other language: those sentences sometimes contain the missing word.
    write_page(gaps, numbers["read"], other=0, longest=numbers["longest"], file=page)
    answers = {
        str(place): {"idea": known[n].idea, "the word we took away": known[n].gone}
        for place, n in enumerate(chosen, start=1)
    }
    (folder / "answers-open-later.json").write_text(
        json.dumps(answers, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"The page to read: {page}")


def start_record(options: argparse.Namespace, kind: str) -> tuple[dict, Path]:
    """What a run depends on, and the folder where its results go."""
    now = datetime.now(UTC)
    links = options.data / "links"
    settings = tomllib.loads(options.settings.read_text(encoding="utf-8"))
    record = {
        "kind": kind,
        "date": now.isoformat(timespec="seconds"),
        "texts": {language: read_report(links / language) for language in ("en", "fa")},
        "code": fingerprint(Path(__file__).parent, "*.py"),
        "word lists": fingerprint(options.word_lists, "*.csv"),
        "seed": settings["seed"],
        "big gaps": settings["big_gaps"],
    }
    return record, options.data / "runs" / f"{now:%Y-%m-%d-%H%M%S}-{kind}"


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
    text = json.dumps(record, indent=2, ensure_ascii=False)
    (folder / "run.json").write_text(text, encoding="utf-8")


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
