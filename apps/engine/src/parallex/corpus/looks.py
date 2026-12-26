"""Does a text look like the translated ones? (RFC-002)

A small program learns which words and word pairs are common in texts that name their translator.
Then it gives every other text a score. A score near 0 means: not like the translated ones.

It is too weak to say "this is translated". We only use it the other way around: a text with a
low score is probably safe, so we keep it as "native".
"""

import json
import os
import zlib
from collections import deque
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import SGDClassifier

SLIPS = 0.03  # Of the texts we know are translated, at most this share may pass as native.
SHORTEST = 60  # Words. In a shorter text there is too little to see.
FIRST = 1_500  # Words we look at. That is enough to see the style.
OTHERS = 15_000  # Texts without a sign that we learn from.
GROUPS = 5
PART = 2_000  # Texts we read at a time.

# Words of the signs themselves. We hide them, or the program would only learn to find the signs.
HIDDEN = set("مترجم مترجمین مترجمان ترجمه منبع منابع برگردان نویسنده نویسندگان توسط".split())
WORDS = HashingVectorizer(n_features=2**20, ngram_range=(1, 2), token_pattern=r"\S+")
MODELS: list = []  # Each worker keeps the programs here.


@dataclass(frozen=True)
class Marked:
    """Texts with their signs: what we learn from, or what we judge."""

    file: Path
    signs: np.ndarray
    words: np.ndarray
    group: np.ndarray
    from_abroad: np.ndarray

    @property
    def long_enough(self) -> np.ndarray:
        return self.words >= SHORTEST


def mark_native(
    texts: Path,
    origins: Path,
    teachers: list[str],
    foreign: list[str],
    seed: int,
    learn_from: tuple[Path, Path] | None = None,
) -> dict:
    """Adds a score to each text in the origins file, and marks the safe ones as native.

    `teachers` are the names of the signs we learn from. News that quotes Reuters has a sign too,
    but it is written in the style of Persian news, so it would teach the wrong thing.

    `foreign` are the websites of foreign publishers that write in many languages. Their Persian
    can be a very good translation, and then nobody can hear it. So their texts are never native.

    `learn_from` are other texts and their origins. Personal texts rarely name a translator, so
    there is too little to learn from. We learn from the main texts instead (RFC-009).
    """
    judged = read_marked(texts, origins, foreign)
    lessons = read_marked(*learn_from, foreign) if learn_from else judged
    translated = np.isin(lessons.signs, teachers) & lessons.long_enough
    others = np.flatnonzero((lessons.signs == "") & lessons.long_enough & ~lessons.from_abroad)
    if translated.sum() < 2 * GROUPS or len(others) < 2 * GROUPS:
        raise ValueError("There are too few texts to learn from. Get more blocks.")

    chance = np.random.default_rng(seed)
    others = chance.choice(others, min(OTHERS, len(others)), replace=False)
    rows = np.sort(np.concatenate([np.flatnonzero(translated), others]))

    # We never judge a text with a program that has seen its website. Otherwise it could just
    # remember the website. So we make 5 programs, and each one judges the websites it didn't see.
    # A website has the same group in all our texts, so this also holds with `learn_from`.
    models = learn(read_some(lessons.file, rows), translated[rows], lessons.group[rows], seed)
    scores = judge(texts, judged.group, models)
    if learn_from:
        known = np.flatnonzero(translated)
        known_scores = judge_part(read_some(lessons.file, known), lessons.group[known], models)
    else:
        known_scores = scores[translated]

    limit = float(np.quantile(known_scores, SLIPS))
    signs, words, long_enough = judged.signs, judged.words, judged.long_enough
    native = (signs == "") & long_enough & ~judged.from_abroad & (scores < limit)
    origin = np.where(signs != "", "translated", np.where(native, "native", "unchecked"))
    table = pq.read_table(origins)
    table = table.set_column(
        table.schema.get_field_index("origin"), "origin", pa.array(origin.tolist())
    )
    table = table.drop(["score"]) if "score" in table.column_names else table
    pq.write_table(table.append_column("score", pa.array(scores)), origins)

    report = {
        "learned from": int(translated.sum()),
        "limit of the score": round(limit, 4),
        "native": int(native.sum()),
        "unchecked": int((origin == "unchecked").sum()),
        "from foreign publishers": int(judged.from_abroad.sum()),
        "too short to see": int(((signs == "") & ~long_enough).sum()),
        "words in native texts": int(words[native].sum()),
        "share of all words": float(words[native].sum() / words.sum()),
    }
    if learn_from:
        # The limit comes from the main texts. These texts show if it works here too: only a few
        # of them may look native.
        named = np.isin(signs, teachers) & long_enough
        report["name a translator"] = int(named.sum())
        report["of these, look native"] = int((named & (scores < limit)).sum())
    file = origins.with_suffix(".json")
    file.write_text(
        json.dumps(json.loads(file.read_text(encoding="utf-8")) | report, indent=2),
        encoding="utf-8",
    )
    return report


def read_marked(texts: Path, origins: Path, foreign: list[str]) -> Marked:
    marks = pq.read_table(origins, columns=["text_id", "sign"])
    known = pq.read_table(texts, columns=["text_id", "site"])
    if not known["text_id"].equals(marks["text_id"]):
        raise ValueError(f"{origins} belongs to other texts. Run this again: parallex origin")
    sites = known["site"].to_pylist()
    return Marked(
        file=texts,
        signs=np.array([sign or "" for sign in marks["sign"].to_pylist()]),
        words=count_words(texts),
        group=np.array([zlib.crc32(site.encode()) % GROUPS for site in sites]),
        from_abroad=np.array([belongs_to(site, foreign) for site in sites]),
    )


def belongs_to(site: str, websites: list[str]) -> bool:
    """farsi.euronews.com belongs to euronews.com, but noteuronews.com doesn't."""
    return any(site == website or site.endswith("." + website) for website in websites)


def read_parts(texts: Path) -> Iterator[tuple[int, list[str]]]:
    """All texts together don't fit in the memory of a small computer, so we read them in parts."""
    start = 0
    for part in pq.ParquetFile(texts).iter_batches(PART, columns=["clean_text"]):
        yield start, part.column(0).to_pylist()
        start += len(part)


def count_words(texts: Path) -> np.ndarray:
    return np.array([text.count(" ") + 1 for _, part in read_parts(texts) for text in part])


def read_some(texts: Path, rows: np.ndarray) -> list[str]:
    wanted = set(rows.tolist())
    return [
        text
        for start, part in read_parts(texts)
        for row, text in enumerate(part, start)
        if row in wanted
    ]


def learn(lessons: list[str], translated: np.ndarray, group: np.ndarray, seed: int) -> list:
    features = count_features(lessons)
    return [
        SGDClassifier(
            loss="log_loss", alpha=1e-5, class_weight="balanced", average=True, random_state=seed
        ).fit(features[group != number], translated[group != number])
        for number in range(GROUPS)
    ]


def judge(texts: Path, group: np.ndarray, models: list) -> np.ndarray:
    scores = np.ones(len(group))
    workers = min(4, os.cpu_count() or 1)
    clean_start = get_context("spawn")  # A copy of a busy program can get stuck.
    with ProcessPoolExecutor(workers, clean_start, remember, (models,)) as pool:
        waiting = deque()
        for start, part in read_parts(texts):
            rows = slice(start, start + len(part))
            waiting.append((rows, pool.submit(judge_in_worker, part, group[rows])))
            if len(waiting) > 2 * workers:  # Don't read faster than we judge.
                rows, answer = waiting.popleft()
                scores[rows] = answer.result()
        for rows, answer in waiting:
            scores[rows] = answer.result()
    return scores


def remember(models: list) -> None:
    global MODELS
    MODELS = models


def judge_in_worker(part: list[str], group: np.ndarray) -> np.ndarray:
    return judge_part(part, group, MODELS)


def judge_part(part: list[str], group: np.ndarray, models: list) -> np.ndarray:
    features = count_features(part)
    scores = np.ones(len(part))
    for number, model in enumerate(models):
        unseen = group == number
        if unseen.any():
            scores[unseen] = model.predict_proba(features[unseen])[:, 1]
    return scores


def count_features(clean_texts: list[str]):
    """One row for each text, one column for each word or word pair."""
    return WORDS.transform(
        " ".join(word for word in text.split()[:FIRST] if word not in HIDDEN)
        for text in clean_texts
    )
