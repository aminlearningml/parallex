// The words that are wrong now. The server works them out, and the page shows them.

import type { Answer, Mark } from "./run.ts";

/** Practice runs next to each other with exactly the same answers. */
export type Stretch = { from: string; to: string; runs: number };

export type WrongWord = {
  answer: Answer;
  /** Its place in `answers` of the run, which a mark needs. */
  at: number;
  /** One for each stretch. null: the word was not tested then. */
  history: (Mark | null)[];
  /** In how many of the practice runs it was wrong. */
  times: number;
};

export type Wrong = {
  /** The newest practice run with a result. */
  run: { id: string; date: string };
  /** How many practice runs have a result. */
  runs: number;
  stretches: Stretch[];
  words: WrongWord[];
  /** The answers of this run that the Owner marked as odd. */
  odd: number[];
};
