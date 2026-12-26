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
  /** Without a result: the last step it reached. */
  step: string | null;
  /** You stopped it, so it has no result. */
  stopped: boolean;
  /** How many words had too little text to be marked. */
  tooLittle: number;
  /** The run right before it is a practice run too, and gave exactly the same answers. */
  repeats: boolean;
  attributes: Attributes;
  /** These two only tell us that something changed, not what. */
  code: string;
  wordLists: string;
};

/** What can differ between two runs. The names are the same as in contracts/run.schema.json. */
export type Attributes = {
  word_forms: "counted" | "not counted";
  origin: { en: string | null; fa: string | null };
  words_in_the_texts: { en: number | null; fa: number | null };
  several_words: string | null;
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

export type Mark = "right" | "wrong" | "not enough text";

/** One tested word. The names are the same as in contracts/answers.schema.json. */
export type Answer = {
  part: "practice" | "everyday" | "easy" | "not used" | "several words";
  asked: string;
  /** Only for ideas with several words: the translation that was not hidden. */
  kept: string | null;
  correct: string;
  place: number;
  choices: number | null;
  needed_place: number;
  /** The words that came first. null: an old run that didn't save them. */
  first: string[] | null;
  mark: Mark;
  counts: boolean;
};

export type Test = { name: string; result: Result | "can't tell" };

/** Everything the pop-up shows about one run. */
export type Details = Run & {
  /** The reason was written after the run, from our notes. */
  addedLater: boolean;
  seconds: number | null;
  /** Empty when there is no result. */
  tests: Test[];
  answers: Answer[];
  /** The answers that the Owner marked as odd, by their place in `answers`. */
  odd: number[];
};

/** The words with another mark than in an older run. A word that only one of the two tested is not in it. */
export type ChangedWords = { nowRight: string[]; nowWrong: string[]; nowTooLittle: string[] };
