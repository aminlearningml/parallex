// How far each idea came in the Engine. The names are the same as in contracts/ideas.schema.json.
// A person or Claude writes this file by hand, because it holds results and the code is public.

export type IdeaWord = {
  word: string;
  /** Of `read` real uses, how many were about the idea. */
  about: number;
  read: number;
  self_match: number;
  /** Did we see enough of it? The Engine decided this, never the page. */
  clear: boolean;
};

export type Gap = {
  en: string;
  fa: string;
  strict: number;
  simple: number;
  /** null: over the line with one filter or none, so it does not count. */
  mark: "big" | "maybe luck" | null;
};

export type Idea = {
  name: string;
  /** The step where it stopped or waits, from 1 to 6. */
  stop: number;
  result: string;
  words: IdeaWord[];
  left_out: string;
  texts: { en: number; strict: number; simple: number };
  /** Missing when the idea did not come this far. */
  gaps?: { big: number; persian: Gap[]; english: Gap[]; note?: string };
  /** What we think about the step where it stopped. */
  note?: string;
  /** What we can say about it today. */
  today?: string;
  /** How many of the four last checks a gap got through. */
  checks?: number;
};

export type Exam = {
  name: string;
  right: number;
  of: number;
  needed: number;
  result: "passed" | "failed";
};

export type Reader = {
  state: "waiting" | "may read" | "stopped";
  /** One line in the flowchart. */
  short: string;
  /** What happens next. */
  next: string;
  tests: Exam[];
  note?: string;
};

export type News = { date: string; title: string; text: string; idea: string; step: number };

export type IdeasFile = {
  format: 1;
  ideas: Idea[];
  /** How often the Engine sees a difference that we made on purpose. */
  power: { name: string; seen: number; of: number }[];
  gap_warning?: string;
  reader: Reader;
  since: string;
  /** Newest first. */
  news: News[];
  tell: string;
  source: string;
};

/** What the server sends. */
export type IdeasFound = { ideas: IdeasFile | null; problem: string | null };
