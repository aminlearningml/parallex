// What the server sends to the page. Both sides use this file, so they can't disagree.

export type Kind = "practice" | "real" | "exam";
export type Result = "passed" | "failed" | "not finished";

export type Run = {
  /** The name of its folder in data/runs. */
  id: string;
  kind: Kind;
  /** Which exam for ideas with several words this is. */
  exam: number | null;
  date: string;
  reason: string | null;
  /** null: the run is still going, or it broke halfway. */
  score: Score | null;
};

/** Copied from answers.json. The Engine marked it, and we never mark again. */
export type Score = {
  result: Result;
  right: number;
  counted: number;
  /** `share` is between 0 and 1. `right` is only there for an exam. */
  expected: { share: number; right: number | null };
};

/** A file that we could not show. */
export type Problem = { file: string; problem: string };

export type Runs = { runs: Run[]; problems: Problem[] };
