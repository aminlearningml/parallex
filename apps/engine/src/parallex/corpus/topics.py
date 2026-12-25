"""Leaves out texts about some topics, in both languages (RFC-002).

Health: in Persian, these texts are often translated and copied from site to site, and the
learned score doesn't see it well. Porn: these pages are often machine-translated spam.

We leave a topic out in both languages. If we did it only in Persian, English would have a topic
that Persian doesn't have. Then a word such as «blood» would look different in the two languages,
only because of our filter.
"""

import json
from pathlib import Path

import duckdb

SHARE = 0.02  # A text is about a topic when at least 1 in 50 words is on the list of the topic...
AT_LEAST = 2  # ...and there are at least 2 of them.


def leave_out_topics(texts: Path, origins: Path, topics: dict[str, list[str]]) -> dict:
    """Texts about a topic become "unchecked". The new column `topic` says why.

    `topics` has a list of words for each topic. If a text has two topics, the first one counts.
    """
    values = {"at_least": AT_LEAST, "share": SHARE, "texts": str(texts)}
    choices = ""
    for number, (topic, words) in enumerate(topics.items()):
        values |= {f"topic_{number}": topic, f"words_{number}": words}
        found = f"len(list_filter(words, lambda word: list_contains($words_{number}, word)))"
        choices += f"WHEN {found} >= greatest($at_least, $share * len(words)) "
        choices += f"THEN $topic_{number}\n"

    unfinished = origins.with_suffix(".unfinished")
    with duckdb.connect() as db:
        db.execute(
            f"""
            CREATE TEMP TABLE topics AS
            SELECT text_id, len(words) AS size, CASE {choices} END AS topic
            FROM (
                SELECT text_id, string_split(clean_text, ' ') AS words
                FROM read_parquet($texts)
            )
            """,
            values,
        )
        db.execute(
            """
            CREATE TEMP TABLE marked AS
            SELECT
                marks.* REPLACE (
                    CASE WHEN topics.topic IS NOT NULL AND marks.origin = 'native'
                        THEN 'unchecked' ELSE marks.origin END AS origin
                ),
                topics.topic,
                topics.size,
                marks.file_row_number AS place
            FROM read_parquet($origins, file_row_number = true) AS marks
            JOIN topics USING (text_id)
            """,
            {"origins": str(origins)},
        )
        db.execute(
            "COPY (SELECT * EXCLUDE (file_row_number, size, place) FROM marked ORDER BY place) "
            "TO $file (FORMAT parquet)",
            {"file": str(unfinished)},
        )
        found = dict(
            db.execute(
                "SELECT topic, count(*) FROM marked WHERE topic IS NOT NULL GROUP BY topic"
            ).fetchall()
        )
        native, words, all_words = db.execute(
            """
            SELECT
                count(*) FILTER (origin = 'native'),
                coalesce(sum(size) FILTER (origin = 'native'), 0),
                sum(size)
            FROM marked
            """
        ).fetchone()
    unfinished.replace(origins)

    report = {
        **{f"about {topic}": found.get(topic, 0) for topic in topics},
        "native, without these topics": native,
        "words we keep": int(words),
        "share of all words we keep": float(words / all_words),
    }
    file = origins.with_suffix(".json")
    before = json.loads(file.read_text(encoding="utf-8"))
    file.write_text(json.dumps(before | report, indent=2), encoding="utf-8")
    return report
