// Where everything stands in the graph. No drawing here, so it is easy to test.

import type { Run, Score } from "../shared/run.ts";

export const HEIGHT = 320;
const STEP = 0.2;

/** The lowest share we show: a round number under every dot and every line. */
export function lowest(runs: Run[]): number {
  const shares = runs.flatMap(({ score }) => (score ? [shareOf(score), score.expected.share] : []));
  const under = Math.floor((Math.min(...shares, 0.8) - 0.01) / STEP) * STEP;
  return Math.max(0, Math.round(under * 10) / 10);
}

/** The lines behind the dots, from 100% down. */
export function ticks(low: number): number[] {
  const count = Math.round((1 - low) / STEP);
  return Array.from({ length: count + 1 }, (_, n) => Math.round((1 - n * STEP) * 10) / 10);
}

/** How far from the top, in pixels. */
export function fromTop(share: number, low: number): number {
  return ((1 - share) / (1 - low)) * HEIGHT;
}

export function shareOf({ right, counted }: Score): number {
  return counted ? right / counted : 0;
}

export function nameOf({ kind, exam }: Run): string {
  if (kind === "practice") return "Practice run";
  return kind === "real" ? "Exam: everyday words" : `Exam ${exam}: ideas with several words`;
}

export function percent(share: number): string {
  return `${Math.round(share * 100)}%`;
}

export function expectedOf({ expected, counted }: Score): string {
  return expected.right === null ? percent(expected.share) : `${expected.right} of ${counted}`;
}

/** Everything about one run in a sentence: for a screen reader, and when the mouse is on it. */
export function sentenceOf(run: Run): string {
  const start = `${nameOf(run)}, ${timeOf(run.date)}. `;
  const why = run.reason ? ` What for: ${run.reason}` : "";
  if (run.stopped) return `${start}No result: you stopped it.${why}`;
  if (!run.score) return `${start}No result: it is still running, or it broke halfway.${why}`;
  const { score } = run;
  const share = percent(shareOf(score));
  const happened = `Expected at least ${expectedOf(score)}, got ${score.right} of ${score.counted} right (${share}).`;
  const result = score.result === "not finished" ? " Not enough text to decide." : "";
  return start + happened + result + why;
}

/** The same for a dot that stands for several runs. */
export function groupInWords(group: Run[], times: string): string {
  const [first] = group;
  if (!first) return "";
  const more = group.length > 1 ? ` Done ${times}, with exactly the same answers.` : "";
  return sentenceOf(first) + more;
}

export function timeOf(date: string): string {
  return new Date(date).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
}

export function dayOf(date: string): string {
  return new Date(date).toLocaleDateString("en-GB", { day: "numeric", month: "short" });
}
