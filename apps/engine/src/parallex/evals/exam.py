"""The exam for ideas with several words: does each word earn its place? (RFC-003)

Each idea has one word that does two jobs, and two words in the other language, one for each
job: *orange* does the jobs of پرتقال and نارنجی. We test both of those words. We keep one,
and swap the other for every word of its language on our lists. The right word must fit better
than nearly all the others: less is missing, and less is too much.

It is a sealed exam, like the first real run. The words are in word-lists/ideas.csv.
"""

from pathlib import Path

from parallex.comparison import Idea, Ideas
from parallex.evals.practice import SELF_MATCH
from parallex.evals.real import FAILED, FILTER, NOT_FINISHED, PASSED, refuse_second_look

WORDS = 20  # The first 20 clear words, in the order of the list. The last idea is a spare.
NEEDED = 14
BEST = 5  # A word earns its place in the best 5 of 100.


def refuse_findings(uses: dict[str, str]) -> None:
    """`uses` says what each idea is for. We skip the ones that were in an exam before.

    Before we agree how big a gap counts, nobody may see the gaps of a hard idea."""
    if names := [name for name, use in uses.items() if use not in ("exam", "used")]:
        raise SystemExit(
            f"No exam: these ideas are not exam words: {', '.join(names)}. "
            "First we must agree how big a gap counts as a difference (RFC-003)."
        )
    if "exam" not in uses.values():
        raise SystemExit("No exam: all the exam words on the list are used up. Choose new ones.")


def refuse_seen_words(records: list[dict], words: list[str], why_again: str | None) -> int:
    """Says how often these words were in an exam, with this one. New words are a new exam."""
    seen = [record for record in records if set(record.get("exam words", [])) & set(words)]
    return refuse_second_look(seen, why_again, "exam", "exam")


def mark_exam(ideas: Ideas, asked: dict[str, Idea], others: dict[str, list[str]]) -> dict:
    """`others` are the words of each language that we swap in."""
    answers = []
    for name, idea in asked.items():
        one, two = ("en", "fa") if len(idea.en) == 1 else ("fa", "en")
        # When one word is unclear, we can't tell what is missing. So the idea doesn't count.
        unclear = ideas.unclear(idea, one, SELF_MATCH)
        for word, kept in zip(idea.words(two), reversed(idea.words(two)), strict=True):
            answers.append(
                {
                    "idea": name,
                    "one word": idea.words(one)[0][0],
                    "kept": kept[0],
                    "word": word[0],
                    "unclear words": unclear,
                }
                | find_place(ideas, idea, one, kept, word, others[two])
            )
    return judge(answers) | {"answers": answers}


def find_place(
    ideas: Ideas, idea: Idea, one: str, kept: list[str], word: list[str], others: list[str]
) -> dict:
    """Place 1 means: this word fits better than any other word."""

    def misfit(candidate: list[str]) -> float:
        two = [kept, candidate]
        swapped = Idea(idea.en, two) if one == "en" else Idea(two, idea.fa)
        return ideas.misfit(swapped)

    mine = misfit(word)
    others = [other for other in others if [other] not in (kept, word)]
    left = {other: misfit([other]) for other in others}
    # With a tie, the other word wins. So equal numbers never look like a win.
    better = sorted((other for other in others if left[other] <= mine), key=left.get)
    place, limit = len(better) + 1, BEST * len(others) // 100
    return {
        "place": place,
        "limit": limit,
        "other words": len(others),
        "right": place <= limit,
        "came first": better[:3],
    }


def judge(answers: list[dict]) -> dict:
    count = [answer for answer in answers if not answer["unclear words"]][:WORDS]
    right = sum(answer["right"] for answer in count)
    if len(count) < WORDS:
        result = NOT_FINISHED
    else:
        result = PASSED if right >= NEEDED else FAILED
    return {"result": result, "words that count": len(count), "words that earn their place": right}


def write_exam_sheet(
    result: dict, texts: dict, number: int, why_again: str | None, file: Path
) -> None:
    corpora = "; ".join(
        f"{language}: {report['corpus version']} ({report['license']})"
        for language, report in texts.items()
    )
    clear = [answer for answer in result["answers"] if not answer["unclear words"]]
    unclear = [answer for answer in result["answers"] if answer["unclear words"]]
    lines = [
        f"# Answer Sheet: Ideas With Several Words, Exam {number}",
        "",
        f"**Result: {result['result']}**",
        "",
        f"**{result['words that earn their place']} of {result['words that count']}** words earn "
        f"their place. Needed: {NEEDED} of {WORDS}.",
        "",
        "- **What a pass means:** in these texts, the Engine can tell the right words of an idea "
        "from other words. It doesn't show that a list of words is complete, or that a "
        "difference is true. It says nothing about how people think.",
        f"- **Texts:** {corpora}. {FILTER}",
    ]
    if why_again:
        lines.append(f"- **Not the first look.** Why it was opened again: {why_again}")
    for title, part in [
        ("The Words That Count", clear[:WORDS]),
        ("Spare Words", clear[WORDS:]),
        ("Not Enough Text", unclear),
    ]:
        if part:
            lines += ["", f"## {title}", *table(part)]
    file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def table(answers: list[dict]) -> list[str]:
    lines = [
        "| One word, two jobs | We kept | We tested | Place | Needed | What came first | Mark |",
        "| :--- | :--- | :--- | ---: | ---: | :--- | :--- |",
    ]
    for answer in answers:
        if answer["unclear words"]:
            mark = f"can't tell: {', '.join(answer['unclear words'])}"
        else:
            mark = "right" if answer["right"] else "WRONG"
        lines.append(
            f"| {answer['one word']} | {answer['kept']} | {answer['word']} "
            f"| {answer['place']} of {answer['other words'] + 1} | {answer['limit']} "
            f"| {', '.join(answer['came first'])} | {mark} |"
        )
    return lines
