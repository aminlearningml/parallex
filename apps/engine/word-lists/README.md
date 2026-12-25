# The Word Lists

The Engine reads these files. GitHub shows each one as a table.

| File | Rows | What it is for |
| :--- | ---: | :--- |
| [anchors.csv](anchors.csv) | 174 | Anchor pairs: the bridge between the two languages |
| [choices.csv](choices.csv) | 246 | The Persian words the Engine may choose from. A fixed list, so every run is equally hard |
| [practice.csv](practice.csv) | 126 | Pairs for building and fixing. We may look at these as often as we like |
| [everyday.csv](everyday.csv) | 59 | The main test. **For the real run only** |
| [easy.csv](easy.csv) | 5 | The easy ideas, for the quick look. **For the real run only** |

- **Source:** written by Claude, an AI, for this project. The Owner, a native Persian speaker, approves them by merging. No other word list was copied.
- **License:** our own work. This repo has no license yet, so the lists have none either.
- **Version:** the Git commit. Every run writes it down.
- **Which words may be a bridge:** see the [word check](../../../docs/research/word-check.md).
- `tests/test_word_lists.py` guards the rules, such as "no word of the 10 ideas is an anchor".
