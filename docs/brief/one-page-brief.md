# Parallex: How Two Languages See the Same Idea

> Source of truth imported from initial project brief. Do not silently alter scope or non-claims.

**In one line:** Does the language you speak shape how you see the world? A map of what gets lost when an idea moves from one language to another.

**V1 focus:** The technology first: an analysis pipeline that finds and measures semantic differences. How people use it comes later.

## Project Goals
- Anyone can try it **without signing up**.
- It includes real **agentic flows** (AI that plans and carries out several steps), where they are useful.

## The Problem
Dictionaries treat two words as the same by giving the closest synonym. That hides what gets lost — often the core meaning.
- In a study of 2,474 languages, *"Surprise"* sits close to *"Fear"* in Austronesian languages and close to *"Hope, wanting"* in Tai-Kadai languages.
- Same dictionary entry in English, different neighborhood in each language.
- To see the difference, you have to learn a word's meaning from how people really use it in their own language — not from translations.

## How the Technology Could Work
1. **Collect** text first written in each language (not translated into it).
2. **Learn** the company each word keeps.
3. **Connect** the two languages through many word pairs (no single translation decides the result).
4. **Compare** the same idea in both: shared meanings vs. unique ones.
5. **Show the proof:** real sentences behind every difference, and how sure we are.
6. **Draw the map:** for each idea, languages that see it similarly sit close together.

**The hard part:** Step 3 still relies on translations to connect the two languages. Using many word pairs makes the answer less sensitive to one bad translation, but not immune.

## What Already Exists
A 2020 study compared 1,010 ideas across 41 languages — it gives a score, with 0.33 agreement with human ratings for Dutch–English. This project adds *what* is different, *proof sentences*, and a *map* you can explore.

## How We Know It Works
- **Known answers:** The tool finds the correct translation of everyday words. Whether emotions match less is something we want to find out.
- **Different text:** Real differences survive when we switch text sources.
- **People:** Speakers of both languages recognize the differences.

## What We Will NOT Claim
- Language does not *cause* belief.
- Not everyone speaking a language thinks the same way.
- **No AI opinion as evidence:** AI can help find and explain, but every difference must come from real language data.

## Decided
- **First two languages:** Persian and English.
- **Scope of v1:** ~100 ideas, mixing easy (numbers, family) and hard (emotions).
- **Amount of text:** there is enough. [FineWeb2](https://huggingface.co/datasets/HuggingFaceFW/fineweb-2) has about 39.7 billion Persian words from the web under an open licence (ODC-By), and English has far more.

## Open Question, Now Tested
How much of the Persian text was translated from English? That would hide the differences we look for. In a [sample of 100 texts](../research/persian-sample.md), about 1 in 5 looked translated, so we tag translated text and keep it apart ([ADR-001](../adr/001-text-sources.md)).

## Later, Not Now
- How people use it, share it, or find it (including an X bot).
- Large belief surveys (note: non-profit license restrictions matter if ever used commercially).
