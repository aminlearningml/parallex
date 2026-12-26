// What was different between two runs. It says what changed, and never what caused a result.

import type { Run } from "../shared/run.ts";

export type Attribute = {
  name: string;
  labelOf: (run: Run) => string;
  /** Do these two runs have the same value? Without it, the labels decide. */
  same?: (one: Run, other: Run) => boolean;
  /** The kind of run whose result can show it. */
  seenIn: Run["kind"];
  note?: string;
};

export const ATTRIBUTES: Attribute[] = [
  {
    name: "Word forms",
    labelOf: ({ attributes }) => attributes.word_forms,
    seenIn: "practice",
    note: 'Counted means that "dogs" is also "dog".',
  },
  {
    name: "Origin of the texts",
    labelOf: ({ attributes: { origin } }) => {
      const [en, fa] = [originInWords(origin.en), originInWords(origin.fa)];
      return en === fa ? en : `English: ${en}, Persian: ${fa}`;
    },
    seenIn: "practice",
  },
  {
    name: "Amount of text",
    labelOf: (run) => {
      const words = wordsOf(run);
      return words === null ? "not saved" : `about ${roughly(words)}`;
    },
    // The filters move it a little each time. We only call it different above 10%.
    same: (one, other) => {
      const [a, b] = [wordsOf(one), wordsOf(other)];
      return a === null || b === null ? a === b : Math.abs(a - b) <= 0.1 * Math.max(a, b);
    },
    seenIn: "practice",
    note: "The number of words, English and Persian together.",
  },
  {
    name: "How ideas with several words are compared",
    labelOf: ({ attributes }) => attributes.several_words ?? "not saved",
    seenIn: "exam",
    note: "In the graph, only the exams for ideas with several words can show this.",
  },
];

function originInWords(origin: string | null): string {
  if (origin === "native") return "only texts that look native";
  if (origin === "unchecked") return "all texts";
  return origin ?? "not saved";
}

function wordsOf({ attributes: { words_in_the_texts: words } }: Run): number | null {
  return words.en === null || words.fa === null ? null : words.en + words.fa;
}

/** 454,992,733 becomes "450 million". */
function roughly(count: number): string {
  const rounded = Number(count.toPrecision(2));
  return rounded >= 1e6
    ? `${(rounded / 1e6).toLocaleString("en-GB")} million`
    : rounded.toLocaleString("en-GB");
}

function isSame(attribute: Attribute, one: Run, other: Run): boolean {
  return attribute.same
    ? attribute.same(one, other)
    : attribute.labelOf(one) === attribute.labelOf(other);
}

/** Runs next to each other with the same value. */
export type Part = { start: number; count: number; label: string };

export function partsOf(runs: Run[], attribute: Attribute): Part[] {
  const parts: Part[] = [];
  runs.forEach((run, n) => {
    const last = parts.at(-1);
    const first = last && runs[last.start];
    if (last && first && isSame(attribute, first, run)) last.count++;
    else parts.push({ start: n, count: 1, label: attribute.labelOf(run) });
  });
  return parts;
}

export type Change = {
  /** The first run with the new value. */
  at: Run;
  from: string;
  to: string;
  /** The runs closest to the change that can show it. null: there is none. */
  before: Run | null;
  after: Run | null;
  /** What else changed between those two. */
  also: string[];
};

/** Every place where the attribute changed, from old to new. */
export function changesOf(runs: Run[], attribute: Attribute): Change[] {
  const canShow = (run: Run) => run.kind === attribute.seenIn && run.score !== null;
  const inside = ({ start, count }: Part) => runs.slice(start, start + count);
  const parts = partsOf(runs, attribute);
  return parts.slice(1).flatMap((part, n) => {
    const old = parts[n];
    const at = runs[part.start];
    if (!old || !at) return [];
    const before = inside(old).findLast(canShow) ?? null;
    const after = inside(part).find(canShow) ?? null;
    const also = before && after ? alsoDifferent(before, after, attribute) : [];
    return [{ at, from: old.label, to: part.label, before, after, also }];
  });
}

function alsoDifferent(before: Run, after: Run, attribute: Attribute): string[] {
  const also = ATTRIBUTES.filter(
    (other) => other !== attribute && !isSame(other, before, after),
  ).map(({ name }) => name.charAt(0).toLowerCase() + name.slice(1));
  if (before.exam !== after.exam) also.push("the words of the exam");
  if (before.code !== after.code) also.push("the code");
  if (before.wordLists !== after.wordLists) also.push("the word lists");
  return also;
}

export function alsoInWords(also: string[]): string {
  if (also.length === 0) return "Nothing else that the Engine saves was different.";
  const last = also.at(-1);
  const list = also.length === 1 ? last : `${also.slice(0, -1).join(", ")} and ${last}`;
  return `Also different: ${list}. So we can't tell which one did it.`;
}
