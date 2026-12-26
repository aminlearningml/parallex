// Which words are wrong now, and since when? It only compares what the Engine already marked.

import type { Answer, Details } from "../shared/run.ts";
import type { Wrong } from "../shared/wrong.ts";

/** null: there is no practice run with a result yet. */
export function wrongNow(runs: Details[]): Wrong | null {
  const practice = runs
    .filter((run) => run.kind === "practice" && run.score !== null)
    .sort((a, b) => Date.parse(a.date) - Date.parse(b.date));
  const newest = practice.at(-1);
  if (!newest) return null;

  const stretches: Details[][] = [];
  for (const run of practice) {
    const last = stretches.at(-1);
    if (last?.[0] && sameAnswers(last[0], run)) last.push(run);
    else stretches.push([run]);
  }
  const words = newest.answers.flatMap((answer, at) => {
    // The same words as in the score of the run.
    if (answer.mark !== "wrong" || !answer.counts) return [];
    const marks = stretches.map(([first]) => first?.answers.find(isAbout(answer))?.mark ?? null);
    const times = stretches.reduce(
      (sum, runs, n) => sum + (marks[n] === "wrong" ? runs.length : 0),
      0,
    );
    return [{ answer, at, history: marks, times }];
  });
  return {
    run: { id: newest.id, date: newest.date },
    runs: practice.length,
    stretches: stretches.map((runs) => ({
      from: (runs[0] as Details).date,
      to: (runs.at(-1) as Details).date,
      runs: runs.length,
    })),
    // The one that was wrong most often comes first.
    words: words.sort((a, b) => b.times - a.times),
    odd: newest.odd,
  };
}

export function isAbout(one: Answer): (other: Answer) => boolean {
  return (other) => other.asked === one.asked && other.correct === one.correct;
}

/** `first` is left out, because some old runs didn't save it. */
export function sameAnswers(one: Details, other: Details): boolean {
  return (
    one.answers.length === other.answers.length &&
    one.answers.every((answer) => {
      const found = other.answers.find(isAbout(answer));
      return found?.mark === answer.mark && found.place === answer.place;
    })
  );
}
