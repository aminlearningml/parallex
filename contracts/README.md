# Contracts

The files that the parts of Parallex share. The Engine writes them and the dashboard reads them, except the request, which goes the other way. Neither uses the other's code ([ADR-003](../docs/adr/003-tech-stack.md)).

| File | What it describes |
| :--- | :--- |
| `run.schema.json` | `run.json`: what a run depended on, why it was made, and how it ended |
| `answers.schema.json` | `answers.json`: every answer of a run, as the Engine marked it |
| `request.schema.json` | `requests/<id>.json`: the dashboard asks for a practice run, for a mark on a sample, to turn on or off, or to stop a run |
| `marks.schema.json` | `marks.json`: the samples of a run that look odd to the Owner |
| `progress.schema.json` | `progress.json`: what the waiting Engine is doing, and what happened to the last requests |
| `readers.schema.json` | `readers.json`: how the AI models do that may read sentences for us one day, with every answer |
| `followed.schema.json` | `followed.json`: how a practice run came to its answer for two practice words |
| `word-notes.schema.json` | `word-notes.json`: notes about those two words, written by hand. They tell how practice went, so they stay in `data/` |
| `ideas.schema.json` | `ideas.json`: how far each idea came, written by hand. It holds results, so it stays in `data/` |
| `examples/` | One of each. **All words and results in them are made up** |

The formats are written in [JSON Schema](https://json-schema.org/). Both sides are tested against them, so a change that breaks one side fails in the same pull request.

**To change a format:** adding a field is safe. When you remove or rename one, raise `format` in the schema and in the code that writes it: `evals/answers.py`, `cli.py`, `waiting.py` or `readers.py` in `apps/engine/src/parallex/`.
