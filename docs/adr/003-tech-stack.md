# ADR-003: The Tech Stack

- **Status:** Proposed
- **Date:** 2026-12-25
- **Decision Owner:** You
- **Related ADRs:** ADR-001, ADR-002

## Context
We need tools to build the Engine: collect text, learn how words are used, compare the two languages, and find proof sentences.

- **Phase 1 is small:** 10 ideas, end to end. Phase 2 has about 100. The tools must fit both.
- **Persian is the hard part.** Its half-spaces and compound verbs, such as دوست داشتن, need good text tools.
- **The work is counting.** We read a lot of text, save a result once, and never change it. Nobody else writes to our data.
- **The Owner knows TypeScript better than Python,** and must be able to explain every change (W4).
- **Anyone can view the results without signing up,** so a visitor must cost almost nothing.

We tested the main tools. Numbers and limits: [stack trial](../research/stack-trial.md).

## Options Considered

### Language of the Engine
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. Python** | Mature Persian and language tools. Fast enough in our test | The Owner reads it less well | Medium |
| **B. TypeScript** | The Owner reads it better. One language for everything | The two Persian libraries we found on npm are at version 0.1.0 | Medium |

### Where the data lives
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. Parquet files + DuckDB** | No server to run. 0.1 seconds for our test count | Not made for many people writing at once | Easy: Parquet is an open format |
| **B. Postgres** | Good for user accounts and for many writers. Can search by meaning with [pgvector](https://github.com/pgvector/pgvector) | A server to run. 1.9 seconds for the same count | Easy |
| **C. A separate vector database** | Made for searching by meaning | We don't search by meaning yet. One more system to run and pay for | Easy |

### Shape of the system
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. One program, separate modules** | Easy to run, test and change. The boundaries are still real | Needs a test that guards the boundaries | Easy: a module can become a service |
| **B. Several services** | Each part can grow alone | Network errors, more deployments and more cost, with no need for it yet | Hard |

## Decision
**Option A in all three tables.**

| Part | Choice |
| :--- | :--- |
| Engine | Python 3.13, because Hazm does not support 3.14 yet |
| Persian text | [Hazm](https://github.com/roshan-research/hazm), plus our own rules for compound verbs |
| English text | [spaCy](https://spacy.io/). **Not tested yet**, so the first RFC tests it |
| Data | Parquet files, read by DuckDB |
| Packages and tests | uv, pytest, Ruff |
| Runs in | One Docker container, the same on the Owner's computer and on GitHub |
| Dashboard and other parts people use | TypeScript, reading the result files. The framework is chosen later |

With these rules:

1. **Modules follow our [bounded contexts](../architecture/bounded-contexts.md).** One module can't reach inside another, and a test fails if it does.
2. **Linguists' labels are the exam for compound verbs.** We measure each rule on Persian sentences that linguists labeled. If a simple rule is not good enough for a phrase, we test a grammar tool for it. The limit is set before we look at the results of the 10 ideas.
3. **Every run leaves a record:** corpus version, code version, settings, eval scores, time and cost. So we can repeat a run and see what got worse.
4. **Tests use real Persian examples,** so the Owner can judge the behavior without reading all the Python. Each pull request stays small and is explained in plain words.
5. **The Engine never goes online.** Only results do. The Owner tests a version and then releases the same version by hand (W7).

**Why:** Python has the Persian tools. Files and one program are the smallest setup that does the job, and each can be replaced alone.

## What We Leave Out, and When It Comes Back
| Not now | We add it when |
| :--- | :--- |
| Postgres | People have accounts or save things |
| Search by meaning (pgvector) | An eval shows it finds better proof sentences than the nearby-word search of ADR-002 |
| Message queue, separate services | One program can't finish a run in an acceptable time |
| Cache | The same answer is calculated again and again |
| MCP server, Jev, product agent | Phase 2, as the [roadmap](../00-roadmap.md) says |
| AI-written Explanations | The differences pass our evals. Then we write each once per Snapshot, not once per visitor, with a spending limit |
| Bigger MLOps tools | The run records are no longer enough |

**About RAG:** RAG means that we first find real sentences, and then AI writes using only those. ADR-002 already does the first half with nearby words. A vector database is one way to do it, not a requirement.

## Scale and Cost
These are estimates from our trial.

| What grows | What happens |
| :--- | :--- |
| **Phase 1** | Runs on the Owner's computer. No paid service |
| **All 39.7 billion Persian words** | About 61 hours for one processor core, so about 4 hours on a rented machine with 16 cores. That is a few dollars per run. Downloading and tagging translated text come on top |
| **Storage** | About $3 a month for 200 GB, at [$0.015 per GB](https://developers.cloudflare.com/r2/pricing) |
| **Visitors** | Almost nothing, because they open ready-made files |
| **Languages** | The code can stay. Each language needs its own text tools, anchor pairs and a native speaker |
| **User accounts** | This stack is not made for them. We add Postgres |

## Consequences & Trade-offs
- **Good:** nothing to keep running, and nothing to pay, while we find out if the method works.
- **Good:** Snapshots are plain files, so they are easy to keep, compare and publish.
- **Costs / risks accepted:**
  - Two languages in one repo, once the dashboard starts.
  - The Owner's review of Python code is weaker. The Persian examples help, but they don't replace a reader who knows Python.
  - Compound verbs will not be perfect. In the trial, the rule for دل گرفتن was wrong as often as it was right.
  - One program on one machine has a limit. We are far from it.
- **What would make us revisit this:** a Persian tool that is clearly better in another language, a run that takes longer than a day, or features that need user accounts.

## Not Decided Here
- The dashboard's framework, and where the results are hosted.
- The grammar tool, if we need one.
- The AI model and its budget.
- Tools for old literature. There, the meaning must come from scholars' published work, with the source named. We decide this when we add that corpus.
