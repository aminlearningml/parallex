"""Leaves out texts about health (RFC-002).

In Persian, texts about health are often translated and copied from site to site, and the learned
score doesn't see it well. So we leave the whole topic out, in both languages. If we did it only
in Persian, English would have a topic that Persian doesn't have. Then a word such as «blood»
would look different in the two languages, only because of our filter.
"""

import json
from pathlib import Path

import duckdb

SHARE = 0.02  # A text is about health when at least 1 in 50 words is a health word...
AT_LEAST = 2  # ...and there are at least 2 of them.


def leave_out_health(texts: Path, origins: Path, health_words: list[str]) -> dict:
    """Texts about health become "unchecked". The new column `health` says which ones they are."""
    unfinished = origins.with_suffix(".unfinished")
    with duckdb.connect() as db:
        db.execute(
            """
            CREATE TEMP TABLE topics AS
            SELECT
                text_id,
                len(words) AS size,
                len(list_filter(words, lambda word: list_contains($health_words, word))) AS found,
                found >= $at_least AND found >= $share * size AS health
            FROM (
                SELECT text_id, string_split(clean_text, ' ') AS words
                FROM read_parquet($texts)
            )
            """,
            {
                "health_words": health_words,
                "at_least": AT_LEAST,
                "share": SHARE,
                "texts": str(texts),
            },
        )
        db.execute(
            """
            CREATE TEMP TABLE marked AS
            SELECT
                marks.* REPLACE (
                    CASE WHEN topics.health AND marks.origin = 'native'
                        THEN 'unchecked' ELSE marks.origin END AS origin
                ),
                topics.health,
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
        health, native, words, all_words = db.execute(
            """
            SELECT
                count(*) FILTER (health),
                count(*) FILTER (origin = 'native'),
                coalesce(sum(size) FILTER (origin = 'native'), 0),
                sum(size)
            FROM marked
            """
        ).fetchone()
    unfinished.replace(origins)

    report = {
        "about health": health,
        "native, without health": native,
        "words we keep": int(words),
        "share of all words we keep": float(words / all_words),
    }
    file = origins.with_suffix(".json")
    before = json.loads(file.read_text(encoding="utf-8"))
    file.write_text(json.dumps(before | report, indent=2), encoding="utf-8")
    return report
