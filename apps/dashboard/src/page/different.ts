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

export function isSame(attribute: Attribute, one: Run, other: Run): boolean {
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
  /** The results closest to the change: the last one with the old value, the first with the new. */
  before: Run;
  after: Run;
  /** What else changed between those two. */
  also: string[];
};

export type Changes = {
  /** Each pair of results once, from old to new. */
  compared: Change[];
  /** How many times it changed without a result on both sides. */
  without: number;
};

/** Every place where the attribute changed, with the results before and after. */
export function changesOf(runs: Run[], attribute: Attribute): Changes {
  const canShow = (run: Run) => run.kind === attribute.seenIn && run.score !== null;
  const parts = partsOf(runs, attribute);
  // Two computers can have different settings, so a value can go back and forth. Then several
  // changes lead to the same two results. We keep the last one, the closest to both.
  const compared = new Map<string, Change>();
  let without = 0;
  for (const [n, part] of parts.entries()) {
    const old = parts[n - 1];
    const last = runs[part.start - 1];
    const at = runs[part.start];
    if (!old || !last || !at) continue;
    const before = runs
      .slice(0, part.start)
      .findLast((run) => canShow(run) && isSame(attribute, run, last));
    const after = runs.slice(part.start).find((run) => canShow(run) && isSame(attribute, run, at));
    if (!before || !after) {
      without++;
      continue;
    }
    const pair = `${before.id} ${after.id}`;
    compared.delete(pair); // So the kept one also stands at its own place.
    compared.set(pair, {
      at,
      from: old.label,
      to: part.label,
      before,
      after,
      also: alsoDifferent(before, after, attribute),
    });
  }
  return { compared: [...compared.values()], without };
}

function alsoDifferent(before: Run, after: Run, attribute: Attribute): string[] {
  const also = ATTRIBUTES.filter(
    (other) => other !== attribute && !isSame(other, before, after),
  ).map(({ name }) => name.charAt(0).toLowerCase() + name.slice(1));
  return [...also, ...smallerChanges(before, after)];
}

/** What we only know that it changed, not how. */
export function smallerChanges(before: Run, after: Run): string[] {
  const also: string[] = [];
  if (before.exam !== after.exam) also.push("the words of the exam");
  if (before.code !== after.code) also.push("the code");
  if (before.wordLists !== after.wordLists) also.push("the word lists");
  return also;
}

/** The run to compare this one with: the last one of the same kind that has a result. */
export function beforeOf(runs: Run[], run: Run): Run | undefined {
  return runs
    .slice(0, Math.max(0, runs.indexOf(run)))
    .findLast(({ kind, score }) => kind === run.kind && score !== null);
}

/** Every setting that changed, if the result of this kind of run can show it. */
export function settingsChanged(before: Run, after: Run) {
  return ATTRIBUTES.filter(
    (attribute) =>
      (attribute.seenIn === "practice" || after.kind === "exam") &&
      !isSame(attribute, before, after),
  ).map((attribute) => ({
    name: attribute.name,
    from: attribute.labelOf(before),
    to: attribute.labelOf(after),
  }));
}

export function alsoInWords(also: string[]): string {
  if (also.length === 0) return "Nothing else that the Engine saves was different.";
  return `Also different: ${listOf(also)}. So we can't tell which one did it.`;
}

/** "a, b and c" */
export function listOf(names: string[]): string {
  return names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`;
}
