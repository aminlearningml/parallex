"""Marks where a text comes from: is it native, or translated? (RFC-002)

This step finds texts that say it themselves, for example with «مترجم:» and a name.
What the other texts are called is up to `no_sign`. For Persian, looks.py checks them further.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import duckdb

from parallex.corpus.clean import ONE_FORM

# Letters we look at, at the start and at the end of a text. That is where a page names its
# translator. In the middle, it is often the translator of a book that the page talks about.
ENDS = 300


@dataclass(frozen=True)
class Sign:
    name: str
    pattern: str


def find_signs(texts: Path, signs: list[Sign], folder: Path, no_sign: str = "unchecked") -> dict:
    """Writes one row for each text: its origin, and the sign we found. The texts don't change."""
    language = texts.stem
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / f"{language}.parquet"
    letters = {chr(old): new for old, new in ONE_FORM.items() if new}

    with duckdb.connect() as db:
        db.execute(
            """
            CREATE TEMP TABLE ends AS
            SELECT
                file_row_number AS place,
                text_id,
                translate(
                    CASE
                        WHEN length(text) <= 2 * $ends THEN text
                        ELSE left(text, $ends) || chr(10) || right(text, $ends)
                    END,
                    $old, $new
                ) AS words
            FROM read_parquet($texts, file_row_number = true)
            """,
            {
                "texts": str(texts),
                "ends": ENDS,
                "old": "".join(letters),
                "new": "".join(letters.values()),
            },
        )
        # A text can have several signs. We write down the first one of the list.
        checks = "\n".join(
            f"WHEN regexp_matches(words, $pattern{n}) THEN $name{n}" for n in range(len(signs))
        )
        values = {f"pattern{n}": sign.pattern for n, sign in enumerate(signs)}
        values |= {f"name{n}": sign.name for n, sign in enumerate(signs)}
        values["no_sign"] = no_sign
        db.execute(
            f"""
            CREATE TEMP TABLE origins AS
            WITH found AS (SELECT place, text_id, CASE {checks} END AS sign FROM ends)
            SELECT
                text_id,
                CASE WHEN sign IS NULL THEN $no_sign ELSE 'translated' END AS origin,
                sign
            FROM found
            ORDER BY place
            """,
            values,
        )
        db.table("origins").write_parquet(str(file))
        found = db.execute(
            "SELECT sign, count(*) FROM origins WHERE sign IS NOT NULL GROUP BY sign ORDER BY sign"
        ).fetchall()
        total = db.execute("SELECT count(*) FROM origins").fetchone()[0]

    translated = sum(count for _, count in found)
    report = {
        "language": language,
        "texts": total,
        "translated": translated,
        no_sign: total - translated,
        **{f"sign: {name}": count for name, count in found},
    }
    (folder / f"{language}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
