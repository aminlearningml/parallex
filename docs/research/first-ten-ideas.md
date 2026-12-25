# The First 10 Ideas

> Chosen by the Owner on 2026-12-24 and 25 for Phase 1. The method is [ADR-002](../adr/002-comparison-method.md). This page has guesses, not results.

## Why These Ten
- **Easy ideas** test the method. If "mother" or "three" doesn't match well between the languages, the method is probably wrong.
- **Hard ideas** are where we might find real differences.

## How We Chose the Persian Words
1. For the hard ideas, the Owner, a native Persian speaker, said which words they use and how those words differ. One exception: دوست داشتن comes from the Owner's example sentence, and Claude added it.
2. Claude showed no counts and no guess of its own before the Owner answered.
3. For the easy ideas, Claude suggested the words and the Owner agreed.

This is a starting list. We can add words when we read real sentences.

## Easy Ideas

| Idea | English (`en`) | Persian (`fa`) |
| :--- | :--- | :--- |
| Three | three | سه |
| Mother | mother, mom | مادر، مامان |
| Water | water | آب |
| Bread | bread | نان |
| Night | night | شب |

## Hard Ideas
The guess is how one native speaker feels the words. We write it down first, so real sentences can agree or disagree with it.

| Idea | English (`en`) | Persian (`fa`) | The Owner's guess |
| :--- | :--- | :--- | :--- |
| Love | love | عشق | For one special person you make a family with. Not for a mother |
| | | دوست داشتن | Wider and closer to "like": a mother, or pizza |
| Fear | fear | ترس | No guess: there is only one word. *Later we added more words: [Words for Fear](fear-words.md)* |
| Sadness | sadness, sad | ناراحت | Casual, everyday |
| | | غمگین | More formal and literary |
| | | دلم گرفته | Something you might say when you are sad |
| Patience | patience | صبر، تحمل | Casual |
| | | شکیبایی، بردباری | More formal |
| Luck | luck | شانس | Casual, and used the most |
| | | بخت، اقبال | Rarer |

Claude suggested the English words. Nobody has guessed yet how they are used.

## Traps to Separate
Here the same spelling means something else. We count these apart from the idea.

| Trap | What it means | Found by |
| :--- | :--- | :--- |
| عشق کردن | To enjoy something very much | Owner |
| صبر کردن | More "to wait" than "to be patient" | Owner |
| "I'm afraid you didn't get in" | A polite way to give bad news, not fear | Owner |
| شکیبایی as a name | It is also a surname: in 12 of the first 40 uses in our sample, by Claude's reading | Owner |
| اقبال as "public interest" | In about 15 of 25 random uses it seems to mean this, not luck | Claude, not checked by a native speaker |
| دوست alone | It means "friend". The verb can also split, as in دوستش دارم | Claude |

Two of the Persian traps are a word plus کردن. So we check that form for every Persian word.

## Is There Enough Text?
Exact spellings in 20,000 random web texts per language, about 12 million words each. It is the same kind of sample as in the [method trial](method-trial.md), and **translated text was not removed**. The traps are still inside these numbers. دوست داشتن and دلم گرفته are phrases, so their numbers are rough.

| Idea | English uses | Persian uses |
| :--- | :--- | :--- |
| Three | three 5,373 | سه 8,020 |
| Mother | mother 1,270, mom 617 | مادر 1,742, مامان 132 |
| Water | water 5,827 | آب 10,144 |
| Bread | bread 357 | نان 761 |
| Night | night 2,633 | شب 2,618 |
| Love | love 5,723 | عشق 1,221, دوست داشتن about 1,650 |
| Fear | fear 900 | ترس 936 |
| Sadness | sadness 91, sad 295 | ناراحت 301, غمگین 102, دلم گرفته fewer than 10 |
| Patience | patience 216 | تحمل 810, صبر 625, شکیبایی 56, بردباری 32 |
| Luck | luck 429 | شانس 537, اقبال 154, بخت 90 |

- **Every idea has at least one word per language with 200 uses or more.** That is a reason to start, not a pass limit.
- **Thin words** need a bigger sample: دلم گرفته, بردباری, شکیبایی, بخت, غمگین and "sadness". The full Persian corpus has about 2,900 times more texts, so this looks possible.
- **About half of the uses of صبر are صبر کردن**, so that trap matters.
- **Feeling words are rare in Wikipedia**, our second corpus. For some of them the answer there may be "not tested", as ADR-001 expects.

## Not Decided Here
- The limits: how many uses are enough, and how high the self-match must be. We set them before we look at any results.
- The other ideas, up to about 100.
