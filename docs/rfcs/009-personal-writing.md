# RFC-009: Pick Personal Writing

- **Status:** Implemented
- **Related ADRs:** ADR-001, ADR-002, ADR-003, ADR-005

## Problem & Goal
[ADR-005](../adr/005-everyday-language.md) says that personal writing becomes its own corpus. Those texts are already in FineWeb2 and FineWeb, but only about 1 in 100 words is personal. This design decides how we pick them.

**It is done when:**
1. The Engine has a separate set of personal texts in both languages.
2. A person has read some of them without knowing our answer, and most are really personal.
3. The Engine sees most practice words clearly in them.

## Non-Goals (Out of Scope)
| Not now | Why |
| :--- | :--- |
| Checking words in films and series | It is a different tool. It gets its own design after this one |
| Finding personal texts on every website | We start with known blog websites. It is easy to explain, and there is enough |
| An AI model that reads every text | Millions of texts, and we would have to test the model first |
| Showing a personal text in public | ADR-005 leaves this open until the first Release |

## Proposed Design

### The Main Idea: Two Questions for Each Text
```mermaid
flowchart LR
  T[A text] --> W{From a blog website?}
  W -->|no| X[not used here]
  W -->|yes| I{Does the writer say "I" a lot?}
  I -->|no| X
  I -->|yes| N{No sign of<br/>a translation?}
  N -->|no| X
  N -->|yes| P[personal writing]
```

1. **From a blog website?** A list of websites in a file, such as `blog.ir`, `persianblog.ir` and `blogspot.com`.
2. **Does the writer say "I" a lot?** A list of words such as من, خودم and رفتم, or *I* and *my*. At least 3 in 100 words, in both languages. A text needs at least 60 words. A text that says *novel* or رمان three times or more at its start and end stays out: there, "I" is an invented person. *Changed on 2026-12-26: Persian had 2 in 100, and failed the first test below.*
3. **No sign of a translation?** We leave out a text that names a translator or a foreign source, and texts about health and porn. These are the lists of [RFC-002](002-translated-text.md), and the rule is the same in both languages. *Changed on 2026-12-26, while building step 2.* The next part says why.

**Words of our ideas are not on the list.** The first list had دلم, دارم and مادرم. But دلم گرفته means "I am sad", and دوست دارم "I love". If we pick texts that have these words, they look common only because of us. Without 14 such words, and with some new forms such as نمیکنم, the list still picks 758 of the 833 texts it picked before. *Changed on 2026-12-26, while building step 1.*

Persian can put "I" inside the verb, and our list only has the most common of these verbs. So the same limit is a bit harder for Persian.

### Why Not the Learned Score of RFC-002?
For the main Persian texts, a small program also gives each text a score, and we keep only the lowest scores. The first plan was to do the same here. We tried it on 2,839 personal Persian texts:

- It kept 43% of the texts. In English, where we don't use a score, almost 100% stay.
- It kept one kind of blog. Spoken words such as میخوام and خونه were common in the kept texts. Written, thoughtful words such as میدهد, انسان and حقیقت were common in the left-out ones. This was also so for texts of the same length.
- Only 5 of the 2,839 texts have a sign of a translation.

So the score would take one kind of blog away, only in Persian. That could look like a difference between the languages. The Owner chose the same simple rule for both.

**The price:** some translated texts come in. Claude read parts of 40 texts that the score left out, and about 5 may be translated. That is a guess, not a measurement. The proof sentences of RFC-005 are the second guard: people read them, and count the translated ones.

### A Change From ADR-005: Most Forums Stay Out
ADR-005 says "blogs and forums". When we read new texts, we saw a problem: in English, 245 of the 655 texts that passed came from forums, and those we read were mostly questions about software. In Persian it was 63 of 1,252. If we keep them, English gets a topic that Persian doesn't have.

So a forum only comes in when it is about people's lives, by name on the list. Today those are `ninisite.com` and `cloob.com`. We found no English partner for them yet.

### How Much We Must Read
| | Persian | English |
| :--- | ---: | ---: |
| Personal words we keep from one block | about 2,200 | about 2,400 |
| Blocks for 40 million words | about 20,000 | about 20,000 |

- One block has about 1,000 texts. Reading 20,000 blocks took 40 minutes for Persian and an hour for English, at the same time. The Owner's computer can be slower.
- We keep only the personal texts, so the files stay small: less than 1 GB together.
- We never lower the limit of 0.4 to get more clear words. We read more.

**We started with 10 million words, and that was too little.** We need 100 clear words of 126 in both languages. *Read on 2026-12-26:*

| Blocks per language | Persian words | Clear | English words | Clear |
| ---: | ---: | ---: | ---: | ---: |
| 4,000 | 10.0 million | 52 | 9.9 million | 61 |
| 12,000 | 28.7 million | 94 | 29.2 million | 104 |
| **20,000** | **43.1 million** | **111** | **47.4 million** | **110** |

### Where It Lives
| What | Where |
| :--- | :--- |
| The blog websites | `word-lists/personal-sites.csv` |
| The "I" words | `word-lists/personal-words.csv` |
| Blocks and limits | `settings.toml` |
| The steps | `parallex personal` picks the texts, `parallex origin --personal` leaves out the ones with a sign |
| The texts and counts | `data/personal/`, never in Git, apart from the main corpus |

It needs no new package.

### The Options
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. Blog websites only** | Very simple | Most of these texts are news, shops and articles | Easy |
| **B. Blog websites and "I" words (proposed)** | Simple, free, and everyone can see why a text came in | Lets in some stories, and misses quiet personal texts | Easy: change a list and run again |
| **C. A small program that learns from labeled texts** | Could find more | Someone must label hundreds of texts first | Easy |

**Recommendation: B.** If it fails its exam, C is next.

### What Can Go Wrong
| Problem | What we do |
| :--- | :--- |
| The two sides have other topics: English blogs are often about hobbies, and Persian ones more about feelings, family and faith | We can't remove this. A result says "in personal blogs", and we look at the websites behind it |
| Invented stories say "I" too | The exam counts them as not personal |
| Words with "I" are more common only because we picked them | No word that we study is on the "I" list, and a test guards that |
| Some Persian texts are translated, but don't say so | The proof sentences show it (RFC-005). With 3 bad sentences of those we read, we claim nothing |
| Some Persian blogs have sexual stories that our word list misses | About 1% of the words. Each website counts once, so they weigh little. A longer list for these texts is a later choice |
| Persian blogs are older | We can't fix it now. We write it with every result |
| One busy blog decides a result | Each website already counts once |

## Verification & Eval Plan
**The exam.** The Owner reads the start, the middle and the end of 30 texts, mixed, with our answer hidden. The question is: **is the writer telling about their own life, feelings or opinions?** Yes, no, or can't tell.

| | Texts | Passes when |
| :--- | :--- | :--- |
| **Persian** | 20: 15 that we picked, 5 blog texts that we didn't | At least 12 of the 15 are "yes" |
| **English** | 10: 8 that we picked, 2 that we didn't | At least 6 of the 8 are "yes" |

- "Can't tell" doesn't count as yes.
- The texts we left out must have a smaller share of "yes". Otherwise the rule does nothing.
- This is about the kind of text. It never asks what a word means to the Owner.
- We have read about 80 texts to make this rule. None of them can be in the exam.
- If it fails, we change the rule and use new texts.

**First test, 2026-12-26: Persian failed, English passed.**

| | The Owner said yes | Needed | Left-out texts with yes |
| :--- | ---: | ---: | ---: |
| **Persian** | 10 of 15 | 12 | 1 of 5 |
| **English** | 6 of 8 | 6 | 0 of 2 |

The five Persian misses were a religious quote, a novel, a maths page, wishes for a marriage ("can't tell"), and a story about God. In most of them, "I" is somebody else than the writer. The Owner chose a stricter rule and a new Persian test of 20 texts, with the same limit of 12 of 15. With the new rule, the novel, the maths page and the story would be out, but one real diary too. That is no proof, because we made the rule after we saw these texts.

English keeps its result. Its limit is the same as before, and the new rule about novels changes almost nothing there: about 2 of 2,000 texts.

**Second Persian test, 2026-12-26: passed, exactly on the line.** The Owner said yes to 12 of the 15 new texts that we picked, and to 1 of the 5 that we left out. So both languages passed. But about 1 in 5 picked Persian texts may not be personal, and we say so with every result.

| Other tests | Passes when |
| :--- | :--- |
| **Enough text** | At least 100 of the 126 practice words are clear in both languages |
| **Practice run** | It passes its limits of RFC-001 on the personal texts alone |
| **Small tests** | Each list has examples that must come in and that must stay out |

**Enough text: passed** with 20,000 blocks.

**Practice run: passes the limits of RFC-001.** But one limit of [RFC-004](004-how-big-a-gap.md) fails: the Engine doesn't notice enough of the jobs that we take away from a word. Between 12,000 and 20,000 blocks this did not get better. So on these texts:

- The Engine opens no exam and no hard idea, because it needs a practice run that passes everything.
- "We see no big gap" is weak evidence that two words are the same.

**What we expected before the exam:** Claude read parts of 30 new Persian texts that passed the first two questions, with forums still in. About 20 looked personal. The misses were forums, lessons, religious pages, a joke and a porn story. So the exam can fail.

**Non-claims:** "personal" says how a text looks to our rule. It says nothing about who the writer is. And blog writers are not all speakers of a language.

## Step-by-Step Build Plan
Each step is one pull request, with its tests.

1. **The two lists and the picking step,** on a few blocks.
2. **Leaving out** picked texts with a sign of a translation, or about health or porn.
3. **The exam.** We stop here and look at it together.
4. **More blocks,** then the count of clear words and the practice run.
