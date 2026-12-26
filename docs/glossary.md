# Glossary and Entity Map

> Merging this page means the Owner agrees with every line in it.

One word, one meaning. If another doc disagrees with this page, fix one of them.

**Where each line comes from:** **Docs** = already in this repo. **Agreed** = the Owner agreed to it, and this page is where it is written down.

The page has two separate parts: **how we work** and **what Parallex talks about**.

## 1. Words That Had Two Meanings

Our docs used these words in more than one way. The last column is what we say now.

| Word | The problem | What we say now |
| :--- | :--- | :--- |
| **confidence / uncertainty / stability** | Three names for one score, and they point in opposite directions. | **Confidence score**. Higher always means more sure. |
| **snapshot** | Means our published results, and also a copy of the text. | **Snapshot** = results only. For text, say **corpus version**. |
| **check** | Means a GitHub check, and also a test of whether our results are right. | **Check** = runs on a pull request. **Eval** = tests the results. |
| **approved** | GitHub asks for 0 approvals, so a pull request never shows "approved". | For a pull request, **the Owner's merge is the approval**. |
| **review** | Done by Claude, and also by the Owner. | **Review** = give comments. **Approve** = decide. Only the Owner approves. |
| **evidence** | Means sentences from a corpus, and also test output in a pull request. | **Proof sentence** for the first, **test output** for the second. |
| **seed** | "Seed ideas" are the ideas we compare, like "home". "Seed pairs" are words we trust to match, like *water* and *آب*. | Say **idea** for the first and **anchor pair** for the second. Stop using "seed". |
| **agent** | Means Claude building the project, and also AI inside the product. | **Claude** for the first, **product agent** for the second. |

## 2. How We Work

### Things

| Term | Meaning | Also allowed | Status values | From |
| :--- | :--- | :--- | :--- | :--- |
| **Owner** | The person who decides scope, decisions, merges and releases. | you (in docs) | | Docs |
| **Claude** | The AI that researches, drafts, builds and reviews. It never approves. | | | Docs |
| **Stage** | The highest level of the roadmap: **Engine** (the technology), then **Product** (what people could do with it). | | | Agreed |
| **Phase** | A big part of a stage, with one goal. | | | Docs |
| **Milestone** | One checkbox in the roadmap. | | To do, Done | Agreed |
| **Increment** | One small part of a milestone. It becomes one pull request. | | | Agreed |
| **ADR** | A record of one decision and why we made it. | decision record | Proposed, Accepted, Superseded | Docs |
| **RFC** | The design of one feature, written before the code. | spec | Draft, Approved, Implemented | Docs |
| **Pull request** | A request to put one change into `main`. | PR | Draft, Open, Merged, Closed | Docs |
| **Check** | An automatic test on a pull request. Today: Secret scan, Broken links, Workflow rules, Engine, and All checks, which passes only if the others did. | | Running, Passed, Failed | Docs |
| **Release** | A version the Owner tested and made public. | | | Agreed |
| **Dashboard** | The Engine page to monitor, report and analyze. Anyone can view its results. Its controls are private. | | | Agreed |

### Actions

| Action | Meaning | Who | From |
| :--- | :--- | :--- | :--- |
| **Propose** | Write an ADR, RFC or pull request for the Owner to judge. | Claude or Owner | Docs |
| **Verify** | Run the checks and show the real output. | Claude or Owner | Docs |
| **Review** | Read a change and comment on it. | Claude or Owner | Agreed |
| **Accept** | Say yes to an ADR. | Owner | Docs |
| **Approve** | Say yes to an RFC or a pull request. | Owner | Docs |
| **Merge** | Put an approved pull request into `main`. | Owner only | Agreed |
| **Release** | Make a tested version public, by hand. | Owner | Agreed |

### Map

```mermaid
flowchart TD
  Stage -->|contains| Phase
  Phase -->|contains| Milestone
  Milestone -->|may need| ADR
  Milestone -->|is split into| Increment
  ADR -->|guides| RFC
  RFC -->|describes| Increment
  Increment -->|becomes one| PR[Pull request]
  Check -->|runs on| PR
  Claude -->|reviews| PR
  Owner -->|approves by merging| PR
  PR -->|changes| Main[main]
  Main -->|is tested by the Owner for a| Release
```

### Rules

| # | Rule | Who checks it | From |
| :--- | :--- | :--- | :--- |
| W1 | A change enters `main` only through a pull request from its own branch. | GitHub | Agreed |
| W2 | Every check has passed, including the secret scan. | GitHub | Agreed |
| W3 | A pull request does one thing, as asked, and can be undone in one step. | Owner | Agreed |
| W4 | The Owner has read the whole change and can explain it. | Owner | Agreed |
| W5 | Tests prove the change works, and no test was made weaker. | Owner | Agreed |
| W6 | `CLAUDE.md` and the docs are still true after the change. | Owner | Agreed |
| W7 | A merge never starts a release. The Owner tests first. | Owner | Agreed |
| W8 | Claude may work alone up to an open pull request. Only the Owner merges. | Owner | Agreed |
| W9 | Stack, data source and architecture choices need an Accepted ADR first. | Owner | Docs |
| W10 | Feature code needs an Approved RFC first. | Owner | Docs |
| W11 | A milestone is Done when its last pull request is merged and its box is ticked. | Owner | Agreed |
| W12 | An ADR or RFC has a three-digit ID, and its file name starts with the same number: `ADR-001` is `docs/adr/001-text-sources.md`. | Claude hooks, GitHub | Agreed |
| W13 | A status only moves forward. ADR: Proposed, Accepted, Superseded. RFC: Draft, Approved, Implemented. | Claude hooks, GitHub | Agreed |
| W14 | Every ADR that an ADR or RFC links to exists, and the links never go in a circle. | Claude hooks, GitHub | Agreed |
| W15 | An RFC is Approved only when all its related ADRs are Accepted. | Claude hooks, GitHub | Agreed |
| W16 | The roadmap box of an ADR is ticked only when that ADR is Accepted. | Claude hooks, GitHub | Agreed |
| W17 | Claude asks the Owner before it changes a guardrail file: `.claude/hooks/` or `.claude/settings.json`. | Claude Code settings | Agreed |

## 3. What Parallex Talks About

These words describe what the docs say today. They do not choose a method, a data model or a stack. Words for the parts of the system come later, with the design.

### Things

| Term | Meaning | Also allowed | From |
| :--- | :--- | :--- | :--- |
| **Idea** | What we compare across languages, such as "surprise". It belongs to no single language. | | Docs |
| **Word** | How one language says an idea. | | Agreed |
| **Shared word** | Two words from two languages with the same spelling, or almost the same, such as Persian «جامعه» and Arabic «جامعه». Their meaning can be different. | | Agreed |
| **Word origin** | Where a word came from: from an older form of its own language, or borrowed from another language. | | Agreed |
| **Language map** | A later idea: which languages come from the same ancestor, and which languages borrowed words from each other. | | Agreed |
| **Language code** | The short name of a language, always from the BCP 47 standard: `fa`, `en`. | | Agreed |
| **Corpus** | A collection of text in one language, from one source. Plural: corpora. | text source | Docs |
| **Native text** | Text first written in that language, not translated into it. | | Docs |
| **Provenance** | Where a text came from: source, license and version. | | Docs |
| **Neighbor** | A word that often keeps company with another word. | | Docs |
| **Anchor pair** | Two words, one per language, used to connect the two languages. | anchor | Docs |
| **Difference** | A neighbor or meaning that one language has for an idea and the other does not. | divergence | Docs |
| **Big gap** | A gap between the languages that is big enough to look at, with both filters for translated texts ([RFC-004](rfcs/004-how-big-a-gap.md)). It becomes a difference only with proof sentences. | | Agreed |
| **No big gap** | The Engine found no big gap for an idea. It suggests that the idea is not completely different in the two languages. A smaller difference can still be hidden, so we never say "the same" ([RFC-004](rfcs/004-how-big-a-gap.md#what-no-big-gap-means)). | | Agreed |
| **Proof sentence** | A real sentence, copied exactly from a corpus, that supports a difference. | | Docs |
| **Confidence score** | How sure we are of a result. Higher means more sure. | | Agreed |
| **Explanation** | A summary of a difference in plain words. AI may write it. | | Docs |
| **Snapshot** | One published set of results. It never changes. | | Docs |
| **Eval** | A test of whether our results are right, such as known answers. | | Agreed |

### Map

```mermaid
flowchart TD
  Corpus -->|is written in one| Language
  Corpus -->|has| Provenance
  Corpus -->|contains| Proof[Proof sentence]
  Word -->|belongs to one| Language
  Word -->|expresses| Idea
  Word -->|has| Neighbor
  Anchor[Anchor pair] -->|connects two| Language
  Difference -->|is about one| Idea
  Difference -->|must cite| Proof
  Difference -->|has a| Confidence[Confidence score]
  Explanation -->|describes| Difference
  Explanation -->|uses only| Proof
  Snapshot -->|contains| Difference
  Eval -->|tests| Snapshot
```

### Rules

| # | Rule | From |
| :--- | :--- | :--- |
| P1 | Every difference cites proof sentences: at least 8 of 10 new ones show the reason that we wrote down before ([RFC-005](rfcs/005-proof-sentences.md)). | Agreed |
| P2 | Every proof sentence can be traced to its corpus and license. | Docs |
| P3 | A corpus holds native text only. Translated text is tagged and kept apart. | Docs |
| P4 | An explanation uses only proof sentences. AI opinion is never proof. | Docs |
| P5 | The two languages are connected by many anchor pairs, never by one. | Docs |
| P6 | Every result has a confidence score. | Docs |
| P7 | A difference is about a corpus, never about "all speakers", and never says that language causes belief. | Docs |
| P8 | We separate languages by passage, not by the origin of a word. «کتاب» came from Arabic, but in a Persian sentence it is a Persian word. | Agreed |
| P9 | A shared word is two words, one per language. Each is learned only from texts in its own language. The same spelling never makes two words an anchor pair. | Agreed |
| P10 | The origin of a word may help to explain a difference. It is never proof of one. | Agreed |

## 4. Where Each Fact Lives

Every fact has **one home**, and we do not copy it anywhere else.

| Fact | Home |
| :--- | :--- |
| Status of a pull request, a check or a merge | GitHub |
| Status of an ADR or RFC | The `Status` line at the top of its file |
| Status of a milestone | Its checkbox in the [roadmap](00-roadmap.md) |
| What a word means, and the rules between things | This page |
