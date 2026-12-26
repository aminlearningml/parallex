# RFC-010: Read Wikipedia

- **Status:** Implemented
- **Related ADRs:** ADR-001, ADR-002, ADR-003

> Merging this page means that the Owner approves this design.

## Problem & Goal
A difference from the web texts becomes a finding only when it comes back in Wikipedia. The rule for "came back" is agreed ([validation plan](../research/validation-and-claims.md), B), but the Engine can't read Wikipedia yet. So today nothing can become a finding.

**It is done when:**
1. One command gets the Persian and English articles and counts the words, in the same way as for the web texts.
2. Each big gap that we have read gets one of the three labels: seen in both sources, seen only in web texts, or couldn't test.
3. On practice words, the Engine gives about the same answers as the trial that the rule was chosen with.

## Non-Goals (Out of Scope)
| Not now | Why |
| :--- | :--- |
| Looking for new gaps in Wikipedia | We only look again at gaps from the web texts |
| Proof sentences from Wikipedia | They still come from the web texts ([RFC-005](005-proof-sentences.md)) |
| Changing the rule or its limit of 1.0 | They are agreed |
| Looking at a hard idea | Only after the Owner says yes |

## Proposed Design
```mermaid
flowchart LR
  W[Wikipedia articles] --> T{Persian, and marked<br/>as translated?}
  T -->|yes| X[left out]
  T -->|no| C[Count nearby words.<br/>Each article counts once]
  G[A big gap from the web,<br/>read and explained] --> Q{Same direction,<br/>1.0 or more, not luck?}
  C --> Q
  Q -->|yes| B[Seen in both sources]
  Q -->|no| O[Seen only in web texts]
  Q -->|a word is unclear| N[Couldn't test]
```

### 1. The Texts
| | Persian | English |
| :--- | :--- | :--- |
| **How much** | All of it: about 980,000 articles, 152 million words | A random part, about 230 million words |
| **Source** | [wikimedia/wikipedia](https://huggingface.co/datasets/wikimedia/wikipedia), version 20231101 | The same |
| **License** | CC BY-SA, with credit | The same |

It is the version that the rule was chosen with. It is also close in time to our English web texts, which are from early 2024.

### 2. The Same Counting
Everything stays as it is for the web texts: clean words, Arabic passages left out, phrases as one word ([RFC-008](008-phrases.md)), and 5 words on each side. Only one thing changes: **each article counts once**, not each website.

We count only once, not with two filters. Those two filters are for web pages.

### 3. Translated Articles Stay Out
Our rule is native text only (P3). Wikipedia is easier than the web here, because many translated articles say so. We checked all Persian articles on 2026-12-26:

| Sign | Articles | Words |
| :--- | ---: | ---: |
| Wikipedia's own translation tool was used | 5% | 11% |
| The end of the article names another Wikipedia as its source, such as «ویکی‌پدیای انگلیسی» | 3% | 5% |
| One of the two | 8% | 14% |

**Does it matter?** On practice words, almost no label changed when we left them out. So this choice is about keeping our own rule, not about better numbers.

| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. Keep all articles** | No work. The trial did this | Breaks our rule. Part of the Persian is English in Persian words | Easy |
| **B. Leave out articles with a sign (proposed)** | Keeps our rule. Everyone can see why an article is out | Misses articles that were translated by hand without a sign | Easy |
| **C. Use the filter for web texts** | Could find more | It learned from web pages, and it also drops many good texts | Easy |

An article that is missed can make the languages look more alike, so it can hide a gap. It is less likely to make one.

**Where the first sign comes from:** Wikipedia's edit history, a file of 3.5 GB. Nobody should have to download that. So a small tool reads it once, and we keep only the list of article numbers in Git, with its source and date.

English articles all stay in, as in [RFC-002](002-translated-text.md): the danger is English inside Persian.

### 4. When We See the Label
**Last.** The Engine shows it only after the reason is written, tested, and its kind is chosen. If we knew earlier that a gap came back, we could start to see a reason that isn't there.

After that, the kind can't change any more. Otherwise we could choose the kind that fits.

If a forgotten word joins the idea, Wikipedia is counted again with that word too.

### Files and Parts
| Part | What changes |
| :--- | :--- |
| `corpus` | Reads Wikipedia, and marks the translated articles |
| `learning` | Nothing. It gets the article where it now gets the website |
| `comparison` | The agreed rule, with its three labels |
| `cli.py` | A new command, `parallex wikipedia`. `parallex kind` also shows the label |
| `settings.toml` | The version, the English part and the limit of 1.0 |

The texts and counts go to `data/wikipedia/`, never in Git and apart from the web texts. No new packages, no AI model, no cost.

The filter for translated *web* texts is being repaired in other work. This design doesn't touch that code.

### What Can Go Wrong
| Problem | What we do |
| :--- | :--- |
| **A word is rare in an encyclopedia,** as some feeling words are | The label is "couldn't test". We already use all of Persian Wikipedia, so more text can't help |
| **Most Persian articles are very short:** 7 in 10 have fewer than 100 words | We keep them. On practice words, leaving them out changed almost nothing |
| **Both sources are written texts** | "Seen in both sources" says nothing about how people talk |
| **People read "came back" as "special"** | Everyday words have gaps that come back too. We say so next to the label |

## Verification & Eval Plan
| Test | Passes when | Runs |
| :--- | :--- | :--- |
| **Small tests** | An article counts once. An article with a sign stays out. Each label has an example, also a gap of exactly 1.0, a gap in the other direction, and a word that is unclear | Every pull request |
| **The same answers as the trial** | On practice words, about as many gaps come back as in the trial, and about as few by chance. The Owner looks at the numbers. They stay in `data/` | Once, after step 3 |

There is no new pass or fail limit. If the numbers are far from the trial, we look for a mistake in the code, and we don't change the rule.

**Non-claims:** a gap that comes back is real in two kinds of texts. That doesn't say why it is there, or how people think.

## Step-by-Step Build Plan
Each step is one pull request, with its tests.

1. **Get the articles,** and leave out the translated ones. *Built on 2026-12-26.*
2. **Count the words,** phrases too. *Built on 2026-12-26.*
3. **The rule and the labels,** then the practice words. **We stop here and look at it together.** *Built on 2026-12-26.* On practice words it gives about the same answers as the trial.

After that, the Owner decides if we look at a hard idea.
