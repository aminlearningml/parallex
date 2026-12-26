// What the server sends about the AI models. The names are the same as in contracts/readers.schema.json.

export type Score = {
  count: number;
  of: number;
  /** Between 0 and 1. null: nothing to divide yet. */
  share: number | null;
  /** The Engine decides this, never the page. */
  enough: boolean;
};

export type ModelAnswer = {
  text: string;
  noun: string;
  verb: string;
  correct: "yes" | "no";
  said: "yes" | "no" | null;
  why: string | null;
  mark: "right" | "wrong" | "no answer";
  seconds: number | null;
};

/** One model, asked in one way. */
export type ModelTest = {
  id: string;
  model: { name: string; maker: string | null; gigabytes: number | null };
  way: string;
  sentences: "first" | "new";
  updated: string;
  done: number;
  total: number;
  seconds: number | null;
  result: "reached" | "not reached" | "not finished";
  right: Score;
  found: Score;
};

export type Needed = { right: number; found: number };
export type ModelTests = { needed: Needed | null; tests: ModelTest[]; problem: string | null };
export type ModelDetails = ModelTest & { needed: Needed; answers: ModelAnswer[] };
