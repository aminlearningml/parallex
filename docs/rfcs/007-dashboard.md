# RFC-007: The Dashboard, One Graph of Every Run

- **Status:** Approved
- **Related ADRs:** ADR-003, ADR-004

*The Owner approves this design by merging its pull request.*

## Problem & Goal
When the Engine runs, the Owner can't easily see what happened. The dashboard must answer six questions about every run and exam:

1. What ran?
2. What was it for?
3. What was tested?
4. How was it tested?
5. What did we expect?
6. What happened?

**It is done when:**
1. One command starts the dashboard on the Owner's computer.
2. The Owner can answer the six questions for a run, from the page alone.
3. The Owner can start a practice run from the page and follow it.

[ADR-004](../adr/004-dashboard.md) says how we build it: React and Vite, a very small server, and request files.

## Non-Goals (Out of Scope)
| Not now | Why |
| :--- | :--- |
| Opening an exam from the page | An exam opens once. The Owner keeps typing the command (ADR-004) |
| Gaps, proof sentences and hard ideas | They have their own pages and rules ([RFC-005](005-proof-sentences.md)) |
| A public version | First it must work for the Owner |
| Acting on a sample that looks odd | We save the mark. What happens next is decided when we have some |
| Changing the settings of a run | A run uses the settings in the repo, so we can always repeat it |

## Proposed Design

### The Screen
**1. The graph.** One dot for each run, from old to new. A circle is a practice run and a diamond is an exam. A black line shows what we expected, and red means "below what we expected". Practice runs in a row with exactly the same answers share one dot, so every dot shows something new. The reason stands under it, and the pop-up lists every run behind it.

**2. What was different.** One row for each attribute, under the graph. Press a row to see where it changed, and the results before and after.

| Attribute | Example |
| :--- | :--- |
| Word forms | counted, or not |
| Origin of the texts | all texts, or only texts that look native |
| Amount of text | number of words |
| How ideas with several words are compared | the name of the method |

**The page never says that a change *caused* a result.** It shows what else changed at the same time, such as the code or the word lists. If something else did, the page says "we can't tell which one did it".

**3. The pop-up.** Press a dot to see one run. The result comes first, because that is what you want to know:
- The **reason** is the title. Under it stands if the run passed, and what we expected. If several runs share the dot, each one is there with its own reason.
- **What changed** since the run of the same kind before it: the settings, both results, and the words that are now right, now wrong or now have too little text. An exam has other words each time, so there we only compare the results.
- **Every word that the Engine did not find,** with what that means. Then five random words that it did find, because an answer can be right by luck. "Show others" picks five new ones, and "Looks odd" saves a mark.
- **What was tested,** the size of the texts and the versions.

"Older" and "Newer" go to the dot next to it, without going back to the graph.

**4. The words that are wrong now.** Under the graph, a list of every word that is wrong in the newest practice run. Each word has a row of squares, one for each time the answers changed, so you can see if it was always wrong or only since a change. "Looks odd" works here too. *Added after the first version, because the scores alone didn't show where to look.*

**5. New run.** It shows the same questions before the start, and asks for one sentence: what is this run for? While it runs, the page shows the step, the word, and how many are right so far.

### The Path of a Run
```mermaid
sequenceDiagram
  Owner->>Page: New run, with a reason
  Page->>Server: please start
  Server->>data folder: request file
  Engine->>data folder: finds the request, checks it
  loop While it runs
    Engine->>data folder: progress
    Page->>Server: how far is it?
  end
  Engine->>data folder: result and answers
  Page->>Owner: a new dot in the graph
```

### The Files
All of them are in `data/`, which Git ignores.

| File | Who writes it | What is in it |
| :--- | :--- | :--- |
| `requests/<id>.json` | Server | What we ask: a practice run with its reason, a mark on a sample, turn on or off, or stop this run |
| `progress.json` | Engine | Off, waiting or running, the step, how far, and the time of the last sign of life |
| `runs/<run>/run.json` | Engine | As today, plus the **reason** and the **attributes** |
| `runs/<run>/answers.json` | Engine | **New.** Each tested word, the correct word, its place, the first answers, and if it was right |
| `readers.json` | Engine | **New.** How the AI models do that may read sentences for us one day |
| `runs/<run>/followed.json` | Engine | **New.** How the run came to its answer for two practice words, for "How it works" |
| `word-notes.json` | Claude, by hand | **New.** Notes about those two words. Nobody has to write it |
| `ideas.json` | Claude, by hand | **New.** How far each idea came, and the state of the AI reader. For part 2 of "How it works" |
| `runs/<run>/marks.json` | Engine | **New.** The samples that the Owner marked as odd |

**Why `answers.json`:** today the full answers are in a Parquet file, and the marks are made while the Engine runs. If the page worked them out again, there would be two judges, and they could disagree. So the Engine writes down what it decided, and the page only shows it.

The formats are described in `contracts/` with [JSON Schema](https://json-schema.org/), a common standard for this. The examples there hold **made-up results**, because practice results stay private.

### What Changes in the Engine
- **`parallex run --reason "..."`** saves the reason. Typed commands can use it too.
- **`parallex wait`** waits for requests, and does them one by one with the same code as `parallex run`. It has no internet.
- **`parallex history`** makes the new files for old runs, once. A reason added later is marked as "added later". Some early runs saved only the place of the correct word. We can't get more out of those, and the page says so.

### When Something Goes Wrong
| What | What the page does |
| :--- | :--- |
| The Engine is off | You turned it off with the button. It still listens, but it starts nothing until you turn it on again |
| There is no Engine | No sign of life for 10 seconds: "The Engine doesn't answer", with the command that starts it |
| You stop a run | It gets a dot without a result, and the page says that you stopped it |
| A second request during a run | The button is locked. The Engine does one run at a time |
| The run breaks | It gets a dot without a result, with the last step it reached |
| The Engine was off when a request came | It refuses requests older than one minute, so no old run starts by surprise |
| A request for an exam, or for anything unknown | The Engine refuses it and writes down why |
| A file with a wrong format | The page names the file and shows the other runs |

### Safety
- The server listens only on the Owner's own computer (`127.0.0.1`).
- It refuses requests that come from another website.
- It can only write in `requests/`, and it can only read the rest.
- The page shows all words as plain text, because the words come from the web.

### The AI Models
*Added on 2026-12-26, because the Owner wants to see the models of [RFC-006](006-ai-reader.md) and their progress.*

A second view, "AI models", next to the view of the Engine:
- **A test that is going** shows how many sentences are done, and about how long it still takes.
- **Two graphs,** because a model needs both: how often is its yes right (95%), and how many real verbs did it find (80%)?
- **A pop-up** for each test, with the same six questions and random samples.

A trial outside the Engine asks the models. The waiting Engine only reads its answers and marks them, so the page still marks nothing. It never changes a file of the trial.

**This is practice.** The exam of RFC-006 has other sentences and more parts, so the page never says that a model passed. Other practice sentences get their own graph, because one set can be easier than another. Tests that a person judged, such as the puzzles, are not shown.

### How It Works
*Added on 2026-12-26. The Owner tried a drawing of it first, and could follow it.*

A third view, "How it works": a flowchart with the six steps of the Engine. The Owner follows one practice word through them, and each step says what goes in, what comes out, why we do it and what can go wrong. There are two words to follow, dog and old.

- **The numbers come from a run.** At the end of a practice run, the Engine writes `followed.json` with its own calculations. The page shows the newest run that has this file. If writing it fails, the run keeps its result.
- **Only practice words.** The Engine never writes this file for an exam, so it can't show a word of an exam or a hard idea.
- **The code says nothing about the results,** because the code is public. Notes that explain a result are in `word-notes.json`, in `data/`. Each note says when it is true. If another Persian word comes first in a later run, the page doesn't show the note.
- **A note is an explanation, not evidence.** The page says "what we think happened".

*Part 2 added on 2026-12-27, also after a drawing that the Owner agreed to.* Part 1 is the page above. Part 2 asks what the Engine says about an idea, such as fear. It shows how far each idea came in six steps, why it stopped there, and what changed in the Engine.

- **Every result comes from `ideas.json`,** which stays in `data/`. The code only has the fixed explanations of the steps. The Engine decided what is big, clear or passed, and the page never decides it again.
- **A new result needs no new build.** After the exam of the AI reader, somebody adds one row to the file and changes its state.
- **The page says "no big gap", never "the same",** and it says that a big gap is not a finding.

### New Packages
All are free and open source.

| Where | Packages |
| :--- | :--- |
| Page and server | React, Hono (with its part for Node.js), Ajv to check a file against its format |
| Building and testing | TypeScript, Vite, Vitest, Biome for the style |
| Engine | None. Its tests get one: jsonschema |

## Verification & Eval Plan
| Check | Passes when |
| :--- | :--- |
| Both sides know the format | The Engine's files and the page's examples both follow the schemas in `contracts/`. Runs on every pull request |
| Nothing changed by accident | A practice run gives exactly the same answers before and after our change |
| The page tells the truth | For every saved run, the numbers on the page equal those in `run.json` |
| Exams stay closed | A request for an exam is refused, and no exam is opened. This has its own test |
| Only our own page can ask | A request from another website is refused. This has its own test |
| **The Owner's test** | For three runs that the Owner picks, they answer the six questions from the page alone |

## Step-by-Step Build Plan
One pull request for each step:

1. **The formats and the saved answers.** `contracts/`, the reason, the attributes, `answers.json` and `parallex history`.
2. **The graph.** The dashboard container, the server that only reads, and its checks on GitHub. *From here on, the Owner can use it.*
3. **The pop-up,** with the six answers and random samples.
4. **What was different:** the rows under the graph.
5. **The waiting Engine:** `parallex wait`, requests and progress.
6. **New run and "Looks odd"** on the page. Then the Owner's test.
