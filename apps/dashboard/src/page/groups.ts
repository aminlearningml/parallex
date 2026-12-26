// Practice runs in a row that found nothing new share one dot.

import type { Run } from "../shared/run.ts";
import { ATTRIBUTES, isSame } from "./different.ts";

/** Runs that stand in the graph as one dot, from old to new. There is always at least one. */
export type Group = [Run, ...Run[]];

export function groupsOf(runs: Run[]): Group[] {
  const groups: Group[] = [];
  for (const run of runs) {
    const last = groups.at(-1);
    if (last && run.repeats && looksTheSame(last[0], run)) last.push(run);
    else groups.push([run]);
  }
  return groups;
}

/** The same answers are not enough: one dot has one color, and one value in each row. */
function looksTheSame(one: Run, other: Run): boolean {
  return (
    one.score?.result === other.score?.result &&
    ATTRIBUTES.every((attribute) => isSame(attribute, one, other))
  );
}

export function timesOf({ length }: Group): string {
  return length === 2 ? "twice" : `${length} times`;
}
