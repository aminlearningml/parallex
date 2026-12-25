# Everyday Word Pairs for the Main Test

> For the [known-answer eval](validation-and-claims.md). Merging this page means the Owner agrees with the list.

- **How they were chosen:** Claude took pairs that passed the 0.4 self-match limit in the [evals pilot](evals-pilot.md), put them in random order, and took a few from each topic. Whether the tool got a pair right was not used to choose it.
- **Changed on 2026-12-25:** 14 pairs did not pass the [word check](word-check.md), and 14 new ones took their place. The new ones are at the end of the list, and we don't know yet if they pass the self-match limit.
- **How we use them:** the first 50 in this order that pass the self-match limit in the real texts. The others are spares.
- **Not in the list:** words from the first 10 ideas, feelings, and words where Claude saw a strong second meaning, such as شیر (milk, lion) and در (door, in).
- **Removed with the Owner on 2026-12-25:** شکر (sugar, thanks), ده (ten, village), شش (six, lung), گرم (hot, gram) and تاریخ (history, date). Persian text usually leaves out short vowels, so words that sound different can look the same. The tool only sees the spelling.
- **In the test,** a pair can't also be an anchor pair for itself.

## The List
[everyday.csv](../../apps/engine/word-lists/everyday.csv), in order. The Engine reads the same file, so there is only one list.
