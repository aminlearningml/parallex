# ADR-002: How We Compare the Two Languages

- **Status:** Accepted
- **Date:** 2026-12-24
- **Decision Owner:** You
- **Related ADRs:** ADR-001

## Context
Parallex must find how Persian (`fa`) and English (`en`) texts use the same idea differently, and show real sentences for it.

- Dictionaries mostly give synonyms, so the meaning must come from how words are used.
- The two languages need a bridge, and every bridge uses some translation.
- A difference can be false: too little text, one loud website, or another word with the same spelling.

We tried the main options on real texts. Numbers and limits: [method trial](../research/method-trial.md).

## Options Considered
| Option | Pros | Cons / Risks | Reversibility |
| :--- | :--- | :--- | :--- |
| **A. Anchor profile.** Describe each word by how strongly it is linked to a few hundred anchor pairs, then compare the two descriptions | Every number leads back to sentences. Simple to explain. Found the right word in the top five 83% of the time | Depends on which anchor pairs we choose. Weak for rare words | Easy |
| **B. Rotation.** Turn one language's word map to fit the other. This is the common way | Well studied. 85% in the same test | A score can't be traced to sentences. [Reported as unstable](https://aclanthology.org/2020.acl-main.51/) when used to compare word use | Easy |
| **C. Translate the neighbors.** Compare the closest words through a dictionary, as in the [2020 study](https://ideas.repec.org/a/nat/nathum/v4y2020i10d10.1038_s41562-020-0924-8.html) | Already used for 41 languages | One bad translation changes the result. Agreed only weakly with people (0.33 for Dutch and English) | Easy |
| **D. A multilingual AI model** | Little work. Understands whole sentences | [Reported to lean toward English](https://arxiv.org/abs/2307.01370) on emotions, which could hide our differences | Easy |

## Decision
**Option A**, with these rules:

1. **An idea can have several words in each language.** "Heart" has both قلب and دل. We show each word on its own, and never mix them into one score.
2. **Noise comes first.** We compare each word with itself in two halves of its own corpus. If it doesn't match itself, the result is "not enough text", not "different".
3. **Each website counts once** for a word, so one busy site can't decide a result.
4. **The confidence score** comes from three tests: the self-match, leaving out random anchor pairs, and the second corpus from ADR-001.
5. **Proof sentences** are sentences where the word stands near the words that make the difference. We pick them at random from different websites, not the best looking ones.
6. **Persian spelling:** for counting, we remove the half-space and use one form of ی and ک. For showing, we keep the original sentence.
7. **Same spelling, other word:** before we compare a word, we read a sample of its sentences and list the uses to leave out, such as دل for *Dell*.
8. **Translated text:** we use signs from the whole page and its source, not only how it sounds. We measure how much the filter misses on texts a person has labeled, before we trust it.
9. **AI may** help sort sentences and write the explanation. It never decides that a difference exists.

**Why A:** in our trial it did about as well as B, and it is the only one where every number leads back to sentences. That is our first rule.

## How We Know It Is Wrong
- **Known answers:** the tool must find the correct Persian word for everyday words, within the limits in the [validation plan](../research/validation-and-claims.md). *Changed on 2026-12-25.* The first version said that numbers and family words must match better than emotions, but that is a question for Parallex, not an answer we already know ([evals pilot](../research/evals-pilot.md)).
- **Hidden anchor pairs:** the method must still find the right word for pairs it has not seen.
- **Same language:** comparing Persian with Persian must show no difference.
- **People:** a native speaker writes down a guess first, and then we look, as we did with دل and قلب.

If the first test fails on the first 10 ideas, we stop and come back to this ADR.

## Consequences & Trade-offs
- **Good:** anyone can check a result by reading the sentences behind it.
- **Good:** "we don't know" is a normal answer.
- **Costs / risks accepted:**
  - The anchor pairs are still translations. Many pairs make this problem smaller, but don't remove it.
  - Someone must choose the words for each idea and check the anchor pairs. That needs a native speaker.
  - Rare words need much more text than the trial used.
  - The words near a word show how it is used, not everything it means.
- **What would make us revisit this:** the known-answer eval fails, or the results change a lot with other anchor pairs.

## Not Decided Here
- The exact limits (how many uses, how high the self-match must be). We set them with the first 10 ideas, before we look at their results.
- The final anchor pairs and the list of about 100 ideas.
- The tools (ADR-003).
