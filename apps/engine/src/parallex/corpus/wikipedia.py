"""Marks the translated articles of Wikipedia (RFC-010).

Two signs say that an article was translated:
- Somebody used Wikipedia's own translation tool. We know this from the edit history, and keep the
  numbers of those articles in a list.
- The end of the article names another Wikipedia as its source.

An article that was translated by hand, without a sign, is missed.
"""

import json
from pathlib import Path

import duckdb

from parallex.corpus.clean import ONE_FORM
from parallex.corpus.origin import Sign

TOOL = "translation tool"
END = (
    1500  # Letters we look at, at the end. The sources stand there, and after them the categories.
)


def mark_articles(texts: Path, translated: list[str], signs: list[Sign], folder: Path) -> dict:
    """Writes one row for each article: its origin, and the sign we found.

    `translated` are the numbers of the articles that were made with the translation tool.
    """
    language = texts.stem
    folder.mkdir(parents=True, exist_ok=True)
    file, report_file = folder / f"{language}.parquet", folder / f"{language}.json"
    report_file.unlink(missing_ok=True)  # No report means: this file is not finished.
    # Letters with one form come first, and then the letters that we take away.
    letters = sorted(
        ((chr(old), new or "") for old, new in ONE_FORM.items()), key=lambda x: not x[1]
    )
    values = {
        "texts": str(texts),
        "translated": translated,
        "tool": TOOL,
        "end": END,
        "old": "".join(old for old, _ in letters),
        "new": "".join(new for _, new in letters),
    }
    checks = ""
    for number, sign in enumerate(signs):
        values |= {f"pattern_{number}": sign.pattern, f"name_{number}": sign.name}
        checks += f"WHEN regexp_matches(sources, $pattern_{number}) THEN $name_{number}\n"

    with duckdb.connect() as db:
        db.execute(
            f"""
            CREATE TEMP TABLE found AS
            SELECT
                place,
                text_id,
                size,
                CASE
                    WHEN text_id IN (SELECT unnest($translated::VARCHAR[])) THEN $tool
                    {checks}
                END AS sign
            FROM (
                SELECT
                    file_row_number AS place,
                    text_id,
                    len(string_split(clean_text, ' ')) AS size,
                    translate(right(text, $end), $old, $new) AS sources
                FROM read_parquet($texts, file_row_number = true)
            )
            """,
            values,
        )
        db.sql(
            """
            SELECT
                text_id,
                CASE WHEN sign IS NULL THEN 'native' ELSE 'translated' END AS origin,
                sign
            FROM found
            ORDER BY place
            """
        ).write_parquet(str(file))
        total, native, words, all_words = db.execute(
            """
            SELECT
                count(*),
                count(*) FILTER (sign IS NULL),
                coalesce(sum(size) FILTER (sign IS NULL), 0),
                sum(size)
            FROM found
            """
        ).fetchone()
        by_sign = db.execute(
            "SELECT sign, count(*) FROM found WHERE sign IS NOT NULL GROUP BY sign ORDER BY sign"
        ).fetchall()

    report = {
        "language": language,
        "articles": total,
        "translated": total - native,
        "native": native,
        **{f"sign: {name}": count for name, count in by_sign},
        "words we keep": int(words),
        "share of all words we keep": float(words / all_words),
    }
    report_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
