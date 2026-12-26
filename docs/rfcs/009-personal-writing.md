# RFC-009: Pick Personal Writing

- **Status:** Approved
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
  I -->|yes| N{Looks native?}
  N -->|no| X
  N -->|yes| P[personal writing]
```

1. **From a blog website?** A list of websites in a file, such as `blog.ir`, `persianblog.ir` and `blogspot.com`.
2. **Does the writer say "I" a lot?** A list of words such as من, خودم and رفتم, or *I* and *my*. At least 2 in 100 words in Persian, and 3 in 100 in English. A text needs at least 60 words.
3. **Looks native?** The filter of [RFC-002](002-translated-text.md), with its lists for health and porn. It learns from the main corpus, because personal texts have too few translator names to learn from. This is a step of its own, so we can run it again without reading the web again.

**Words of our ideas are not on the list.** The first list had دلم, دارم and مادرم. But دلم گرفته means "I am sad", and دوست دارم "I love". If we pick texts that have these words, they look common only because of us. Without 14 such words, and with some new forms such as نمیکنم, the list still picks 758 of the 833 texts it picked before. *Changed on 2026-12-26, while building step 1.*

English says "I" more often, because Persian can put it inside the verb. So the two limits are not the same.

### A Change From ADR-005: Most Forums Stay Out
ADR-005 says "blogs and forums". When we read new texts, we saw a problem: in English, 245 of the 655 texts that passed came from forums, and those we read were mostly questions about software. In Persian it was 63 of 1,252. If we keep them, English gets a topic that Persian doesn't have.

So a forum only comes in when it is about people's lives, by name on the list. Today those are `ninisite.com` and `cloob.com`. We found no English partner for them yet.

### How Much We Must Read
| | Persian | English |
| :--- | ---: | ---: |
| Personal words we keep from one block | about 1,200 | about 2,600 |
| Blocks for 10 million words | about 8,500 | about 4,300 |
| Blocks for 20 million words | about 17,000 | about 7,700 |

- One block has about 1,000 texts. In our test, reading one took about a quarter of a second. So 17,000 blocks are a bit more than an hour of reading, plus the time to clean. The Owner's computer can be slower.
- We keep only the personal texts, so the files stay small.
- **We start with 10 million words**, and then look at how many practice words are clear. If too few are, we read more. We never lower the limit of 0.4.
- *Measured again on 2026-12-26, while building step 2:* 400 blocks of each language, with a filter that learned from 2,223 main texts that name a translator. The first Persian number, 1,700, came from a filter with only 215 texts to learn from.

### The Filter Is Strict on Blogs
In that test, the filter kept 1,214 of 2,839 personal Persian texts, and 31% of their words. Only 5 texts had a sign of a translation. All 4 that name a translator and are long enough got a score above the limit, so none of them came in.

Claude read a small part of 16 texts that it left out. About 13 looked like normal Persian blogs, not translations. The filter also leaves out long texts more often: it kept 61% of the texts under 150 words, and 22% of those over 1,000.

We keep the filter anyway. It is the same rule as for the main texts, and a translated text that slips in is worse for us than a good text that we lose. The price is only more reading. If we need more words later, a softer limit for blogs is a choice to look at, with its own test.

### Where It Lives
| What | Where |
| :--- | :--- |
| The blog websites | `word-lists/personal-sites.csv` |
| The "I" words | `word-lists/personal-words.csv` |
| Blocks and limits | `settings.toml` |
| The steps | `parallex personal` picks the texts, `parallex origin --personal` leaves out what looks translated. Both are in the part `corpus` |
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

| Other tests | Passes when |
| :--- | :--- |
| **Enough text** | At least 100 of the 126 practice words are clear in both languages |
| **Practice run** | It passes its limits of RFC-001 on the personal texts alone |
| **Small tests** | Each list has examples that must come in and that must stay out |

**What we expect:** Claude read parts of 30 new Persian texts that passed the first two questions, with forums still in. About 20 looked personal. The misses were forums, lessons, religious pages, a joke and a porn story. So the exam can fail.

**Non-claims:** "personal" says how a text looks to our rule. It says nothing about who the writer is. And blog writers are not all speakers of a language.

## Step-by-Step Build Plan
Each step is one pull request, with its tests.

1. **The two lists and the picking step,** on a few blocks.
2. **The native filter** for the picked texts.
3. **The exam.** We stop here and look at it together.
4. **More blocks,** then the count of clear words and the practice run.
