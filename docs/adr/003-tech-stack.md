# ADR-003: The Tech Stack

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision Owner:** You
- **Related ADRs:** ADR-001, ADR-002

## Context
We need tools to build the Engine: collect text, learn how words are used, compare the two languages, and find proof sentences.

- **Phase 1 is small:** 10 ideas, end to end. Phase 2 has about 100. The tools must fit both.
- **Persian is the hard part.** Its half-spaces and compound verbs, such as دوست داشتن, need good text tools.
- **The work is counting.** We read a lot of text, save a result once, and never change it. Nobody else writes to our data.
- **The Owner must be able to explain every change** (W4), so we prefer common tools with a clear reason behind each.
- **Anyone can view the results without signing up,** so a visitor must cost almost nothing.

We tested the main tools. Numbers and limits: [stack trial](../research/stack-trial.md).

## Options Considered

### Language of the Engine
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. Python** | Mature Persian and language tools. Fast enough in our test | The parts people see are easier in TypeScript, so the repo gets two languages | Medium |
| **B. TypeScript** | One language for everything | The two Persian libraries we found on npm are at version 0.1.0 | Medium |

### Where the data lives
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. Parquet files + DuckDB for everything** | No server to run. 0.1 seconds for our test count | Not made for many people writing at once. Less common for serving an app | Easy: Parquet is an open format |
| **B. Postgres for everything** | Very widely used. Good for apps, user accounts and many writers. Can search by meaning with [pgvector](https://github.com/pgvector/pgvector) | A server to run from day one. 1.9 seconds for the same count | Easy |
| **C. DuckDB for the Engine now, Postgres for serving in Phase 2** | Each does the job it is made for. [DuckDB's SQL closely follows Postgres](https://duckdb.org/docs/2.0/sql/dialect/postgresql_compatibility) | Two databases to understand, from Phase 2 | Easy |
| **D. A separate vector database** | Made for searching by meaning | One more system to run and pay for, and Postgres can do it too | Easy |

### Shape of the system
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. One program, separate modules** | Easy to run, test and change. The boundaries are still real | Needs a test that guards the boundaries | Easy: a module can become a service |
| **B. Several services** | Each part can grow alone | Network errors, more deployments and more cost, with no need for it yet | Hard |

### Where the code lives
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. One repo for everything (monorepo)** | One pull request can change the Engine and the dashboard together. One set of rules and checks. Everything is easy to find | The checks must handle Python and TypeScript, and get slower as the repo grows | Medium: a folder can move to its own repo |
| **B. One repo for each part** | Each part has its own rules and its own speed. Good when different teams own the parts | A change to the result files needs several pull requests, in the right order. The rules and checks are copied and drift apart | Medium |

## Decision
**Python, DuckDB now with Postgres in Phase 2 (option C), one program with separate modules, and one repo for everything.**

| Part | Choice |
| :--- | :--- |
| Engine | Python 3.13, because Hazm does not support 3.14 yet |
| Persian text | [Hazm](https://github.com/roshan-research/hazm), plus our own rules for compound verbs |
| English text | [spaCy](https://spacy.io/). **Not tested yet**, so the first RFC tests it |
| Data in the Engine | Parquet files, read by DuckDB |
| Data for serving, from Phase 2 | Postgres with pgvector: published results, proof sentences and their sources |
| Packages and tests | uv, pytest, Ruff |
| Runs in | One Docker container, the same on the Owner's computer and on GitHub |
| Dashboard and other parts people use | TypeScript, reading the result files. The framework is chosen later |
| Code | One repo, this one |

**Tested since (2026-12-25):** spaCy helps with English word forms, and Hazm didn't help with counting Persian words. See [RFC-001](../rfcs/001-first-run.md#cutting-text-into-words).

With these rules:

1. **Modules follow our [bounded contexts](../architecture/bounded-contexts.md).** One module can't reach inside another, and a test fails if it does.
2. **Linguists' labels are the exam for compound verbs.** We measure each rule on Persian sentences that linguists labeled. If a simple rule is not good enough for a phrase, we test a grammar tool for it. The limit is set before we look at the results of the 10 ideas.
3. **Every run leaves a record:** corpus version, code version, settings, eval scores, time and cost. So we can repeat a run and see what got worse.
4. **Tests use real Persian examples,** so anyone who reads Persian can judge the behavior. Each pull request stays small and is explained in plain words.
5. **The Engine never goes online.** Only results do. The Owner tests a version and then releases the same version by hand (W7).

**Why:** Python has the Persian tools. Files and one program are the smallest setup that does the job, and each can be replaced alone.

**Why two databases:** they do opposite jobs. The Engine reads millions of rows to make one count, and DuckDB is made for that. An MCP server answers many small questions, such as "give me five proof sentences for this idea, with their license". Postgres is made for that. The Engine fills Postgres from a finished Snapshot, so Postgres can always be built again.

## How the Repo Is Organized
**Monolith** is about how a program runs. **Monorepo** is about where the code lives. The Engine is one program (a modular monolith). The dashboard and the MCP server are separate programs in the same repo.

```text
apps/engine/       Python. The first code goes here
apps/dashboard/    TypeScript, later
apps/mcp-server/   Phase 2
contracts/         The format of the Snapshot files
docs/              Decisions, designs and rules
```

We make a folder when its first code arrives, not before.

1. **Each part stands alone.** It has its own packages, lock file, tests and container.
2. **Parts share only the Snapshot format,** never each other's code. The format is written down once in `contracts/`, and both sides are tested against it. So a change that breaks the dashboard fails in the same pull request.
3. **Only the part that changed is tested,** and a change in `contracts/` tests every part. We skip single jobs, not whole workflows, because GitHub [keeps a skipped workflow "Pending"](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks) and that blocks the merge. One last job always runs, and it fails if any other job failed. That is the check GitHub requires.
4. **Each part is released on its own,** by hand (W7).
5. **No monorepo tool yet,** such as Nx, Turborepo or Bazel. We add one when the checks are too slow without it.

## What We Leave Out, and When It Comes Back
| Not now | We add it when |
| :--- | :--- |
| Postgres | Phase 2, when the MCP server needs to look up results and proof sentences |
| Search by meaning (pgvector) | Phase 2, as an experiment. We keep it only if an eval shows it finds better proof sentences than the nearby-word search of ADR-002 |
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
| **Visitors** | Almost nothing, because the dashboard opens ready-made files |
| **Postgres, from Phase 2** | Has its own running cost. We compare hosts and prices before we add it |
| **Languages** | The code can stay. Each language needs its own text tools, anchor pairs and a native speaker |
| **User accounts** | Not in Stage 1. Postgres can hold them later |

## Consequences & Trade-offs
- **Good:** nothing to keep running, and nothing to pay, while we find out if the method works.
- **Good:** Snapshots are plain files, so they are easy to keep, compare and publish.
- **Costs / risks accepted:**
  - Two languages in one repo, once the dashboard starts. The checks need more care than in a repo with one language.
  - Two databases from Phase 2. The Snapshot files stay the only source of truth, so they can't disagree for long.
  - Compound verbs will not be perfect. In the trial, the rule for دل گرفتن was wrong as often as it was right.
  - One program on one machine has a limit. We are far from it.
- **What would make us revisit this:** a Persian tool that is clearly better in another language, a run that takes longer than a day, or an MCP server that turns out not to need a database.

## Not Decided Here
- The dashboard's framework: decided later, in [ADR-004](004-dashboard.md).
- Where the results and Postgres are hosted.
- The grammar tool, if we need one.
- The AI model and its budget.
- Tools for old literature. There, the meaning must come from scholars' published work, with the source named. We decide this when we add that corpus.
