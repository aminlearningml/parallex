"""Counts which anchor words stand near each word we study.

DuckDB does the counting, so the steps are written in SQL. For each word:
1. find every place where it stands, in every text (`places.py`)
2. look at the 5 words before it and the 5 words after it
3. for each website, note in what share of its uses an anchor word was there

Step 3 is what lets each website count once later: a site with 1,000 uses gives one share,
and a site with 2 uses gives one share too.

We do this for one part of the websites at a time. All places of all words together can need more
memory and disk than a small computer has. No website is ever in two parts, so the answers are
exactly the same.
"""

import json
from pathlib import Path

import duckdb

from parallex.learning.places import find_places, quote

WINDOW = 5  # Words we look at on each side.
PARTS = 8  # Of the websites. More parts need less memory and disk, but more time.

# Only texts that look native (RFC-002). Without a file with origins, we take all texts.
CHOOSE_TEXTS = """
    CREATE TEMP VIEW all_chosen AS
    SELECT
        texts.file_row_number AS text,
        text_id,
        site,
        clean_text,
        corpus_version,
        license,
        origins.origin
    FROM read_parquet({texts}, file_row_number = true) AS texts
    JOIN read_parquet({origins}) AS origins USING (text_id)
    WHERE origins.origin = 'native'
"""
CHOOSE_ALL = """
    CREATE TEMP VIEW all_chosen AS
    SELECT file_row_number AS text, text_id, site, clean_text, corpus_version, license, origin
    FROM read_parquet({texts}, file_row_number = true)
"""

# The step that finds the places reads the view `chosen`.
CHOOSE_PART = """
    CREATE OR REPLACE TEMP VIEW chosen AS
    SELECT * FROM all_chosen WHERE hash(site) % {parts} = {part}
"""

# What we found in the parts that are done.
MAKE_TABLES = """
    CREATE TEMP TABLE uses (word VARCHAR, site VARCHAR, uses BIGINT);
    CREATE TEMP TABLE links (word VARCHAR, site VARCHAR, anchor_id INTEGER, share DOUBLE);
    CREATE TEMP TABLE anchor_uses (anchor_id INTEGER, word VARCHAR, uses BIGINT);
"""

# How often we saw each word on each website.
COUNT_USES = """
    INSERT INTO uses
    SELECT word, site, count(*) AS uses
    FROM places
    WHERE word IN (SELECT word FROM studied)
    GROUP BY word, site
"""

# One use counts an anchor once, also when the anchor stands there twice.
# For a phrase we look before its first word and after its last word.
COUNT_LINKS = """
    INSERT INTO links
    WITH near AS (
        SELECT DISTINCT used.text, used.place, used.site, used.word, anchors.anchor_id
        FROM places AS used
        CROSS JOIN (SELECT unnest(range(-$window, $window + 1)) AS step)
        JOIN places AS other
            ON other.text = used.text
            AND other.place = step + CASE WHEN step < 0 THEN used.place ELSE used.last END
        JOIN anchors ON anchors.word = other.word
        WHERE step != 0 AND used.word IN (SELECT word FROM studied)
    )
    SELECT near.word, near.site, anchor_id, count(*) / any_value(uses.uses) AS share
    FROM near
    JOIN uses ON uses.word = near.word AND uses.site = near.site
    GROUP BY near.word, near.site, anchor_id
"""

# How common each anchor word is. Later we need this to know what is more than chance.
COUNT_ANCHORS = """
    INSERT INTO anchor_uses
    SELECT anchors.anchor_id, anchors.word, count(places.word) AS uses
    FROM anchors
    LEFT JOIN places ON places.word = anchors.word
    GROUP BY anchors.anchor_id, anchors.word
"""
ADD_ANCHORS = """
    CREATE TEMP TABLE all_anchor_uses AS
    SELECT anchor_id, word, sum(uses)::BIGINT AS uses
    FROM anchor_uses
    GROUP BY anchor_id, word
"""


def count_neighbors(
    texts: Path,
    studied: list[str],
    anchors: list[str],
    folder: Path,
    forms: dict[str, str] | None = None,
    origins: Path | None = None,
    phrases: Path | None = None,
) -> dict:
    """Writes three tables: links, uses and anchor_uses. An anchor's id is its place in the list.

    `forms` says which other forms count as a word, such as {"years": "year"}.
    With `origins`, we only count the texts that are marked as native there.
    With `phrases`, the places from `mark_phrases`, a phrase counts as one word.
    """
    words = set(studied) | set(anchors)
    forms = {form: word for form, word in (forms or {}).items() if word in words}
    if both := words & forms.keys():
        raise ValueError(f"On the lists, and also a form of another word: {sorted(both)}")
    forms |= {word: word for word in words}
    folder.mkdir(parents=True, exist_ok=True)
    report_file = folder / "report.json"
    report_file.unlink(missing_ok=True)  # No report means: this count is not finished.
    with duckdb.connect() as db:
        # When the memory is full, DuckDB puts its unfinished work here and cleans it up after.
        db.execute("SET temp_directory = $folder", {"folder": str(folder / "unfinished")})
        db.execute("CREATE TEMP TABLE studied (word VARCHAR)")
        db.executemany("INSERT INTO studied VALUES (?)", [[word] for word in sorted(set(studied))])
        db.execute("CREATE TEMP TABLE anchors (anchor_id INTEGER, word VARCHAR)")
        db.executemany("INSERT INTO anchors VALUES (?, ?)", list(enumerate(anchors)))

        db.execute("CREATE TEMP TABLE forms (form VARCHAR, word VARCHAR)")
        db.executemany("INSERT INTO forms VALUES (?, ?)", sorted(forms.items()))

        choose_texts(db, texts, origins)
        db.execute(MAKE_TABLES)
        counted, hidden = 0, 0
        for part in range(PARTS):
            db.execute(CHOOSE_PART.format(parts=PARTS, part=part))
            find_places(db, phrases)
            db.execute(COUNT_USES)
            db.execute(COUNT_LINKS, {"window": WINDOW})
            db.execute(COUNT_ANCHORS)
            if phrases:
                more_counted, more_hidden = count_phrases(db)
                counted, hidden = counted + more_counted, hidden + more_hidden
        db.execute(ADD_ANCHORS)

        # The order is fixed, so the same texts always give exactly the same file.
        for table, order, file in [
            ("links", "word, site, anchor_id", "links"),
            ("uses", "word, site", "uses"),
            ("all_anchor_uses", "anchor_id", "anchor_uses"),
        ]:
            db.table(table).order(order).write_parquet(str(folder / f"{file}.parquet"))

        total, versions, licenses, origins = db.execute(
            """
            SELECT
                sum(len(string_split(clean_text, ' '))),
                list_sort(list(DISTINCT corpus_version)),
                list_sort(list(DISTINCT license)),
                list_sort(list(DISTINCT origin))
            FROM all_chosen
            """
        ).fetchone()
        seen, uses = db.execute(
            "SELECT count(DISTINCT word), coalesce(sum(uses), 0) FROM uses"
        ).fetchone()

    report = {
        "corpus version": ", ".join(versions),
        "license": ", ".join(licenses),
        "origin": ", ".join(origins),
        "words in the texts": int(total),
        "words we study": len(set(studied)),
        "other forms we count": len(forms) - len(words),
        "words we never saw": len(set(studied)) - seen,
        "uses": int(uses),
        "phrases": counted,
        "phrases we only hide": hidden,
        "words on each side": WINDOW,
    }
    report_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


COUNT_COMMON = """
    WITH words AS (
        SELECT unnest(string_split(clean_text, ' ')) AS word
        FROM all_chosen
        WHERE hash(text_id) % $part = 0
    )
    SELECT word, count(*) * 1e6 / (SELECT count(*) FROM words)
    FROM words
    SEMI JOIN asked USING (word)
    GROUP BY word
"""


def count_common(texts: Path, origins: Path, words: list[str], part: int) -> dict[str, float]:
    """How often each word stands in a million words. One in `part` texts is enough to know that."""
    with duckdb.connect() as db:
        db.execute("CREATE TEMP TABLE asked AS SELECT unnest($words) AS word", {"words": words})
        choose_texts(db, texts, origins)
        return dict(db.execute(COUNT_COMMON, {"part": part}).fetchall())


def count_phrases(db: duckdb.DuckDBPyConnection) -> tuple[int, int]:
    return db.execute(
        "SELECT count(*) FILTER (counts), count(*) FILTER (NOT counts) FROM phrases"
    ).fetchone()


def choose_texts(db: duckdb.DuckDBPyConnection, texts: Path, origins: Path | None) -> None:
    # A view can't take $parameters, so we write the names of the files into it.
    names = {"texts": quote(texts), "origins": quote(origins) if origins else ""}
    if origins is None:
        db.execute(CHOOSE_ALL.format(**names))
        return
    missing = db.execute(
        "SELECT count(*) FROM read_parquet({texts}) AS texts "
        "ANTI JOIN read_parquet({origins}) AS origins USING (text_id)".format(**names)
    ).fetchone()[0]
    if missing:
        raise ValueError(f"{origins} misses {missing} texts. Run this again: parallex origin")
    db.execute(CHOOSE_TEXTS.format(**names))
