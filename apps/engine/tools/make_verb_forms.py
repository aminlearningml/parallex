"""Makes the verb forms in word-lists/phrase-forms.csv: دارم, ندارم, داشتم and so on.

Persian verbs are regular once you know their two stems, so we write the forms with a rule. The
other rows of the list are written by hand and stay. Run it again when a card needs a new verb:

    python tools/make_verb_forms.py
"""

import csv
from pathlib import Path

LIST = Path(__file__).parent.parent / "word-lists" / "phrase-forms.csv"

# The word, the past stem, the present stem, and present stems that we don't take alone.
# «دار» alone is nearly always something else, as in «دوست دکان دار من». «ده» is also ten, «دهه» a
# decade and «دهن» a mouth.
VERBS = [
    ("داشتن", "داشت", "دار", {"دار"}),
    ("کردن", "کرد", "کن", set()),
    ("نمودن", "نمود", "نمای", set()),
    ("دادن", "داد", "ده", {"ده", "دهه", "دهن"}),
]
# «میدم» and «بده»: spoken, دادن has a stem of its own.
SPOKEN = {
    "دادن": [
        start + "د" + end
        for start in ("می", "نمی", "ب")
        for end in ("م", "ی", "ه", "یم", "ید", "ین", "ن")
    ]
}

PAST = ["", "م", "ی", "یم", "ید", "ند", "ن", "ه"]  # The last but one is spoken: داشتن for داشتند.
PRESENT = ["", "م", "ی", "د", "یم", "ید", "ند", "ه", "ن", "ین"]  # Spoken: داره, دارن, دارین
HAVE = ["هام", "های", "هایم", "هاید", "هاند", "هاست"]  # «داشته‌ام», without its half-space
SOMEONE = ["م", "ت", "ش", "مان", "تان", "شان"]  # «دارمت»: I ... you


def forms_of(past: str, present: str, not_alone: set[str]) -> list[str]:
    simple = [start + past + end for start in ("", "ن") for end in PAST]
    simple += [start + present + end for start in ("", "ن", "ب") for end in PRESENT]
    long = [start + past + end for start in ("می", "نمی") for end in PAST]
    long += [start + present + end for start in ("می", "نمی") for end in PRESENT if end]
    have = [start + past + end for start in ("", "ن") for end in HAVE]
    # Only where a person stands before it: «دارم» + «ت». And the noun: «داشتن» + «ت».
    people = [past + "م", past + "یم", present + "م", present + "یم", "می" + present + "م"]
    whom = [form + end for form in [*people, "ن" + present + "م", past + "ن"] for end in SOMEONE]
    return [form for form in dict.fromkeys(simple + long + have + whom) if form not in not_alone]


def main() -> None:
    with open(LIST, encoding="utf-8", newline="") as file:
        rows = [(row["language"], row["word"], row["form"]) for row in csv.DictReader(file)]
    verbs = {word for word, *_ in VERBS} | {"فرادادن"}
    rows = [row for row in rows if row[1] not in verbs]
    for word, *stems in VERBS:
        forms = dict.fromkeys([*forms_of(*stems), *SPOKEN.get(word, [])])
        rows += [("fa", word, form) for form in forms]
        if word == "دادن":  # «گوش فرادادن» is to listen, often written as one word.
            rows += [("fa", "فرادادن", "فرا" + form) for form in forms]
    with open(LIST, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["language", "word", "form"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
