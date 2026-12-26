# RFC-001: The First Run, From Web Texts to Known Answers

- **Status:** Implemented
- **Related ADRs:** ADR-001, ADR-002, ADR-003

## Problem & Goal
Before we ask the Engine about *love*, we must know that it can find *water*.

This is the first code. It reads real web texts, learns which words stand near each other, and answers one question: **for an English word, which Persian word is used most like it?** Then it marks its own answers with the [known-answer eval](../research/validation-and-claims.md).

**It is done when:**
1. One command goes from web texts to a marked answer sheet.
2. The same settings give exactly the same answers again.
3. The practice run passes its limits, [below](#verification--eval-plan).

**Why this comes first:** everything else, such as proof sentences, the map and the dashboard, is useless if this part is wrong. ADR-002 says we stop and rethink the method if this eval fails. So we want to find out early, with little code.

## Non-Goals (Out of Scope)
| Not now | Why |
| :--- | :--- |
| Results for the hard ideas | We have not decided how big a gap counts as a difference. The Engine must not show us results before that |
| Proof sentences | They explain a difference, and this run reports none. We do keep each text's address, so we can find them later |
| Phrases, such as دوست داشتن | They have their own eval (F). The easy ideas are single words |
| Wikipedia and literature | One corpus is enough for this question |
| The filter for translated text | It needs its own RFC. See [the rule about it](#translated-text) |
| Dashboard, MCP server, any AI model | Later phases |

## Proposed Design

### The Path of the Data
```mermaid
flowchart LR
  Web[FineWeb2 and FineWeb] --> C[1. corpus: get and clean texts]
  C -->|texts| L[2. learning: count nearby words]
  L -->|links| M[3. comparison: score word pairs]
  M -->|scores| E[4. evals: mark the answers]
  E --> R[Answer sheet and run record]
```

Each step saves a file, and the next step only reads that file. So we can open any file to see what happened, and repeat one step without the others.

### What Each Part Does

**1. `corpus`** (Corpus & Ingestion)
- Takes random blocks of 1,000 texts from FineWeb2 (`fa`) and FineWeb (`en`), without downloading the whole collection.
- The dataset version and the random seed are fixed, so everyone gets the same texts.
- Drops copies and Wikipedia pages (ADR-001).
- Keeps two versions: the text as we got it, and a clean one for counting. For Persian, the clean one has one form of ی and ک and no half-space (ADR-002).
- Refuses a text without an address or a license.

**2. `learning`** (Distributional Learning)
- For each word we study, looks 5 words to each side and notes which anchor words are there.
- Each website counts once (ADR-002).

**3. `comparison`** (Alignment & Comparison)
- Gives each word a **profile**: how strongly it is linked to each anchor pair, compared with chance.
- Compares the English profile with each Persian one. 1 means used alike, and about 0 means not related.
- Measures the self-match of each word. Under 0.4 the answer is "not enough text".
- Hides the pair being tested, so it can't help itself.

**4. `evals`** is not a bounded context. It stands outside, like an examiner, and uses the other parts only through their front door.

### A Tiny Example
These numbers are **made up**, to show the idea. How strongly is each word linked to three anchor pairs?

| | river / رودخانه | rain / باران | father / پدر |
| :--- | ---: | ---: | ---: |
| **water** | 2.1 | 1.4 | 0.0 |
| **آب** | 1.9 | 1.6 | 0.1 |
| **مادر** | 0.0 | 0.1 | 2.5 |

The row of *water* goes up and down like the row of آب, so they get a high score. مادر has another shape, so it gets a low one. The Engine does the same with 174 columns. The name to look up is **cosine similarity**.

### The Word Lists
All lists are files in the repo, each with its source, and they are fixed before the real run.

| List | Size | What it is for |
| :--- | ---: | :--- |
| Anchor pairs | 174 | The columns in the example. The pilot's 239, without the 8 that are words of our 10 ideas, and without 57 that are a weak bridge ([word check](../research/word-check.md)). An idea should not be a bridge to itself |
| Persian words to choose from | 246 | The possible answers. The pilot's 249, without عشق, ترس and غم. A fixed list, so every run is equally hard |
| Practice pairs | 126 | For building and fixing. We may look at these as often as we like |
| [Everyday pairs](../research/everyday-pairs.md) | 59 | For the real run only |
| Easy ideas | 5 | For the real run only. *Mother* is marked on mother / مادر. We also report mom / مامان, but it doesn't count |

Claude wrote the anchor pairs, so **the Owner checks them first**. The lists are in [`word-lists/`](../../apps/engine/word-lists/README.md).

### Cutting Text Into Words
We start in the simplest way: split at everything that is not a letter, and count exact spellings. The limit of 0.4 was measured that way.

ADR-003 chose Hazm and spaCy, which can also see that *mothers* belongs to *mother*. That gives more uses per word, but it changes the counting. So we test it as its own step, on practice pairs. We keep it if more pairs get a right answer and the share of right answers doesn't fall. This is also the spaCy test that ADR-003 asks for.

**What the test said (step 6, 2026-12-25).** We tried both on two different samples of texts:

| Tool | More pairs right? | Share of right answers | Decision |
| :--- | :--- | :--- | :--- |
| spaCy, English | Yes, on both samples | Went up on both | **Keep** what it found |
| Hazm, Persian | No. The same on one sample, fewer on the other | Not better | **Not used** for counting |

- **English:** the Engine reads a small list, [forms.csv](../../apps/engine/word-lists/forms.csv), that spaCy made once. So *years* counts as *year*. The Engine doesn't need spaCy to run, and anyone can read the list.
- **Persian:** Hazm glues some words together. رئیس جمهور became one word, so رئیس lost about a third of its uses. تخم مرغ became one word too, and تخم lost more than half. On the English side, *president* and *egg* are single words, so the pairs moved apart. Persian words are still counted by exact spelling.
- Hazm is still our choice for phrases such as دوست داشتن, where gluing words together is what we want.

### Translated Text
ADR-001 says that translated text is tagged and kept apart **before** we learn from the text. We don't have that filter yet. Translated text also makes this eval **easier**, because it is partly English in Persian words. A pass would look better than it is.

So every text has a field `origin`: `native`, `translated` or `unchecked`. In this RFC everything is `unchecked`. So practice runs are **an exception to ADR-001**, and approving this RFC approves that exception. Two rules keep it safe:
- Runs on `unchecked` text use practice pairs only, say "practice run" on the answer sheet, and are never published as a result.
- The program refuses a real run until the text has been checked. The filter has its own design, [RFC-002](002-translated-text.md).

### Files and Folders
```text
apps/engine/
  Dockerfile  compose.yaml  pyproject.toml  uv.lock
  check.sh                 every check in one command
  settings.toml            dataset versions, seed, number of blocks, limits
  word-lists/              anchors, choices, practice, everyday, easy ideas
  src/parallex/
    corpus/  learning/  comparison/  evals/
    cli.py                 the command
  tests/
data/                      texts and results. Never in Git
```

A module's front door is its `__init__.py`. Other modules may only import from there, and a test fails if they don't.

| File | One row is | Main columns |
| :--- | :--- | :--- |
| `texts/fa.parquet` and `texts/en.parquet` | one text | `text_id`, `language`, `url`, `site`, `crawl_file`, `license`, `corpus_version`, `origin`, `text`, `clean_text` |
| `links/fa/links.parquet` (and `links/en/`) | one word on one website, with one anchor pair | `word`, `site`, `anchor_id` (its row in `anchors.csv`, from 0), `share` (how often they stand together there) |
| `links/fa/uses.parquet` | one word on one website | `word`, `site`, `uses` (also when no anchor was near) |
| `links/fa/anchor_uses.parquet` | one anchor word | `anchor_id`, `word`, `uses` (how common it is, to know what is more than chance) |
| `links/simple/fa/` (since [RFC-004](004-how-big-a-gap.md#both-filters-must-show-it)) | the same three files, with the simple filter | the same |
| `runs/<date>-practice/scores.parquet` | one English word with one Persian word | `en_word`, `fa_word`, `score`, `rank`, `self_match_en`, `self_match_fa` |
| `runs/<date>-practice/answer-sheet.md` | one practice pair | English, Persian, place, score, self-match, mark. Mistakes come first |
| `runs/<date>-practice/run.json` | one run | Practice or real, corpus versions, a fingerprint of the code and of the word lists, seed, limits, eval scores, time and cost |

These files stay inside the Engine. They are not a Snapshot, so `contracts/` comes later.

### New Packages
| Package | For |
| :--- | :--- |
| duckdb, pyarrow | Reading and writing Parquet, counting |
| huggingface-hub | Reading blocks from the dataset |
| numpy | The math of profiles |
| pytest, ruff | Tests and code style |
| import-linter | The test that guards the module boundaries |
| hazm, spacy | Not in the Engine (step 6). spaCy only runs in the small tool that makes `forms.csv` |

### What Can Go Wrong
| Problem | What the Engine does |
| :--- | :--- |
| A download fails halfway | Tries again, then stops with an error. It never goes on with fewer texts in silence |
| A word is too rare | Says "not enough text" |
| Fewer than 50 everyday pairs pass 0.4 | Says "not finished", not "failed". We add more blocks |
| One website repeats a word a lot | It counts once |
| A bug makes every answer look right | The mixed-up test, below, catches it |
| We fix the Engine until the real run passes | Every real run stays in the repo with its result, also the failed ones. The exam opens only after a passed practice run on the same texts. A second look needs a reason, and the answer sheet shows it |

### Size, Time and Cost
We tested the download on 2026-12-25: one block of 1,000 texts has about 600,000 words and takes about half a second. So 200 blocks are about 120 million words per language, ten times the pilot, in a few minutes. Counting time is not measured yet. It costs nothing, because it runs on the Owner's computer.

**A known difference between the two sides:** as in the pilot, the English texts come from one crawl (early 2024), and the Persian ones from 2013 to 2024. For *water* this should not matter. For the hard ideas it might, so we look at it again before those.

## Verification & Eval Plan

| Test | Passes when | Runs |
| :--- | :--- | :--- |
| **Small tests** with short Persian and English sentences written for the test | Each rule does what this page says. For example, كتاب and کتاب count as one word | On every pull request |
| **Boundaries** | No module reaches inside another | On every pull request |
| **Same again** | Two runs with the same settings give the same scores | On every pull request, with a tiny text |
| **Mixed-up pairs:** we give each word the answer of another word, in every possible way | At most 10% are "right". Luck alone gives about 2% (5 of 246) | Practice run |
| **Practice pairs** | Of the pairs above 0.4, at least 80% are right. The pilot had 92% | Practice run |
| **Does 0.4 still fit?** | Pairs above 0.4 are right more often than pairs below it | Practice run |
| **Known-answer eval** | 40 of 50 everyday pairs, and 3 of 5 easy ideas | Real run, after the filter |

GitHub never downloads the corpus. Practice and real runs happen on the Owner's computer.

**Non-claims:** a pass means "the Engine finds known answers in this corpus". It says nothing about how people think.

## Step-by-Step Build Plan
Each step is one pull request, with its tests.

1. **An empty Engine that runs.** The container, one passing test, the boundary test, and the new checks on GitHub. No language work yet.
2. **The word lists,** checked by the Owner.
3. **`corpus`:** get and clean the texts.
4. **`learning`:** count nearby words.
5. **`comparison` and `evals`:** the first practice run. **We stop here and look at it together.**
6. **Hazm and spaCy:** do they make the practice run better?

Then comes the RFC for the translated-text filter, and after it the real run.

## Alternatives We Did Not Choose
| Option | Pros | Cons |
| :--- | :--- | :--- |
| **A. Known answers first** (this RFC) | We learn early if the method works | No proof sentences or map to look at yet |
| **B. A thin version of everything,** up to proof sentences | Something nice to show sooner | More code before we know that the base is right |
| **C. The translated-text filter first** | The first run is a real one | It needs many texts labeled by hand before any code gives an answer |
