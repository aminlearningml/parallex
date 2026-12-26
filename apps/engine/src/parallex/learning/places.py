"""Finds every place of the words we need, for the counting and for the proof sentences.

Both must see the same words. So they use this one file.
"""

from pathlib import Path

import duckdb

# All other words are skipped here. A form counts as its word: «years» is «year».
# `last` is the place of the last word. Only a phrase has more than one (RFC-008).
FIND_PLACES = """
    CREATE OR REPLACE TEMP TABLE places AS
    SELECT text, site, forms.word, place, place AS last
    FROM (
        SELECT
            text,
            site,
            unnest(string_split(clean_text, ' ')) AS form,
            generate_subscripts(string_split(clean_text, ' '), 1) AS place
        FROM chosen
    )
    JOIN forms USING (form)
"""

FIND_PHRASES = """
    CREATE OR REPLACE TEMP TABLE phrases AS
    SELECT text, site, phrase, counts, place, place + length - 1 AS last
    FROM read_parquet($phrases)
    JOIN chosen USING (text_id)
"""
# In «تو را دوست دارم» there is no friend.
HIDE_PARTS = """
    DELETE FROM places
    USING (SELECT text, unnest(range(place, last + 1)) AS part FROM phrases) AS hidden
    WHERE places.text = hidden.text AND places.place = hidden.part
"""
ADD_PHRASES = """
    INSERT INTO places
    SELECT text, site, forms.word, place, last
    FROM phrases
    JOIN forms ON forms.form = phrases.phrase
    WHERE counts
"""


def find_places(db: duckdb.DuckDBPyConnection, phrases: Path | None) -> None:
    """Makes the table `places`. It needs two tables: `chosen`, with the texts, and `forms`.

    With `phrases`, a phrase is one word, and its parts don't count any more.
    """
    db.execute(FIND_PLACES)
    if phrases:
        db.execute(FIND_PHRASES, {"phrases": str(phrases)})
        db.execute(HIDE_PARTS)
        db.execute(ADD_PHRASES)


def quote(file: Path) -> str:
    return "'" + str(file).replace("'", "''") + "'"
